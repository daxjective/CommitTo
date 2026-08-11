import os, json, tempfile, unittest
from datetime import date
from unittest import mock
from commitomato import config

class ConfigTest(unittest.TestCase):
    def test_load_defaults_when_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = config.load_config(os.path.join(tmp, "config.json"))
            self.assertEqual(cfg["note_prefix"], "근무일지")
            self.assertEqual(cfg["runner"], "auto")
            self.assertEqual(cfg["repos"], [])

    def test_save_then_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "config.json")
            cfg = config.load_config(p)
            cfg["email"] = "me@ex.com"
            cfg["repos"] = [{"path": "~/r1"}]
            config.save_config(cfg, p)
            again = config.load_config(p)
            self.assertEqual(again["email"], "me@ex.com")
            self.assertEqual(again["repos"], [{"path": "~/r1"}])

    def test_resolve_runner_forced(self):
        self.assertEqual(config.resolve_runner({"runner": "native"}), "native")
        self.assertEqual(config.resolve_runner({"runner": "wsl"}), "wsl")

    def test_resolve_runner_auto_linux(self):
        with mock.patch.object(config.os, "name", "posix"):
            self.assertEqual(config.resolve_runner({"runner": "auto"}), "native")

    def test_resolve_runner_auto_windows_with_wsl(self):
        with mock.patch.object(config.os, "name", "nt"), \
             mock.patch.object(config.shutil, "which", return_value="C:/wsl.exe"):
            self.assertEqual(config.resolve_runner({"runner": "auto"}), "wsl")

    def test_build_engine_args_applies_global_email(self):
        cfg = {"note_dir": "/tmp/notes", "note_prefix": "근무일지",
               "email": "me@ex.com",
               "repos": [{"path": "~/r1"}, {"path": "~/r2", "email": ""}]}
        note, scan, repos, title = config.build_engine_args(cfg, date(2026, 8, 11))
        self.assertTrue(note.endswith("근무일지_2026-08.md"))
        self.assertEqual(scan, "~/r1")
        self.assertEqual(repos, ["~/r1:me@ex.com", "~/r2"])  # r2는 email="" → 전체
        self.assertEqual(title, "근무일지")

    def test_build_engine_args_posix_note_dir_uses_forward_slash(self):
        import posixpath
        from datetime import date
        cfg = {"note_dir": "/home/u/notes", "note_prefix": "근무일지", "repos": [{"path": "~/r"}]}
        note, _, _, _ = config.build_engine_args(cfg, date(2026, 8, 11))
        self.assertEqual(note, posixpath.join("/home/u/notes", "근무일지_2026-08.md"))
        self.assertNotIn("\\", note)

if __name__ == "__main__":
    unittest.main()
