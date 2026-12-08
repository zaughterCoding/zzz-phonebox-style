/* ZZZ-style theme · shared runtime for every widget.
 * build.py puts `window.ZZZ_CONFIG = {...}` in front of this file.
 *
 * Inside PhoneBox the prelude defines window.phonebox (on / data / goto / run). Opened without it (a file in a desktop
 * browser), a small built-in mock stands in, so a widget is never blank.
 */
(function () {
  'use strict';
  var C = window.ZZZ_CONFIG || {};
  var bridge = String(C.bridge || '').replace(/\/+$/, '');
  var inline = C.inlineAssets || {};

  // ------------------------------------------------------------------ data
  var pb = window.phonebox;
  var bridgeQuotas = !!(pb && bridge);
  if (!pb) {
    var subs = {}, data = {};
    pb = {
      data: data,
      on: function (k, f) { (subs[k] = subs[k] || []).push(f); if (data[k] !== undefined) f(data[k]); },
      goto: function (p) { console.log('[zzz] goto', p); },
      run: function (id, v) { console.log('[zzz] run', id, v); },
      _emit: function (k, v) { data[k] = v; (subs[k] || []).forEach(function (f) { f(v); }); }
    };
    setTimeout(function () {
      var m = ZZZ.mock();
      Object.keys(m).forEach(function (k) { pb._emit(k, m[k]); });
    }, 0);
  }

  // ------------------------------------------------------------------ helpers
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = String(text);
    return e;
  }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  /** 8220000 -> "2h 17m"; 90000 -> "1m 30s"; days for long windows */
  function dur(ms) {
    if (!isFinite(ms)) return '--';
    ms = Math.max(0, ms);
    var s = Math.floor(ms / 1000), d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);
    if (d) return d + 'd ' + h + 'h';
    if (h) return h + 'h ' + pad(m) + 'm';
    return m + 'm ' + pad(s % 60) + 's';
  }
  /** compact countdown for HUD readouts: "2h17m", "42m", "4d6h" */
  function cd(ms) {
    if (!isFinite(ms)) return '--';
    var s = Math.max(0, Math.floor(ms / 1000)), d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);
    if (d) return d + 'd' + (h ? h + 'h' : '');
    if (h) return h + 'h' + pad(m) + 'm';
    return m + 'm';
  }
  function clock(ms) { var s = Math.max(0, Math.floor(ms / 1000)); return Math.floor(s / 60) + ':' + pad(s % 60); }
  function clamp(v, a, b) { return Math.min(b, Math.max(a, v)); }

  /**
   * A URL for a file under assets/: an inlined data: URI when build.py embedded it, else from the bridge.
   * Paths starting with local-assets/ (the private, git-ignored library) always come from the bridge, each segment
   * URL-encoded: the file names contain spaces, &, ' and ().
   */
  function asset(path) {
    if (!path) return '';
    if (/^(https?:|data:|blob:)/.test(path)) return path;
    path = String(path).replace(/^\.?\/*/, '');
    if (/^local-assets\//.test(path)) {
      if (inline[path]) return inline[path];
      return bridge ? bridge + '/' + path.split('/').map(encodeURIComponent).join('/') : '';
    }
    path = path.replace(/^assets\//, '');
    if (inline[path]) return inline[path];
    return bridge ? bridge + '/assets/' + path : '';
  }

  /**
   * Fill `box` with the first media that loads from `paths` (an array or one path).
   * .png/.jpg/.gif/.webp/.apng/.svg -> <img>; .webm/.mp4 -> looping muted <video>; .json -> Lottie (lottie.min.js from
   * the bridge, loaded on first use). If nothing loads, `fallback()` builds a placeholder.
   */
  function media(box, paths, fallback) {
    paths = [].concat(paths || []).filter(Boolean);
    var gen = (box._zzzMediaGen = (box._zzzMediaGen || 0) + 1);
    var i = 0;
    function stale() { return box._zzzMediaGen !== gen; }
    function next() {
      if (stale()) return;
      if (i >= paths.length) { box.replaceChildren(); if (fallback) box.appendChild(fallback()); return; }
      var p = paths[i++], url = asset(p), ext = (p.split('?')[0].match(/\.(\w+)$/) || [])[1];
      ext = (ext || '').toLowerCase();
      if (!url) return next();
      if (ext === 'webm' || ext === 'mp4') {
        var v = el('video', 'zzz-media');
        v.muted = true; v.loop = true; v.autoplay = true; v.playsInline = true; v.setAttribute('playsinline', '');
        v.onerror = next; v.onloadeddata = function () { if (stale()) return; box.replaceChildren(v); v.play().catch(function () {}); };
        v.src = url;
      } else if (ext === 'json') {
        lottie(function (L) {
          if (stale()) return;
          if (!L) return next();
          var holder = el('div', 'zzz-media');
          box.replaceChildren(holder);
          var anim = L.loadAnimation({ container: holder, renderer: 'svg', loop: true, autoplay: true, path: url });
          anim.addEventListener('data_failed', next);
        });
      } else {
        var img = el('img', 'zzz-media');
        img.alt = ''; img.decoding = 'async';
        img.onerror = next; img.onload = function () { if (stale()) return; box.replaceChildren(img); };
        img.src = url;
      }
    }
    // nothing loaded: if that is because the bridge is down, try the whole list again once it is back
    var shown = fallback;
    fallback = function () {
      suspect(function () { if (!stale() && box.isConnected) media(box, paths, shown); });
      return shown ? shown() : document.createTextNode('');
    };
    next();
  }

  /*
   * Bridge recovery. The phone page usually opens before the PC bridge is running (or while USB is unplugged), so
   * one-shot loads would fail for good. A failed load calls suspect(retry): one /healthz probe decides whether the
   * bridge is down (else the file is simply missing and nothing is retried); while down, /healthz is polled and every
   * queued retry plus every onBridgeBack listener runs once it answers again.
   */
  var bridgeDown = false, probing = false, probeQueue = [], downQueue = [], backListeners = [], pollTimer = null;
  function healthy() {
    if (!bridge) return Promise.resolve(false);
    var ctl = typeof AbortController !== 'undefined' ? new AbortController() : null;
    var t = setTimeout(function () { if (ctl) ctl.abort(); }, 4000);
    return fetch(bridge + '/healthz', { cache: 'no-store', signal: ctl && ctl.signal })
      .then(function (r) { clearTimeout(t); return r.ok; }, function () { clearTimeout(t); return false; });
  }
  function suspect(retry) {
    if (!bridge) return;
    if (bridgeDown) { if (retry) downQueue.push(retry); return; }
    if (retry) probeQueue.push(retry);
    if (probing) return;
    probing = true;
    healthy().then(function (ok) {
      probing = false;
      var q = probeQueue; probeQueue = [];
      if (ok || bridgeDown) { if (bridgeDown) downQueue = downQueue.concat(q); return; }
      bridgeDown = true;
      downQueue = downQueue.concat(q);
      pollTimer = setInterval(poll, 5000);
    });
  }
  function poll() {
    if (probing) return;
    probing = true;
    healthy().then(function (ok) {
      probing = false;
      if (!ok || !bridgeDown) return;
      bridgeDown = false;
      clearInterval(pollTimer); pollTimer = null;
      var q = downQueue.concat(probeQueue); downQueue = []; probeQueue = [];
      q.concat(backListeners).forEach(function (f) { try { f(); } catch (e) { console.error(e); } });
    });
  }
  /** Run fn every time the bridge comes back after being unreachable. */
  function onBridgeBack(fn) { backListeners.push(fn); }
  if (typeof document !== 'undefined') {
    document.addEventListener('visibilitychange', function () { if (!document.hidden && bridgeDown) poll(); });
  }
  if (typeof window !== 'undefined' && window.addEventListener) {
    window.addEventListener('online', function () { if (bridgeDown) poll(); });
  }
  var lottieWaiters = null;
  function lottie(cb) {
    if (window.lottie) return cb(window.lottie);
    if (lottieWaiters) return lottieWaiters.push(cb);
    lottieWaiters = [cb];
    var s = document.createElement('script');
    s.src = asset('vendor/lottie.min.js');
    s.onload = s.onerror = function () { var w = lottieWaiters; lottieWaiters = null; w.forEach(function (f) { f(window.lottie || null); }); };
    document.head.appendChild(s);
  }

  /** fetch JSON from the bridge, with a timeout; rejects when the bridge is not configured or not running */
  function api(path, opts) {
    if (!bridge) return Promise.reject(new Error('no bridge'));
    opts = opts || {};
    var ctl = typeof AbortController !== 'undefined' ? new AbortController() : null;
    var t = setTimeout(function () { if (ctl) ctl.abort(); }, opts.timeout || 5000);
    return fetch(bridge + path, { method: opts.method || 'GET', signal: ctl && ctl.signal, cache: 'no-store' })
      .then(function (r) { clearTimeout(t); if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); },
            function (e) { clearTimeout(t); suspect(); throw e; });
  }

  /** Re-run fn every `ms` while the widget exists (also once now). */
  function every(ms, fn) { fn(); return setInterval(fn, ms); }

  var quotaListeners = [], hostQuotas, hostProviders = [], quotaValue, fallbackProvider;
  var quotaTimer = null, quotaPending = false;
  function usableAntigravity(p) {
    return p && p.id === 'antigravity' && Array.isArray(p.limits) && p.limits.length > 0;
  }
  function publishQuotas() {
    quotaValue = hostQuotas;
    if (fallbackProvider) {
      var providers = hostProviders.filter(function (p) {
        return !p || p.id !== 'antigravity';
      });
      quotaValue = Object.assign({}, hostQuotas, { providers: providers.concat(fallbackProvider) });
    }
    quotaListeners.forEach(function (f) {
      try { f(quotaValue); } catch (e) { console.error(e); }
    });
  }
  function pollQuotas() {
    if (quotaPending) return;
    quotaPending = true;
    window.ZZZ.api('/api/quotas/antigravity', { timeout: 23000 }).then(function (r) {
      quotaPending = false;
      if (quotaTimer !== null && r && r.ok && usableAntigravity(r.provider)) {
        fallbackProvider = r.provider;
        publishQuotas();
      }
    }, function () { quotaPending = false; });
  }
  function onHostQuotas(quotas) {
    hostQuotas = quotas;
    hostProviders = quotas && Array.isArray(quotas.providers) ? quotas.providers : [];
    if (hostProviders.some(usableAntigravity)) {
      clearInterval(quotaTimer);
      quotaTimer = null;
      fallbackProvider = null;
    } else if (quotaTimer === null) {
      quotaTimer = setInterval(pollQuotas, 60000);
      pollQuotas();
    }
    if (quotas !== undefined || quotaValue !== undefined || fallbackProvider) publishQuotas();
  }

  // ------------------------------------------------------------------ data helpers
  var AGENTS = [
    { key: 'gemini', provider: 'antigravity', tools: ['antigravity', 'antigravity-cli', 'gemini', 'gemini-cli'], name: 'Gemini', model: 'GEMINI', short: 'GM', color: 'var(--zzz-gemini)' },
    { key: 'gpt', provider: 'codex', tools: ['codex', 'codex-cli', 'openai-codex', 'gpt'], name: 'GPT', model: 'GPT', short: 'GP', color: 'var(--zzz-gpt)' },
    { key: 'claude', provider: 'claude', tools: ['claude', 'claude-code'], name: 'Claude', model: 'CLAUDE', short: 'CL', color: 'var(--zzz-claude)' }
  ];

  /** The limit to show for one provider: config quotaWindow 'shortest' (default) | 'weekly' | a label substring */
  function pickLimit(p) {
    var ls = (p && p.limits) || [];
    if (!ls.length) return null;
    var want = (C.quotaWindow || 'shortest').toLowerCase();
    if (want === 'shortest') return ls.slice().sort(function (a, b) { return (a.windowSec || 9e9) - (b.windowSec || 9e9); })[0];
    if (want === 'weekly') return ls.filter(function (l) { return l.windowSec === 604800; })[0] || ls[0];
    return ls.filter(function (l) { return String(l.label || '').toLowerCase().indexOf(want) >= 0; })[0] || ls[0];
  }
  /**
   * Both windows of one provider at once: { short: the 5-hour limit (else the shortest window <= 1 day),
   * weekly: the 7-day limit (else the longest window > 1 day) or null }. A limit without windowSec counts as short.
   */
  function pickDualLimits(p) {
    var ls = ((p && p.limits) || []).filter(Boolean), DAY = 86400;
    function lbl(l) { return String(l.label || '').toLowerCase(); }
    var short = ls.filter(function (l) { return l.windowSec === 18000 || /5[\s-]*h|session/.test(lbl(l)); })[0] ||
      ls.filter(function (l) { return !l.windowSec || l.windowSec <= DAY; })
        .sort(function (a, b) { return (a.windowSec || 0) - (b.windowSec || 0); })[0] || null;
    var weekly = ls.filter(function (l) { return l !== short && (l.windowSec === 604800 || /week|7[\s-]*d/.test(lbl(l))); })[0] ||
      ls.filter(function (l) { return l !== short && l.windowSec > DAY; })
        .sort(function (a, b) { return b.windowSec - a.windowSec; })[0] || null;
    if (!short && !weekly && ls.length) short = ls[0];
    return { short: short, weekly: weekly };
  }
  /** label / sub / avatar lists (normal, hud, work) for one agent, config first, then built-in defaults */
  function agentCfg(a) {
    var ac = (C.agents && C.agents[a.key]) || {};
    var k = a.key, local = 'local-assets/agents/' + (k === 'gemini' ? 'naigimi' : k) + '.jpg';
    var normal = ac.avatar || ['agents/' + k + '-normal.jpeg', 'agents/' + k + '-normal.png', 'agents/' + k + '-work.jpeg', local, 'agents/' + k + '.png', 'agents/' + k + '.svg'];
    var hud = ac.hudAvatar || ['agents/' + k + '-hud.jpeg', 'agents/' + k + '-hud.png'].concat(normal);
    var work = ac.workAvatar || ['agents/' + k + '-work.jpeg', 'agents/' + k + '-work.png'].concat(normal);
    return { label: ac.label || a.name, sub: ac.sub || a.model, avatar: normal, hudAvatar: hud, workAvatar: work };
  }
  function provider(quotas, id) {
    return ((quotas && quotas.providers) || []).filter(function (p) { return p.id === id; })[0] || null;
  }
  /** pushed value for key, unwrapped: { ...data, at } or null (expired values are dropped by the agent) */
  function pushed(push, key) {
    var x = push && (push[key] || (push.items && push.items[key]));
    if (!x) return null;
    var d = x.data !== undefined ? x.data : x;
    if (d === null || typeof d !== 'object') d = { value: d };
    var out = {}; for (var k in d) out[k] = d[k];
    out.at = x.at || out.at || 0;
    return out;
  }

  var WORK_CN = { busy: '执行中', running: '执行中', working: '执行中', active: '执行中', thinking: '思考中', waiting: '等待你处理', shell: '运行命令中', idle: '待命中' };
  function normWorkStatus(raw) {
    var s = String(raw || '').trim().toLowerCase();
    if (s === 'waiting' || s === 'approval' || s === 'prompt') return 'waiting';
    if (s === 'busy' || s === 'shell' || s === 'running' || s === 'working' || s === 'active' || s === 'thinking') return 'busy';
    if (s === 'error' || s === 'failed') return 'error';
    return 'idle';
  }
  /** Merged live work state for one agent: PhoneBox work.sessions + fresh pushed stage (zzz-task-<key|provider>). */
  function agentWorkState(a, work, push, opts) {
    opts = opts || {};
    var wc = C.work || {};
    var prefix = opts.prefix || wc.pushPrefix || 'zzz-task-';
    var staleMs = opts.staleMs != null ? opts.staleMs : ((wc.staleMinutes || 30) * 60e3);
    var now = Date.now();
    var list = Array.isArray(work) ? work : ((work && work.sessions) || []);
    var ss = list.filter(function (s) {
      if (!s) return false;
      var t = String(s.tool || s.provider || '').trim().toLowerCase();
      return a.tools.indexOf(t) >= 0;
    });
    var rank = { error: 4, waiting: 3, busy: 2, idle: 0 };
    ss.sort(function (x, y) {
      var rx = x.outcome === 'failed' ? 4 : (rank[normWorkStatus(x.status)] || 0);
      var ry = y.outcome === 'failed' ? 4 : (rank[normWorkStatus(y.status)] || 0);
      return (ry - rx) || ((y.since || 0) - (x.since || 0));
    });
    var s = ss[0] || null;
    var p = pushed(push, prefix + a.key) || pushed(push, prefix + a.provider);
    if (p && p.at && now - p.at > staleMs) p = null;
    var info = { state: 'idle', working: false, stage: '待命中', project: '', since: null, step: null, total: null, sessions: ss.length };
    if (s) {
      var rawSt = String(s.status || '').trim().toLowerCase();
      info.project = s.project || s.name || '';
      info.since = s.turnStartedAt || s.since || null;
      info.state = normWorkStatus(rawSt);
      info.stage = info.state === 'waiting' && s.waitingFor ? '等待：' + s.waitingFor : (WORK_CN[rawSt] || s.status || '待命中');
      if (s.outcome === 'failed') info.state = 'error';
    }
    if (p) {
      var lvl = String(p.level || '').toLowerCase(), v = String(p.value == null ? '' : p.value);
      info.stage = v || info.stage;
      if (p.project || p.sub) info.project = p.project || p.sub;
      info.step = isFinite(p.step) ? Number(p.step) : null;
      info.total = isFinite(p.total) ? Number(p.total) : null;
      if (info.total == null && isFinite(p.progress)) { var pr = Number(p.progress); info.step = pr <= 1 ? pr * 100 : pr; info.total = 100; info.isPct = true; }
      if (lvl === 'error' || /fail|error|失败|报错/i.test(v)) info.state = 'error';
      else if (lvl === 'waiting' || lvl === 'warn' || /等待|审查|review/i.test(v)) info.state = 'waiting';
      else if (lvl === 'ok' || lvl === 'done' || /完成|done|passed/i.test(v)) info.state = info.state === 'busy' ? 'busy' : 'done';
      else info.state = 'busy';
      if (p.startedAt) info.since = p.startedAt;
      else if (!info.since) info.since = p.at;
    }
    info.working = info.state === 'busy' || info.state === 'waiting' || info.state === 'error';
    return info;
  }

  // ------------------------------------------------------------------ mock (standalone file only)
  function mock() {
    var n = Date.now(), H = 3600e3;
    return {
      quotas: { providers: [
        { id: 'antigravity', name: 'Antigravity', plan: 'Pro', limits: [
          { label: '5-hour session', percent: 38, resetsAt: n + 2.3 * H, windowSec: 18000 },
          { label: 'Weekly', percent: 21, resetsAt: n + 96 * H, windowSec: 604800 }] },
        { id: 'codex', name: 'Codex', plan: 'Pro', limits: [
          { label: '5-hour session', percent: 64, resetsAt: n + 4.1 * H, windowSec: 18000 },
          { label: 'Weekly', percent: 27, resetsAt: n + 132 * H, windowSec: 604800 }] },
        { id: 'claude', name: 'Claude', plan: 'Max 5x', limits: [
          { label: '5-hour session', percent: 86, resetsAt: n + 0.7 * H, windowSec: 18000 },
          { label: 'Weekly', percent: 52, resetsAt: n + 76.8 * H, windowSec: 604800 }] }
      ] },
      work: { sessions: [
        { id: 'antigravity:1', tool: 'antigravity', name: 'phonebox', project: 'phonebox', status: 'busy', since: n - 4 * 60e3 },
        { id: 'codex:1', tool: 'codex', name: 'api', project: 'api', status: 'busy', since: n - 11 * 60e3 },
        { id: 'claude:1', tool: 'claude', name: 'zzz-theme', project: 'zzz-theme', status: 'waiting', waitingFor: 'approve a file edit', since: n - 2 * 60e3 }
      ] },
      push: {
        'zzz-task-codex': { data: { value: '正在跑测试', step: 2, total: 4 }, at: n - 30e3 },
        'zzz-task-antigravity': { data: { value: '方案完成', level: 'ok' }, at: n - 90e3 }
      },
      weather: null,
      state: null
    };
  }

  window.ZZZ = {
    cfg: C, pb: pb, el: el, pad: pad, dur: dur, cd: cd, clock: clock, clamp: clamp, agentCfg: agentCfg,
    asset: asset, media: media, api: api, every: every, suspect: suspect, onBridgeBack: onBridgeBack,
    AGENTS: AGENTS, pickLimit: pickLimit, pickDualLimits: pickDualLimits, provider: provider, pushed: pushed, agentWorkState: agentWorkState, mock: mock,
    on: function (k, f) {
      if (!bridgeQuotas || k !== 'quotas') return pb.on(k, f);
      quotaListeners.push(f);
      if (quotaListeners.length === 1) {
        pb.on(k, onHostQuotas);
        if (quotaValue === undefined && quotaTimer === null) onHostQuotas(pb.data && pb.data[k]);
      } else if (quotaValue !== undefined) {
        f(quotaValue);
      }
    },
    data: function (k) {
      if (bridgeQuotas && k === 'quotas' && quotaListeners.length) return quotaValue;
      return pb.data && pb.data[k];
    },
    goto: function (ref) { pb.goto(ref); },
    page: function (key) { return (C.pages && C.pages[key]) || key; }
  };
})();
