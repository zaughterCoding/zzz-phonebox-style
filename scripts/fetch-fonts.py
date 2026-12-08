#!/usr/bin/env python3
"""Download the theme's OFL fonts from the official google/fonts repository into assets/fonts/ (about 1 MB)."""
import sys
import urllib.request
from pathlib import Path

BASE = 'https://raw.githubusercontent.com/google/fonts/main/ofl/'
FILES = {
    'RussoOne-Regular.ttf': 'russoone/RussoOne-Regular.ttf',
    'ChakraPetch-Regular.ttf': 'chakrapetch/ChakraPetch-Regular.ttf',
    'ChakraPetch-SemiBold.ttf': 'chakrapetch/ChakraPetch-SemiBold.ttf',
    'ChakraPetch-BoldItalic.ttf': 'chakrapetch/ChakraPetch-BoldItalic.ttf',
    'JetBrainsMono-VF.ttf': 'jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf',
}
out = Path(__file__).resolve().parents[1] / 'assets' / 'fonts'
out.mkdir(parents=True, exist_ok=True)
ok = True
for name, path in FILES.items():
    target = out / name
    if target.exists():
        print(f'have {name}')
        continue
    try:
        with urllib.request.urlopen(BASE + path, timeout=30) as r:
            target.write_bytes(r.read())
        print(f'got  {name} ({target.stat().st_size // 1024} KB)')
    except Exception as e:
        ok = False
        print(f'FAIL {name}: {e}', file=sys.stderr)
sys.exit(0 if ok else 1)
