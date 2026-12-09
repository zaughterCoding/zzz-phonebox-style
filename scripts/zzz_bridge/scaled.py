"""Screen-sized copies of large local pictures (mindscapes are often 8-10K PNGs of ~20 MB).

A phone decoding a 10544x5832 PNG needs ~250 MB and seconds of main-thread time per switch: the home page stalls and
its countdown freezes. With Pillow installed the bridge serves `?w=<width>` requests from a disk cache of resized
copies (local-assets/.scaled-cache/, never committed) and warms that cache in the background. Without Pillow the
original file is served, exactly as before.
"""
import hashlib
import os
import threading
from pathlib import Path

WIDTHS = (480, 1280, 1920, 2560)

try:
    from PIL import Image, features
    Image.MAX_IMAGE_PIXELS = None  # local, trusted pictures far above Pillow's decompression-bomb default
    WEBP = features.check('webp')
except ImportError:  # optional dependency
    Image = None
    WEBP = False

_locks = {}
_locks_guard = threading.Lock()


def available():
    return Image is not None


def _lock(key):
    with _locks_guard:
        return _locks.setdefault(key, threading.Lock())


def cache_path(cache_dir, src, width):
    st = src.stat()
    key = hashlib.sha1(f'{src.resolve()}|{st.st_mtime_ns}|{st.st_size}|{width}'.encode('utf-8')).hexdigest()[:20]
    return Path(cache_dir) / (key + ('.webp' if WEBP else '.jpg'))


def scaled(cache_dir, src, width):
    """Path of a copy of `src` at most `width` px wide (created on first use), or None when that is not possible
    or not useful (no Pillow, unsupported width, picture already that small)."""
    if Image is None or width not in WIDTHS:
        return None
    src = Path(src)
    out = cache_path(cache_dir, src, width)
    if out.is_file():
        return out
    with _lock(str(out)):
        if out.is_file():
            return out
        with Image.open(src) as im:
            if im.width <= width:
                return None
            factor = max(1, im.width // (width * 2))
            if factor > 1:
                im.draft(None, (im.width // factor, im.height // factor))  # JPEG: decode at reduced size
            img = im
            if img.mode not in ('RGB', 'RGBA'):  # palette / grey / 16-bit PNGs: reduce() and WebP want RGB(A)
                alpha = 'A' in img.getbands() or 'transparency' in img.info
                img = img.convert('RGBA' if alpha else 'RGB')
            img = img.reduce(factor) if factor > 1 else img.copy()
        height = max(1, round(img.height * width / img.width))
        img = img.resize((width, height), Image.LANCZOS)
        if WEBP:
            img = img.convert('RGBA' if 'A' in img.getbands() else 'RGB')
        else:
            if 'A' in img.getbands():
                bg = Image.new('RGB', img.size, (0, 0, 0))
                bg.paste(img, mask=img.getchannel('A'))
                img = bg
            img = img.convert('RGB')
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_name(out.name + f'.{os.getpid()}.tmp')
        if WEBP:
            img.save(tmp, 'WEBP', quality=86, method=4)
        else:
            img.save(tmp, 'JPEG', quality=88, optimize=True, progressive=True)
        os.replace(tmp, out)
        return out


def prune(cache_dir, keep):
    """Delete cached copies that are not in `keep` (sources renamed, edited or removed)."""
    d = Path(cache_dir)
    if not d.is_dir():
        return
    keep = {Path(p).name for p in keep}
    for f in d.iterdir():
        if f.is_file() and f.name not in keep:
            try:
                f.unlink()
            except OSError:
                pass


class Warmer:
    """Creates the copies the home page asks for, one picture at a time on a background thread, so the first
    switch to each mindscape is already fast. Stops with the bridge."""

    def __init__(self, cache_dir, list_sources, widths, log):
        self.cache_dir, self.list_sources, self.widths, self.log = cache_dir, list_sources, widths, log
        self.stopped = threading.Event()

    def start(self):
        if available():
            threading.Thread(target=self._run, name='scale-warmer', daemon=True).start()

    def _run(self):
        made, sources = 0, list(self.list_sources())
        for src in sources:
            for w in self.widths:
                if self.stopped.is_set():
                    return
                try:
                    existed = cache_path(self.cache_dir, src, w).is_file()
                    out = scaled(self.cache_dir, src, w)
                except (OSError, ValueError, MemoryError) as e:
                    self.log(f'scale: skipped {Path(src).name} ({e.__class__.__name__})')
                    continue
                if out:
                    made += not existed
        if self.stopped.is_set():
            return
        keep = []
        for src in sources:  # copies of every width stay; only those of renamed / edited / removed pictures go
            try:
                keep += [cache_path(self.cache_dir, src, w) for w in WIDTHS]
            except OSError:
                pass
        prune(self.cache_dir, keep)
        if made:
            self.log(f'scale: {made} screen-sized mindscape copies ready')
