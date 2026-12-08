#!/usr/bin/env python3
"""Build the importable PhoneBox page file.

    python scripts/build.py                 # -> dist/zzz-pages.json (all four pages) + dist/pages/<page>.json
    python scripts/build.py --bridge http://192.168.1.20:37280    # phone on Wi-Fi: the PC's LAN address
    python scripts/build.py --inline        # also embed config.inlineAssets as data: URIs (works without the bridge)

Each Custom HTML widget is its own sandboxed iframe, so the shared tokens, CSS, fonts and runtime are copied into every
widget at the <!--ZZZ:HEAD--> marker. Settings come from theme.config.json (or theme.config.example.json).
Nothing secret is read: .env is never touched here.
"""
import argparse
import base64
import json
import mimetypes
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'src'
DIST = ROOT / 'dist'
ORDER = ['home', 'quotas', 'music', 'work', 'hud']

FONTS = [  # family, file under assets/fonts, weight, style
    ('Russo One', 'RussoOne-Regular.ttf', '400', 'normal'),
    ('Chakra Petch', 'ChakraPetch-Regular.ttf', '400', 'normal'),
    ('Chakra Petch', 'ChakraPetch-SemiBold.ttf', '600', 'normal'),
    ('Chakra Petch', 'ChakraPetch-BoldItalic.ttf', '700', 'italic'),
    ('JetBrains Mono', 'JetBrainsMono-VF.ttf', '100 800', 'normal'),
]


def load_config(path=None):
    p = Path(path) if path else ROOT / 'theme.config.json'
    if not p.is_file():
        p = ROOT / 'theme.config.example.json'
        print(f'note: no theme.config.json, using {p.name}')
    return json.loads(p.read_text(encoding='utf-8'))


def css_min(css):
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    return '\n'.join(line.strip() for line in css.splitlines() if line.strip())


def font_css(bridge):
    if not bridge:
        return ''
    rules = []
    for fam, file, weight, style in FONTS:
        rules.append(f"@font-face{{font-family:'{fam}';src:url('{bridge}/assets/fonts/{file}');"
                     f"font-weight:{weight};font-style:{style};font-display:swap}}")
    return '\n'.join(rules)


def inline_assets(paths):
    out, total = {}, 0
    for rel in paths:
        rel = rel.replace('\\', '/').lstrip('./').removeprefix('assets/')
        f = ROOT / 'assets' / rel
        if not f.is_file():
            print(f'warning: inlineAssets: {rel} not found, skipped')
            continue
        data = f.read_bytes()
        total += len(data)
        mime = mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
        out[rel] = f'data:{mime};base64,' + base64.b64encode(data).decode()
    if total > 1_500_000:
        print(f'warning: {total / 1e6:.1f} MB inlined into every widget: the PhoneBox config grows a lot; prefer the bridge')
    return out


def head(cfg, bridge, inline):
    runtime_cfg = {k: v for k, v in cfg.items() if k != 'inlineAssets'}
    runtime_cfg['bridge'] = bridge
    runtime_cfg['inlineAssets'] = inline
    css = '\n'.join([font_css(bridge), css_min((SRC / 'shared/tokens.css').read_text(encoding='utf-8')),
                     css_min((SRC / 'shared/base.css').read_text(encoding='utf-8'))])
    core = (SRC / 'shared/zzz-core.js').read_text(encoding='utf-8')
    cfg_js = json.dumps(runtime_cfg, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return f'<style>\n{css}\n</style>\n<script>window.ZZZ_CONFIG={cfg_js};</script>\n<script>\n{core}\n</script>\n'


def build_widget(name, head_html):
    html = (SRC / 'widgets' / name).read_text(encoding='utf-8')
    if '<!--ZZZ:HEAD-->' not in html:
        sys.exit(f'{name}: missing <!--ZZZ:HEAD--> marker')
    # tidy the widget's own CSS (comments, indentation) to keep config.json small
    html = re.sub(r'<style>(.*?)</style>', lambda m: '<style>\n' + css_min(m.group(1)) + '\n</style>', html, flags=re.S)
    return html.replace('<!--ZZZ:HEAD-->', head_html, 1)


def build_page(key, cfg, head_html):
    lay = json.loads((SRC / 'pages' / f'{key}.layout.json').read_text(encoding='utf-8'))
    page = {'title': (cfg.get('pages') or {}).get(key, key), 'icon': lay.get('icon', ''), 'widgets': []}
    for k in ('idleSec', 'appearance'):
        if k in lay:
            page[k] = lay[k]
    for w in lay['widgets']:
        out = {'type': w['type'], 'x': w['x'], 'y': w['y'], 'w': w['w'], 'h': w['h'], 'options': dict(w.get('options') or {})}
        if w.get('appearance'):
            out['appearance'] = w['appearance']
        if w['type'] == 'html':
            out['options'] = {'html': build_widget(w['src'], head_html), 'url': '', **out['options']}
        page['widgets'].append(out)
    return page


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', help='theme config file (default theme.config.json)')
    ap.add_argument('--bridge', help='bridge address as the phone sees it (overrides the config)')
    ap.add_argument('--inline', action='store_true', help='embed config.inlineAssets as data: URIs')
    a = ap.parse_args()

    cfg = load_config(a.config)
    bridge = (a.bridge or cfg.get('bridge') or '').rstrip('/')
    inline = inline_assets(cfg.get('inlineAssets') or []) if a.inline else {}
    head_html = head(cfg, bridge, inline)

    pages = [build_page(k, cfg, head_html) for k in ORDER]
    stamp = datetime.now(timezone.utc).isoformat(timespec='seconds')
    (DIST / 'pages').mkdir(parents=True, exist_ok=True)
    doc = {'phonebox': 'pages', 'version': 1, 'exported': stamp, 'pages': pages}
    (DIST / 'zzz-pages.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding='utf-8')
    for k, p in zip(ORDER, pages):
        one = {'phonebox': 'pages', 'version': 1, 'exported': stamp, 'pages': [p]}
        (DIST / 'pages' / f'{k}.json').write_text(json.dumps(one, ensure_ascii=False, indent=2), encoding='utf-8')
    # every widget as a page of its own too, for debugging in a desktop browser (no phonebox: the runtime mocks it)
    (DIST / 'widgets').mkdir(exist_ok=True)
    for f in sorted((SRC / 'widgets').glob('*.html')):
        doc_html = '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
        (DIST / 'widgets' / f.name).write_text(doc_html + build_widget(f.name, head_html), encoding='utf-8')
    size = (DIST / 'zzz-pages.json').stat().st_size
    print(f'built {len(pages)} pages -> dist/zzz-pages.json ({size / 1024:.0f} KB), bridge = {bridge or "(none)"}')


if __name__ == '__main__':
    main()
