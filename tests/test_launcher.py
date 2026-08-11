import socket, unittest
from unittest import mock
from commitomato import launcher

class LauncherTest(unittest.TestCase):
    def test_find_free_port_returns_open_one(self):
        port = launcher.find_free_port("127.0.0.1", [8770, 8771, 8772])
        s = socket.socket(); s.bind(("127.0.0.1", port)); s.close()  # 실제 바인드 가능

    def test_find_free_port_skips_busy(self):
        busy = socket.socket(); busy.bind(("127.0.0.1", 0))
        taken = busy.getsockname()[1]
        try:
            port = launcher.find_free_port("127.0.0.1", [taken, taken + 1, taken + 2])
            self.assertNotEqual(port, taken)
        finally:
            busy.close()

    def test_browser_command_none_when_no_browser(self):
        with mock.patch.object(launcher.shutil, "which", return_value=None):
            self.assertIsNone(launcher.browser_command("http://x"))

    def test_browser_command_uses_app_flag(self):
        with mock.patch.object(launcher.shutil, "which",
                               side_effect=lambda n: "/edge" if "edge" in n else None):
            cmd = launcher.browser_command("http://x")
            self.assertIn("--app=http://x", cmd)

if __name__ == "__main__":
    unittest.main()
