import json, os, tempfile, threading, unittest, urllib.request
from unittest import mock
from commitomato import server

def _req(url, method="GET", data=None):
    body = json.dumps(data).encode() if data is not None else None
    r = urllib.request.Request(url, data=body, method=method,
                               headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r) as resp:
        return resp.status, resp.read().decode("utf-8")

class ServerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfgp = os.path.join(self.tmp.name, "config.json")
        self.srv = server.make_server("127.0.0.1", 0, self.cfgp)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()
    def base(self, p):
        return f"http://127.0.0.1:{self.port}{p}"

    def test_index_served(self):
        st, body = _req(self.base("/"))
        self.assertEqual(st, 200)
        self.assertIn("settingsView", body)

    def test_get_config_defaults(self):
        st, body = _req(self.base("/api/config"))
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(body)["note_prefix"], "근무일지")

    def test_post_config_roundtrip(self):
        st, _ = _req(self.base("/api/config"), "POST",
                     {"email": "me@ex.com", "repos": [{"path": "~/r"}]})
        self.assertEqual(st, 200)
        _, body = _req(self.base("/api/config"))
        self.assertEqual(json.loads(body)["email"], "me@ex.com")

    def test_update_runs_engine_native(self):
        import subprocess
        from datetime import date
        repo = os.path.join(self.tmp.name, "r")
        os.makedirs(repo)
        for a in (["init"], ["config","user.email","me@ex.com"],
                  ["config","user.name","Me"]):
            subprocess.run(["git","-C",repo,*a], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        open(os.path.join(repo,"x.txt"),"w").close()
        subprocess.run(["git","-C",repo,"add","x.txt"], check=True)
        subprocess.run(["git","-C",repo,"commit","-m","feat: 서버 경유 커밋"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _req(self.base("/api/config"), "POST", {
            "note_dir": self.tmp.name, "runner": "native",
            "repos": [{"path": repo}]})
        st, body = _req(self.base("/api/update"), "POST", {})
        self.assertEqual(st, 200)
        res = json.loads(body)
        self.assertTrue(res["ok"], res["log"])
        self.assertIn("갱신 완료", res["log"])
        self.assertTrue(res["note_path"].endswith(".md"))

    def test_note_content_reads_target_file(self):
        _req(self.base("/api/config"), "POST",
             {"note_dir": self.tmp.name, "note_prefix": "근무일지",
              "runner": "native", "repos": []})
        tgt = json.loads(_req(self.base("/api/target?month=2026-05"))[1])
        p = os.path.join(self.tmp.name, tgt["name"])
        with open(p, "w", encoding="utf-8") as f:
            f.write("# 테스트 노트\n\n- 항목 하나")
        st, body = _req(self.base("/api/note-content?month=2026-05"))
        self.assertEqual(st, 200)
        d = json.loads(body)
        self.assertTrue(d["ok"])
        self.assertEqual(d["name"], "근무일지_2026-05.md")
        self.assertIn("테스트 노트", d["text"])

    def test_note_content_missing_is_not_ok(self):
        _req(self.base("/api/config"), "POST",
             {"note_dir": self.tmp.name, "runner": "native", "repos": []})
        d = json.loads(_req(self.base("/api/note-content?month=2099-01"))[1])
        self.assertFalse(d["ok"])
        self.assertEqual(d["text"], "")

    def test_target_route_accepts_month(self):
        _req(self.base("/api/config"), "POST",
             {"note_dir": "/notes", "note_prefix": "근무일지", "repos": []})
        st, body = _req(self.base("/api/target?month=2026-05"))
        self.assertEqual(st, 200)
        d = json.loads(body)
        self.assertEqual(d["name"], "근무일지_2026-05.md")

    def test_update_passes_month_to_engine(self):
        from types import SimpleNamespace
        captured = {}
        def fake_run(cmd, **kw):
            captured["cmd"] = cmd
            return SimpleNamespace(returncode=0,
                                   stdout="갱신 완료: /notes/근무일지_2026-05.md\n", stderr="")
        _req(self.base("/api/config"), "POST",
             {"note_dir": "/notes", "runner": "native", "repos": [{"path": "/r"}]})
        with mock.patch.object(server.subprocess, "run", fake_run):
            st, body = _req(self.base("/api/update"), "POST", {"month": "2026-05"})
        self.assertEqual(st, 200)
        self.assertTrue(json.loads(body)["ok"])
        cmd = captured["cmd"]
        self.assertIn("--month", cmd)
        self.assertEqual(cmd[cmd.index("--month") + 1], "2026-05")

    def test_open_route_opens_selected_month_file(self):
        from unittest import mock
        called = {}
        _req(self.base("/api/config"), "POST",
             {"note_dir": self.tmp.name, "runner": "native", "repos": []})
        tgt = json.loads(_req(self.base("/api/target?month=2026-05"))[1])
        with open(os.path.join(self.tmp.name, tgt["name"]), "w", encoding="utf-8"):
            pass
        with mock.patch.object(server, "_open_path",
                               lambda t: called.__setitem__("t", t) or True):
            st, body = _req(self.base("/api/open"), "POST", {"month": "2026-05"})
        self.assertEqual(st, 200)
        d = json.loads(body)
        self.assertTrue(d["ok"])
        self.assertTrue(called["t"].endswith("근무일지_2026-05.md"))

    def test_open_route_missing_file_not_ok(self):
        _req(self.base("/api/config"), "POST",
             {"note_dir": self.tmp.name, "runner": "native", "repos": []})
        st, body = _req(self.base("/api/open"), "POST", {"month": "2099-01"})
        self.assertFalse(json.loads(body)["ok"])

    def test_open_folder_route(self):
        from unittest import mock
        called = {}
        with mock.patch.object(server, "_open_path",
                               lambda t: (called.__setitem__("t", t) or True)):
            _req(self.base("/api/config"), "POST",
                 {"note_dir": "/x", "runner": "native", "repos": []})
            st, body = _req(self.base("/api/open-folder"), "POST",
                            {"path": "/home/u/proj"})
        self.assertEqual(st, 200)
        self.assertTrue(json.loads(body)["ok"])
        self.assertEqual(called["t"], "/home/u/proj")   # ~ 확장 대상 아님 → 그대로

    def test_pick_folder_route(self):
        from unittest import mock
        from types import SimpleNamespace
        with mock.patch.object(server.subprocess, "run",
                               lambda *a, **k: SimpleNamespace(stdout="/picked/dir\n")):
            st, body = _req(self.base("/api/pick-folder"), "POST", {"initial": ""})
        self.assertEqual(st, 200)
        d = json.loads(body)
        self.assertTrue(d["ok"])
        self.assertEqual(d["path"], "/picked/dir")

    def test_scan_repos_route(self):
        from unittest import mock
        with mock.patch.object(server, "scan_repos", lambda cfg: ["~/a", "~/b"]):
            st, body = _req(self.base("/api/scan-repos"), "POST", {})
        self.assertEqual(st, 200)
        d = json.loads(body)
        self.assertTrue(d["ok"])
        self.assertEqual(d["repos"], ["~/a", "~/b"])

    def test_target_route(self):
        _req(self.base("/api/config"), "POST",
             {"note_dir": "/notes", "note_prefix": "근무일지", "repos": []})
        st, body = _req(self.base("/api/target"))
        self.assertEqual(st, 200)
        d = json.loads(body)
        self.assertTrue(d["name"].startswith("근무일지_"))
        self.assertTrue(d["name"].endswith(".md"))
        self.assertTrue(d["path"].endswith(d["name"]))

    def test_doctor_route(self):
        _req(self.base("/api/config"), "POST", {"note_dir": "", "repos": []})
        d = json.loads(_req(self.base("/api/doctor"))[1])
        self.assertTrue(d["first_run"])
        self.assertGreaterEqual(len(d["checks"]), 2)
        _req(self.base("/api/config"), "POST",
             {"note_dir": "/x", "repos": [{"path": "~/r"}]})
        d = json.loads(_req(self.base("/api/doctor"))[1])
        self.assertFalse(d["first_run"])

class TargetDateTest(unittest.TestCase):
    def test_parses_valid_month(self):
        from datetime import date
        self.assertEqual(server._target_date("2026-05"), date(2026, 5, 1))

    def test_bad_or_empty_month_falls_back_to_this_month(self):
        from datetime import date
        this_month = date.today().replace(day=1)
        self.assertEqual(server._target_date("garbage"), this_month)
        self.assertEqual(server._target_date(""), this_month)
        self.assertEqual(server._target_date(None), this_month)


class ExpandHomeTest(unittest.TestCase):
    def test_native_expands_tilde(self):
        self.assertEqual(server._expand_home("~/x", "native"),
                         os.path.expanduser("~/x"))

    def test_non_tilde_passthrough(self):
        self.assertEqual(server._expand_home("/abs/path", "native"), "/abs/path")
        self.assertEqual(server._expand_home("C:\\Users\\me\\notes", "native"),
                         "C:\\Users\\me\\notes")

    def test_repo_arg_preserves_email_suffix(self):
        self.assertEqual(
            server._expand_repo_arg("~/x:me@e.com", "native"),
            os.path.expanduser("~/x") + ":me@e.com")

    def test_repo_arg_no_email_passthrough(self):
        self.assertEqual(
            server._expand_repo_arg("~/x", "native"),
            os.path.expanduser("~/x"))

    @mock.patch("commitomato.server._wsl_home", return_value="/home/tester")
    def test_wsl_expands_tilde_with_wsl_home(self, _mock_home):
        self.assertEqual(server._expand_home("~/ais/qa", "wsl"),
                         "/home/tester/ais/qa")

    @mock.patch("commitomato.server._wsl_home", return_value="/home/tester")
    def test_wsl_repo_arg_preserves_email_suffix(self, _mock_home):
        self.assertEqual(
            server._expand_repo_arg("~/ais/qa:me@e.com", "wsl"),
            "/home/tester/ais/qa:me@e.com")


if __name__ == "__main__":
    unittest.main()
