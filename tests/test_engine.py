import os, subprocess, tempfile, unittest
from datetime import date
from committo import engine

ENGINE = os.path.join(os.path.dirname(__file__), "..", "committo", "engine.py")

def _git(repo, *args):
    subprocess.run(["git", "-C", repo, *args], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def _git_commit_at(repo, when, msg):
    # author/committer date를 함께 고정해야 git log --since/--until(커밋일 기준)와
    # %ad(작성일 기준) 둘 다 그 날짜로 잡힌다.
    env = dict(os.environ, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    subprocess.run(["git", "-C", repo, "commit", "-m", msg], check=True, env=env,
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

    def test_month_targets_past_and_skips_out_of_range(self):
        # --month 2026-05 로 과거 달을 지정하면 그 달 커밋만 긁고, 오늘 커밋은 제외.
        # frontmatter month 도 대상 월(2026-05)로 찍힌다.
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "repo")
            os.makedirs(repo)
            _git(repo, "init")
            _git(repo, "config", "user.email", "me@ex.com")
            _git(repo, "config", "user.name", "Me")
            open(os.path.join(repo, "old.txt"), "w").close()
            _git(repo, "add", "old.txt")
            _git_commit_at(repo, "2026-05-15T10:00:00", "feat: 5월 작업")
            open(os.path.join(repo, "new.txt"), "w").close()
            _git(repo, "add", "new.txt")
            _git(repo, "commit", "-m", "feat: 오늘 작업")   # 실제 오늘 = 대상 월 밖
            note = os.path.join(tmp, "근무일지_2026-05.md")
            out = subprocess.run(
                ["python3", ENGINE, "--note", note, "--repo", repo, "--month", "2026-05"],
                capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            with open(note, encoding="utf-8") as f:
                body = f.read()
            self.assertIn("5월 작업", body)
            self.assertNotIn("오늘 작업", body)      # 대상 월(2026-05) 밖 → 제외
            self.assertIn("month: 2026-05", body)    # frontmatter가 대상 월

    def test_month_year_boundary_december(self):
        # 연말 경계: --month 2025-12 는 12월만. 직전 11월/다음 해 1월은 both 경계에서 제외.
        # (--since 2025-12-01, --until 2025-12-31 이 연도까지 정확히 걸리는지)
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "repo")
            os.makedirs(repo)
            _git(repo, "init")
            _git(repo, "config", "user.email", "me@ex.com")
            _git(repo, "config", "user.name", "Me")
            for fn, when, msg in [
                ("nov.txt", "2025-11-30T10:00:00", "feat: 11월 말일 작업"),
                ("dec.txt", "2025-12-15T10:00:00", "feat: 12월 중순 작업"),
                ("jan.txt", "2026-01-02T10:00:00", "feat: 1월 초 작업"),
            ]:
                open(os.path.join(repo, fn), "w").close()
                _git(repo, "add", fn)
                _git_commit_at(repo, when, msg)
            note = os.path.join(tmp, "근무일지_2025-12.md")
            out = subprocess.run(
                ["python3", ENGINE, "--note", note, "--repo", repo, "--month", "2025-12"],
                capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            with open(note, encoding="utf-8") as f:
                body = f.read()
            self.assertIn("12월 중순 작업", body)       # 대상 월 포함
            self.assertNotIn("11월 말일 작업", body)    # 직전 달(연말 아래 경계) 제외
            self.assertNotIn("1월 초 작업", body)       # 다음 해 1월(연초 위 경계) 제외
            self.assertIn("month: 2025-12", body)

    def test_month_leap_february_includes_29th(self):
        # 윤년 경계: 2024-02 의 말일은 29일. 말일을 28로 잘못 계산하면 2/29 커밋이
        # --until(2월 28일) 밖으로 밀려 빠진다. calendar.monthrange 윤년 처리 검증.
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "repo")
            os.makedirs(repo)
            _git(repo, "init")
            _git(repo, "config", "user.email", "me@ex.com")
            _git(repo, "config", "user.name", "Me")
            open(os.path.join(repo, "leap.txt"), "w").close()
            _git(repo, "add", "leap.txt")
            _git_commit_at(repo, "2024-02-29T12:00:00", "feat: 윤년 2월 29일 작업")
            note = os.path.join(tmp, "근무일지_2024-02.md")
            out = subprocess.run(
                ["python3", ENGINE, "--note", note, "--repo", repo, "--month", "2024-02"],
                capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            with open(note, encoding="utf-8") as f:
                body = f.read()
            self.assertIn("2/29", body)                 # 말일 커밋이 살아 있어야
            self.assertIn("윤년 2월 29일 작업", body)
            self.assertIn("month: 2024-02", body)

    def test_month_30day_boundary_june(self):
        # 30일 달 경계: 2025-06 말일=30일. 말일(6/30)은 포함, 다음 달 첫날(7/1)은 제외.
        # 말일을 31로 잘못 잡으면 date(2025,6,31)가 없어 엔진이 터지므로, 30 계산이어야만 통과.
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "repo")
            os.makedirs(repo)
            _git(repo, "init")
            _git(repo, "config", "user.email", "me@ex.com")
            _git(repo, "config", "user.name", "Me")
            for fn, when, msg in [
                ("jun30.txt", "2025-06-30T10:00:00", "feat: 6월 말일 작업"),
                ("jul01.txt", "2025-07-01T09:00:00", "feat: 7월 초 작업"),
            ]:
                open(os.path.join(repo, fn), "w").close()
                _git(repo, "add", fn)
                _git_commit_at(repo, when, msg)
            note = os.path.join(tmp, "근무일지_2025-06.md")
            out = subprocess.run(
                ["python3", ENGINE, "--note", note, "--repo", repo, "--month", "2025-06"],
                capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            with open(note, encoding="utf-8") as f:
                body = f.read()
            self.assertIn("6/30", body)                 # 말일(30일)이 창 안
            self.assertIn("6월 말일 작업", body)
            self.assertNotIn("7월 초 작업", body)        # 다음 달 첫날 = 창 밖
            self.assertIn("month: 2025-06", body)


class ParseMonthTest(unittest.TestCase):
    TODAY = date(2026, 8, 14)

    def test_parses_boundary_months(self):
        self.assertEqual(engine.parse_month("2025-12", self.TODAY), date(2025, 12, 1))
        self.assertEqual(engine.parse_month("2024-02", self.TODAY), date(2024, 2, 1))
        self.assertEqual(engine.parse_month("2026-01", self.TODAY), date(2026, 1, 1))

    def test_bad_or_empty_falls_back_to_this_month(self):
        first = date(2026, 8, 1)
        self.assertEqual(engine.parse_month("garbage", self.TODAY), first)
        self.assertEqual(engine.parse_month("2026-13", self.TODAY), first)   # 13월 → 폴백
        self.assertEqual(engine.parse_month("", self.TODAY), first)
        self.assertEqual(engine.parse_month(None, self.TODAY), first)


if __name__ == "__main__":
    unittest.main()
