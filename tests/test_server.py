import json, os, tempfile, threading, unittest, urllib.request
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
        self.assertIn("CommiTomato", body)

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

if __name__ == "__main__":
    unittest.main()
