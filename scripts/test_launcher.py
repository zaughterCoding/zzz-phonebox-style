"""Offline tests for the launcher helpers (theme.config.json profile, avatar upload, URL validation)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from zzz_bridge import launcher  # noqa: E402

PNG = b'\x89PNG\r\n\x1a\n' + b'\0' * 32
JPG = b'\xff\xd8\xff\xe0' + b'\0' * 32


class LauncherTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / 'theme.config.example.json').write_text(json.dumps(
            {'bridge': 'http://127.0.0.1:37280', 'home': {'operator': 'Zaughter', 'avatar': ['agents/gemini.svg']}}),
            encoding='utf-8')
        self.saved = {k: getattr(launcher, k) for k in ('ROOT', 'CONFIG', 'EXAMPLE', 'AVATAR_DIR')}
        launcher.ROOT, launcher.CONFIG = root, root / 'theme.config.json'
        launcher.EXAMPLE, launcher.AVATAR_DIR = root / 'theme.config.example.json', root / 'local-assets' / 'ui'
        self.root = root

    def tearDown(self):
        for k, v in self.saved.items():
            setattr(launcher, k, v)
        self.tmp.cleanup()

    def test_operator_seeds_config_from_example(self):
        self.assertEqual(launcher.profile()['operator'], 'Zaughter')
        launcher.set_operator('  哈基米 ')
        cfg = json.loads(launcher.CONFIG.read_text(encoding='utf-8'))
        self.assertEqual(cfg['home']['operator'], '哈基米')
        self.assertEqual(cfg['bridge'], 'http://127.0.0.1:37280')
        for bad in ('', ' ', 'x' * 25, 'a\nb', None):
            with self.assertRaises(ValueError):
                launcher.set_operator(bad)

    def test_avatar_upload_replace_and_reset(self):
        launcher.save_avatar(PNG)
        p = launcher.profile()
        self.assertEqual(p['avatar'], 'local-assets/ui/avatar-custom.png')
        self.assertTrue(launcher.avatar_preview().startswith('/local-assets/ui/avatar-custom.png?v='))
        launcher.save_avatar(JPG)
        self.assertFalse((launcher.AVATAR_DIR / 'avatar-custom.png').exists())
        home = json.loads(launcher.CONFIG.read_text(encoding='utf-8'))['home']
        self.assertEqual(home['avatar'], ['local-assets/ui/avatar-custom.jpg', 'agents/gemini.svg'])
        launcher.reset_avatar()
        self.assertEqual(launcher.profile()['avatar'], '')
        home = json.loads(launcher.CONFIG.read_text(encoding='utf-8'))['home']
        self.assertEqual(home['avatar'], ['agents/gemini.svg'])

    def test_avatar_rejects_non_images(self):
        for bad in (b'', b'<svg/>', b'GIF8' + b'\0' * 10, b'\0' * (launcher.MAX_AVATAR + 1)):
            with self.assertRaises(ValueError):
                launcher.save_avatar(bad)

    def test_preview_never_escapes_asset_folders(self):
        (self.root / 'secret.png').write_bytes(PNG)
        launcher.write_config({'home': {'avatar': ['../secret.png', 'local-assets/../secret.png']}})
        self.assertEqual(launcher.avatar_preview(), '')

    def test_validate_http_url(self):
        self.assertEqual(launcher.validate_http_url('127.0.0.1:8765/'), 'http://127.0.0.1:8765')
        self.assertEqual(launcher.validate_http_url('https://pc.lan:8766'), 'https://pc.lan:8766')
        for bad in ('', 'ftp://x', 'http://u:p@x', 'http://x/?a=1', 'http://x:99999', 'javascript:alert(1)', 'http://a b'):
            with self.assertRaises(ValueError):
                launcher.validate_http_url(bad)


if __name__ == '__main__':
    unittest.main()
