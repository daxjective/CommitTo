import os, subprocess, tempfile, unittest
from datetime import date

ENGINE = os.path.join(os.path.dirname(__file__), "..", "commitomato", "engine.py")

def _git(repo, *args):
    subprocess.run(["git", "-C", repo, *args], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

class EngineTest(unittest.TestCase):
    def test_creates_auto_block_from_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "repo")
            os.makedirs(repo)
            _git(repo, "init")
            _git(repo, "config", "user.email", "me@ex.com")
            _git(repo, "config", "user.name", "Me")
            open(os.path.join(repo, "a.txt"), "w").close()
            _git(repo, "add", "a.txt")
            _git(repo, "commit", "-m", "feat: 첫 커밋 테스트")
            note = os.path.join(tmp, "근무일지_test.md")
            out = subprocess.run(
                ["python3", ENGINE, "--note", note, "--repo", repo],
                capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("갱신 완료", out.stdout)
            with open(note, encoding="utf-8") as f:
                body = f.read()
            self.assertIn("<!-- WORKLOG:AUTO:START -->", body)
            self.assertIn("첫 커밋 테스트", body)  # clean_subject가 'feat:' 제거

if __name__ == "__main__":
    unittest.main()
