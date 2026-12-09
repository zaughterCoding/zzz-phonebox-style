"""Offline tests for screen-sized copies of large local pictures (scripts/zzz_bridge/scaled.py)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from zzz_bridge import scaled  # noqa: E402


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

    def test_edited_source_gets_a_new_copy_and_prune_drops_the_old(self):
        import os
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
