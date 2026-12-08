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
    var i = 0;
    function next() {
      if (i >= paths.length) { box.replaceChildren(); if (fallback) box.appendChild(fallback()); return; }
      var p = paths[i++], url = asset(p), ext = (p.split('?')[0].match(/\.(\w+)$/) || [])[1];
      ext = (ext || '').toLowerCase();
      if (!url) return next();
      if (ext === 'webm' || ext === 'mp4') {
        var v = el('video', 'zzz-media');
        v.muted = true; v.loop = true; v.autoplay = true; v.playsInline = true; v.setAttribute('playsinline', '');
        v.onerror = next; v.onloadeddata = function () { box.replaceChildren(v); v.play().catch(function () {}); };
        v.src = url;
      } else if (ext === 'json') {
        lottie(function (L) {
          if (!L) return next();
          var holder = el('div', 'zzz-media');
          box.replaceChildren(holder);
          var anim = L.loadAnimation({ container: holder, renderer: 'svg', loop: true, autoplay: true, path: url });
          anim.addEventListener('data_failed', next);
        });
      } else {
        var img = el('img', 'zzz-media');
        img.alt = ''; img.decoding = 'async';
        img.onerror = next; img.onload = function () { box.replaceChildren(img); };
        img.src = url;
      }
    }
    next();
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
            function (e) { clearTimeout(t); throw e; });
  }

  /** Re-run fn every `ms` while the widget exists (also once now). */
  function every(ms, fn) { fn(); return setInterval(fn, ms); }

  // ------------------------------------------------------------------ data helpers
  var AGENTS = [
    { key: 'gemini', provider: 'antigravity', tools: ['antigravity', 'gemini'], name: '氖基米', model: 'GEMINI', short: 'NG', color: 'var(--zzz-gemini)' },
    { key: 'gpt', provider: 'codex', tools: ['codex'], name: 'Codex', model: 'GPT', short: 'CX', color: 'var(--zzz-gpt)' },
    { key: 'claude', provider: 'claude', tools: ['claude'], name: 'Claude Code', model: 'CLAUDE', short: 'CC', color: 'var(--zzz-claude)' }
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
  /** label / sub / avatar list for one agent, config first, then built-in defaults */
  function agentCfg(a) {
    var ac = (C.agents && C.agents[a.key]) || {};
    return { label: ac.label || a.name, sub: ac.sub || a.model,
             avatar: ac.avatar || ['local-assets/agents/' + (a.key === 'gemini' ? 'naigimi' : a.key) + '.jpg', 'agents/' + a.key + '.png', 'agents/' + a.key + '.svg'] };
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
    asset: asset, media: media, api: api, every: every,
    AGENTS: AGENTS, pickLimit: pickLimit, pickDualLimits: pickDualLimits, provider: provider, pushed: pushed, mock: mock,
    on: function (k, f) { pb.on(k, f); },
    data: function (k) { return pb.data && pb.data[k]; },
    goto: function (ref) { pb.goto(ref); },
    page: function (key) { return (C.pages && C.pages[key]) || key; }
  };
})();
