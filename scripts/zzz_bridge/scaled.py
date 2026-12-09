"""Screen-sized copies of large local pictures (mindscapes are often 8-10K PNGs of ~20 MB).

A phone decoding a 10544x5832 PNG needs ~250 MB and seconds of main-thread time per switch: the home page stalls and
its countdown freezes. With Pillow installed the bridge serves `?w=<width>` requests from a disk cache of resized
copies (local-assets/.scaled-cache/, never committed) and warms that cache in the background. Without Pillow the
original file is served, exactly as before.
"""
import hashlib
import os
import threading
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

WIDTHS = (240, 480, 960, 1280, 1600, 1920, 2560)

try:
    from PIL import Image, ImageEnhance, ImageFilter, features
    Image.MAX_IMAGE_PIXELS = None  # local, trusted pictures far above Pillow's decompression-bomb default
    WEBP = features.check('webp')
except ImportError:  # optional dependency
    Image = None
    WEBP = False

_locks = {}
_locks_guard = threading.Lock()
_requests = 0
_priority = threading.Condition()


def available():
    return Image is not None


def _lock(key):
    with _locks_guard:
        return _locks.setdefault(key, threading.Lock())


@contextmanager
def request_priority():
    global _requests
    with _priority:
        _requests += 1
    try:
        yield
    finally:
        with _priority:
            _requests -= 1
            if not _requests:
                _priority.notify_all()


def cache_path(cache_dir, src, width, blur=False):
    st = src.stat()
    key = f'{src.resolve()}|{st.st_mtime_ns}|{st.st_size}|{width}' + ('|blur' if blur else '')
    key = hashlib.sha1(key.encode('utf-8')).hexdigest()[:20]
    return Path(cache_dir) / (key + ('.webp' if WEBP else '.jpg'))


def scaled(cache_dir, src, width, blur=False):
    """Return a cached copy, or None for unsupported requests or unblurred originals already small enough."""
    if Image is None or width not in WIDTHS:
        return None
    src = Path(src)
    out = cache_path(cache_dir, src, width, blur)
    _generate(src, [(width, blur, out)])
    return out if out.is_file() else None


def warm_source(cache_dir, src, specs):
    """Generate missing variants in one decode and return the number created."""
    if not available():
        return 0
    src = Path(src)
    specs = {(spec, False) if isinstance(spec, int) else tuple(spec) for spec in specs}
    variants = [(w, blur, cache_path(cache_dir, src, w, blur))
                for w, blur in sorted(specs, reverse=True) if w in WIDTHS]
    return _generate(src, variants, background=True)


def _generate(src, variants, background=False):
    made = 0
    with ExitStack() as stack:
        original = base = source_width = None
        for width, blur, out in variants:
            if out.is_file():
                continue
            if background:
                with _priority:
                    _priority.wait_for(lambda: not _requests)
            with _lock(str(out)):
                if out.is_file():
                    continue
                if source_width is None:
                    original = stack.enter_context(Image.open(src))
                    source_width, source_height = original.size
                if source_width <= width and not blur:
                    continue
                if base is None:
                    factor = max(1, source_width // (width * 2))
                    if factor > 1:
                        original.draft(None, (original.width // factor, original.height // factor))
                    base = original
                    if base.mode not in ('RGB', 'RGBA'):
                        alpha = 'A' in base.getbands() or 'transparency' in base.info
                        base = base.convert('RGBA' if alpha else 'RGB')
                if base.width > width:
                    height = max(1, round(source_height * width / source_width))
                    base = base.resize((width, height), Image.LANCZOS, reducing_gap=2)
                if original is not None and base is not original:
                    original.close()  # Release the full-size decode before yielding to HTTP.
                    original = None
                _save(base, out, blur)
                made += 1
    return made


def _save(img, out, blur):
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(radius=9))
        img = ImageEnhance.Color(img).enhance(1.28)
        img = ImageEnhance.Brightness(img).enhance(0.36)
    if not WEBP and 'A' in img.getbands():
        bg = Image.new('RGB', img.size, (0, 0, 0))
        bg.paste(img, mask=img.getchannel('A'))
        img = bg
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp_dir:
        tmp = Path(tmp_dir) / out.name
        if WEBP:
            img.save(tmp, 'WEBP', quality=80 if blur else 86, method=4)
        else:
            img.save(tmp, 'JPEG', quality=84 if blur else 88, optimize=True, progressive=True)
        os.replace(tmp, out)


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
        self.cache_dir, self.list_sources, self.specs, self.log = cache_dir, list_sources, tuple(widths), log
        self.stopped = threading.Event()

    def start(self):
        if available():
            threading.Thread(target=self._run, name='scale-warmer', daemon=True).start()

    def _run(self):
        made, sources = 0, list(self.list_sources())
        for src in sources:
            if self.stopped.is_set():
                return
            try:
                made += warm_source(self.cache_dir, src, self.specs)
            except (OSError, ValueError, MemoryError) as e:
                self.log(f'scale: skipped {Path(src).name} ({e.__class__.__name__})')
        if self.stopped.is_set():
            return
        keep = []
        for src in sources:  # copies of every width stay; only those of renamed / edited / removed pictures go
            try:
                keep += [cache_path(self.cache_dir, src, w, blur) for w in WIDTHS for blur in (False, True)]
            except OSError:
                pass
        prune(self.cache_dir, keep)
        if made:
            self.log(f'scale: {made} screen-sized mindscape copies ready')
