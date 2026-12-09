"""Offline tests for screen-sized copies of large local pictures (scripts/zzz_bridge/scaled.py)."""
import hashlib
import io
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))

from zzz_bridge import scaled, server  # noqa: E402


@unittest.skipUnless(scaled.available(), 'Pillow is not installed')
class ScaledTest(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.src = self.root / 'big.png'
        Image.new('RGB', (4000, 2000), (200, 40, 10)).save(self.src)
        self.cache = self.root / 'cache'

    def tearDown(self):
        self.tmp.cleanup()

    def test_resizes_keeps_aspect_and_caches(self):
        from PIL import Image
        out = scaled.scaled(self.cache, self.src, 1280)
        with Image.open(out) as im:
            self.assertEqual(im.size, (1280, 640))
        self.assertEqual(scaled.scaled(self.cache, self.src, 1280), out)
        self.assertEqual(len(list(self.cache.iterdir())), 1)

    def test_palette_and_grey_pictures(self):
        from PIL import Image
        for mode in ('P', 'L', 'LA', 'I;16'):
            src = self.root / f'{mode.replace(";", "")}.png'
            Image.new('RGB', (2000, 1000), (90, 20, 200)).convert(mode).save(src)
            out = scaled.scaled(self.cache, src, 480)
            with Image.open(out) as im:
                self.assertEqual(im.size, (480, 240), mode)

    def test_small_picture_and_unknown_width_are_not_scaled(self):
        self.assertIsNone(scaled.scaled(self.cache, self.src, 4096))
        self.assertIsNone(scaled.scaled(self.cache, self.src, 1000))
        from PIL import Image
        small = self.root / 'small.png'
        Image.new('RGB', (300, 200)).save(small)
        self.assertIsNone(scaled.scaled(self.cache, small, 480))

    def test_preblur_is_darkened_and_cached_separately(self):
        from PIL import Image
        st = self.src.stat()
        key = f'{self.src.resolve()}|{st.st_mtime_ns}|{st.st_size}|240'
        legacy = hashlib.sha1(key.encode('utf-8')).hexdigest()[:20]
        plain = scaled.scaled(self.cache, self.src, 240)
        blurred = scaled.scaled(self.cache, self.src, 240, blur=True)
        self.assertEqual(plain.stem, legacy)
        self.assertNotEqual(plain, blurred)
        with Image.open(blurred) as im:
            self.assertEqual(im.size, (240, 120))
            self.assertLess(im.getpixel((120, 60))[0], 100)
        with mock.patch.object(Image, 'open', side_effect=AssertionError('cache miss')):
            self.assertEqual(scaled.scaled(self.cache, self.src, 240, blur=True), blurred)

    def test_preblur_preserves_dimensions_at_or_below_target(self):
        from PIL import Image
        for width in (120, 240):
            for webp in (False, scaled.WEBP):
                with self.subTest(width=width, webp=webp), mock.patch.object(scaled, 'WEBP', webp):
                    src = self.root / f'{width}.png'
                    Image.new('RGBA', (width, 80), (200, 40, 10, 255)).save(src)
                    out = scaled.scaled(self.cache, src, 240, blur=True)
                    with Image.open(out) as im:
                        self.assertEqual(im.size, (width, 80))
                        self.assertEqual(im.format, 'WEBP' if webp else 'JPEG')

    def test_warms_multiple_variants_with_one_source_open(self):
        from PIL import Image
        specs = (480, (240, True), (1280, False))
        with mock.patch.object(Image, 'open', wraps=Image.open) as opened:
            self.assertEqual(scaled.warm_source(self.cache, self.src, specs), 3)
            self.assertEqual(scaled.warm_source(self.cache, self.src, specs), 0)
            opened.assert_called_once_with(self.src)
        for width, blur in ((1280, False), (480, False), (240, True)):
            with Image.open(scaled.cache_path(self.cache, self.src, width, blur)) as im:
                self.assertEqual(im.size, (width, width // 2))

    def test_warmer_prunes_only_stale_or_removed_sources(self):
        removed = self.root / 'removed.png'
        removed.write_bytes(self.src.read_bytes())
        obsolete = scaled.scaled(self.cache, removed, 240, blur=True)
        removed.unlink()
        stale = scaled.scaled(self.cache, self.src, 240, blur=True)
        st = self.src.stat()
        os.utime(self.src, ns=(st.st_atime_ns, st.st_mtime_ns + 10**9))
        valid = [scaled.scaled(self.cache, self.src, w, blur) for w, blur in
                 ((1600, False), (1920, False), (480, False), (480, True))]
        newer = scaled.cache_path(self.cache, self.src, 240, blur=True)
        warmer = scaled.Warmer(self.cache, lambda: [self.src], server.MINDSCAPE_SPECS, lambda msg: None)
        warmer._run()
        self.assertTrue(all(path.is_file() for path in [*valid, newer]))
        self.assertFalse(stale.exists())
        self.assertFalse(obsolete.exists())

    def test_http_advertises_and_serves_preblur(self):
        from PIL import Image
        local = self.root / 'local-assets'
        folder = local / 'mindscapes'
        folder.mkdir(parents=True)
        self.src.rename(folder / self.src.name)
        path = 'local-assets/mindscapes/big.png'
        with mock.patch.object(server, 'ROOT', self.root), \
                mock.patch.object(server, 'SCALED_CACHE', self.cache), \
                mock.patch.dict(server.STATIC, {'local-assets': local}), \
                server.ThreadingHTTPServer(('127.0.0.1', 0), server.Handler) as httpd:
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                base = f'http://127.0.0.1:{httpd.server_port}'
                with urlopen(base + '/api/local-assets/mindscapes', timeout=5) as response:
                    self.assertEqual(json.load(response), {'files': [path], 'scaled': True, 'preblur': True})
                for blur in ('1', 'TRUE'):
                    with urlopen(f'{base}/{path}?w=240&blur={blur}', timeout=5) as response:
                        self.assertEqual(response.headers.get_content_type(), 'image/webp' if scaled.WEBP else 'image/jpeg')
                        with Image.open(io.BytesIO(response.read())) as im:
                            self.assertEqual(im.size, (240, 120))
                            self.assertLess(im.getpixel((120, 60))[0], 100)
                self.assertTrue(scaled.cache_path(self.cache, folder / self.src.name, 240, blur=True).is_file())
            finally:
                httpd.shutdown()
                thread.join()

    def test_edited_source_gets_a_new_copy_and_prune_drops_the_old(self):
        first = scaled.scaled(self.cache, self.src, 480)
        st = self.src.stat()
        os.utime(self.src, ns=(st.st_atime_ns, st.st_mtime_ns + 10**9))
        second = scaled.scaled(self.cache, self.src, 480)
        self.assertNotEqual(first, second)
        scaled.prune(self.cache, [second])
        self.assertFalse(first.exists())
        self.assertTrue(second.exists())


if __name__ == '__main__':
    unittest.main()
