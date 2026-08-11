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

    def test_build_engine_args_note_dir_join_is_shape_aware(self):
        # Windows 호스트를 시뮬레이션: os.path.join 을 ntpath.join(백슬래시 구분자)로 패치.
        # 이러면 예전 버그(os.path.join 무조건 사용) 코드는 POSIX note_dir에서 백슬래시가
        # 섞여 이 테스트가 실패하고, 수정본(shape-aware 라우팅)만 통과한다.
        import ntpath, posixpath
        with mock.patch.object(config.os.path, "join", ntpath.join):
            # POSIX note_dir → posixpath.join 으로 라우팅 → 슬래시 유지
            posix_cfg = {"note_dir": "/home/u/notes", "note_prefix": "근무일지",
                         "repos": [{"path": "~/r"}]}
            note, _, _, _ = config.build_engine_args(posix_cfg, date(2026, 8, 11))
            self.assertEqual(note, posixpath.join("/home/u/notes", "근무일지_2026-08.md"))
            self.assertNotIn("\\", note)
            # Windows note_dir → os.path.join(ntpath) 로 라우팅 → 백슬래시 사용
            win_cfg = {"note_dir": r"C:\Users\me\notes", "note_prefix": "근무일지",
                       "repos": [{"path": "~/r"}]}
            wnote, _, _, _ = config.build_engine_args(win_cfg, date(2026, 8, 11))
            self.assertEqual(wnote, ntpath.join(r"C:\Users\me\notes", "근무일지_2026-08.md"))
            self.assertIn("\\", wnote)

if __name__ == "__main__":
    unittest.main()
