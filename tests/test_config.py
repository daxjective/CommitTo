import os, json, tempfile, unittest
from datetime import date
from types import SimpleNamespace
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

    def test_no_window_is_dict(self):
        # Windows에선 콘솔 숨김 플래그, 그 외 OS에선 빈 dict(무영향)
        self.assertIsInstance(config.NO_WINDOW, dict)
        if os.name != "nt":
            self.assertEqual(config.NO_WINDOW, {})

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

    def test_build_engine_args_uses_given_month(self):
        # 넘겨준 날짜의 그 달로 파일명이 정해진다(월 선택의 토대).
        cfg = {"note_dir": "/tmp/notes", "repos": [{"path": "~/r"}]}
        note, _, _, _ = config.build_engine_args(cfg, date(2026, 5, 1))
        self.assertTrue(note.endswith("근무일지_2026-05.md"))

    def test_build_engine_args_note_dir_join_is_shape_aware(self):
        # Windows 호스트를 시뮬레이션: config 모듈의 os.path 를 ntpath 모듈로 통째 교체.
        # (Linux에선 os.path 가 곧 posixpath 라, os.path.join 만 패치하면 else 분기의
        #  posixpath.join 까지 같이 바뀌어 두 분기를 구분 못 한다. 모듈 자체를 바꿔야
        #  os.path.join=ntpath 이면서 직접 import한 posixpath.join 은 그대로 유지된다.)
        # 이러면 예전 버그(os.path.join 무조건 사용)는 POSIX note_dir에서 백슬래시가 섞여
        # 실패하고, 수정본(shape-aware 라우팅)만 통과한다.
        import ntpath, posixpath
        with mock.patch.object(config.os, "path", ntpath):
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

    def test_to_wsl_normalizes_backslashes(self):
        # wsl.exe 로 백슬래시 Windows 경로를 넘기면 구분자가 이스케이프로 먹혀 사라진다
        # ("C:\\a\\b" → "C:ab"). to_wsl 은 슬래시로 정규화해 넘겨야 한다.
        # 실제 wsl 없이 subprocess 를 목킹해 wslpath 에 넘어간 인자만 검증.
        captured = {}
        def fake_run(cmd, **kw):
            captured["cmd"] = cmd
            return SimpleNamespace(stdout="/mnt/c/x\n", returncode=0)
        with mock.patch.object(config.subprocess, "run", fake_run):
            out = config.to_wsl(r"C:\Users\me\CommiTomato\commitomato\engine.py")
        self.assertNotIn("\\", captured["cmd"][-1])
        self.assertEqual(captured["cmd"][-1],
                         "C:/Users/me/CommiTomato/commitomato/engine.py")
        self.assertEqual(out, "/mnt/c/x")

if __name__ == "__main__":
    unittest.main()
