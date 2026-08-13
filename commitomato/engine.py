#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
근무일지/작업일지 자동 초안 생성기 (범용판).

하나 이상의 git 저장소에서 이번 달 커밋 이력을 긁고, 오늘 아직 커밋되지 않은
수정 파일을 폴더 단위로 집계해서, 마크다운 노트 안 '자동 초안' 구역만 다시 쓴다.

기록 신호 2가지:
  1) git 커밋 이력 — 그 달 전체를 매번 다시 그림 (날짜가 남아 되돌릴 수 있음, 텍스트 좋음)
  2) 파일 수정시각 — "오늘" 만진 파일을 포착 (커밋 안 한 날도 잡힘, 텍스트는 거침)

핵심: 파일 수정시각은 "오늘"만 믿을 수 있으므로(나중에 또 만지면 날짜가 덮임),
      매일 실행해서 그날치를 '자동 초안'에 누적 저장해야 한다. 과거에 이미 쌓인
      날은 보존하고, 커밋이 생긴 날은 git 텍스트로 자동 승격시킨다.

규칙:
  - 노트 안 '정리본'(제출용) 구역은 절대 건드리지 않는다.
  - '자동 초안' 구역(마커 사이)만 다시 만든다: (기존 누적) + (이번 달 git) + (오늘 파일).

사용 예:
  python3 gen_worklog.py --note "40.일지/근무일지_2026-07.md" \\
      --repo /home/user/work-repo \\
      --repo /home/user/shared-repo:me@company.com \\
      --scan-repo /home/user/work-repo
"""

import argparse
import calendar
import os
import re
import subprocess
import sys
from datetime import date, datetime

AUTO_START = "<!-- WORKLOG:AUTO:START -->"
AUTO_END = "<!-- WORKLOG:AUTO:END -->"
KO_WEEKDAY = ["월", "화", "수", "목", "금", "토", "일"]
HEADER_RE = re.compile(r"^\*\*(\d{1,2})/(\d{1,2})\([월화수목금토일]\)\*\*\s*$")
NOCOMMIT_TAG = "커밋 없음"


def parse_args():
    p = argparse.ArgumentParser(description="git 커밋 + 파일수정 기반 근무일지 자동 초안 생성")
    p.add_argument("--note", required=True, help="갱신할 노트 경로 (없으면 새로 생성)")
    p.add_argument(
        "--repo", action="append", default=[], required=True,
        help="커밋을 긁어올 저장소. 'path' 또는 'path:author_email' (공동 저장소는 author로 본인 커밋만 필터). 여러 번 지정 가능",
    )
    p.add_argument(
        "--scan-repo", default=None,
        help="커밋 없는 날 파일 mtime으로 거친 초안을 뽑을 저장소 경로 (기본: 첫 --repo)",
    )
    p.add_argument("--title", default="근무일지", help="노트 H1/타입 제목 (기본: 근무일지)")
    p.add_argument(
        "--month", default=None,
        help="대상 월 YYYY-MM (기본: 이번 달). 과거 달을 주면 그 달 커밋만 긁고 mtime 스캔은 생략(백필)",
    )
    return p.parse_args()


def clean_subject(subj):
    s = subj.strip()
    m = re.match(r"^\w+(\([^)]*\))?:\s*(.+)$", s)
    if m and m.group(2):
        s = m.group(2).strip()
    if s.endswith(")") and " (" in s:
        head, _, tail = s.partition(" (")
        s = f"{head} — {tail[:-1]}"
    return s


def _git_log_days(repo, author, first_day, until):
    if not os.path.isdir(os.path.join(repo, ".git")):
        return {}
    cmd = [
        "git", "-C", repo, "log",
        f"--since={first_day.isoformat()} 00:00:00",
        f"--until={until.isoformat()} 23:59:59",
        "--no-merges",
        "--date=format:%Y-%m-%d",
        "--pretty=%ad\t%s",
    ]
    if author:
        cmd.append(f"--author={author}")
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL).decode("utf-8", "replace")
    except Exception:
        return {}
    by_day = {}
    for line in out.splitlines():
        if "\t" not in line:
            continue
        d_str, subj = line.split("\t", 1)
        try:
            d = datetime.strptime(d_str, "%Y-%m-%d").date()
        except ValueError:
            continue
        by_day.setdefault(d, [])
        cleaned = clean_subject(subj)
        if cleaned not in by_day[d]:
            by_day[d].append(cleaned)
    return by_day


def collect_commits(repos, first_day, until):
    """repos: [(path, author_or_None), ...]. {date: [bullet,...]}"""
    merged = {}
    for repo, author in repos:
        for d, bullets in _git_log_days(repo, author, first_day, until).items():
            merged.setdefault(d, [])
            for b in bullets:
                if b not in merged[d]:
                    merged[d].append(b)
    return merged


def scan_today_files(repo, today):
    """오늘 만진 파일을 최상위 폴더별로 세어 거친 초안 bullet 리스트로."""
    if not repo or not os.path.isdir(repo):
        return []
    day_start = datetime(today.year, today.month, today.day).timestamp()
    day_end = day_start + 86400
    buckets = {}
    for root, dirs, files in os.walk(repo):
        if ".git" in dirs:
            dirs.remove(".git")
        for fn in files:
            if fn.endswith(":Zone.Identifier"):
                continue
            path = os.path.join(root, fn)
            try:
                m = os.path.getmtime(path)
            except OSError:
                continue
            if not (day_start <= m < day_end):
                continue
            rel = os.path.relpath(path, repo)
            parts = rel.split(os.sep)
            label = parts[0] if len(parts) > 1 else "기타"
            buckets[label] = buckets.get(label, 0) + 1
    if not buckets:
        return []
    bullets = []
    for label in sorted(buckets, key=lambda k: (-buckets[k], k)):
        bullets.append(f"{label} 관련 파일 작업 ({NOCOMMIT_TAG} · {buckets[label]}건)")
    return bullets


def parse_existing_auto(content, year):
    if not content or AUTO_START not in content or AUTO_END not in content:
        return {}
    inner = content.split(AUTO_START, 1)[1].split(AUTO_END, 1)[0]
    days = {}
    cur = None
    for line in inner.splitlines():
        mh = HEADER_RE.match(line.strip())
        if mh:
            mo, da = int(mh.group(1)), int(mh.group(2))
            try:
                cur = date(year, mo, da)
            except ValueError:
                cur = None
            if cur:
                days.setdefault(cur, [])
            continue
        s = line.strip()
        if cur and s.startswith("- "):
            b = s[2:].strip()
            if b and b not in days[cur]:
                days[cur].append(b)
        elif s == "":
            cur = None
    return days


def render_auto(days, today):
    lines = [f"> 🤖 자동 초안 (커밋 + 파일수정 기록) · 갱신 {today.isoformat()}", ""]
    if not days:
        lines.append("> (이번 달 기록이 아직 없어요.)")
        return "\n".join(lines)
    for d in sorted(days):
        if not days[d]:
            continue
        lines.append(f"**{d.month}/{d.day}({KO_WEEKDAY[d.weekday()]})**")
        for b in days[d]:
            lines.append(f"- {b}")
        lines.append("")
    lines.append(f"*(‘{NOCOMMIT_TAG}’ 줄은 파일 기록만 있는 거친 초안 → 정리본에서 다듬으세요)*")
    return "\n".join(lines).rstrip() + "\n"


def note_template(target, title, auto_block):
    ym = target.strftime("%Y-%m")
    return f"""---
type: {title}
month: {ym}
---
# {title} {ym}

> ✍️ **정리본**을 다듬어 제출하세요. 아래 **자동 초안**은 실행할 때마다 다시 만들어지니 손대지 마세요.

## ✍️ 정리본 (제출용 — 여기를 다듬으세요)

(자동 초안을 참고해 다듬은 최종 문장을 여기에.)

## 🤖 자동 초안 (실행할 때마다 갱신 — 손대지 마세요)

{AUTO_START}
{auto_block}
{AUTO_END}
"""


def replace_auto(content, auto_block):
    if AUTO_START in content and AUTO_END in content:
        pre = content.split(AUTO_START, 1)[0]
        post = content.split(AUTO_END, 1)[1]
        return f"{pre}{AUTO_START}\n{auto_block}\n{AUTO_END}{post}"
    return (
        content.rstrip()
        + "\n\n## 🤖 자동 초안 (실행할 때마다 갱신 — 손대지 마세요)\n\n"
        + f"{AUTO_START}\n{auto_block}\n{AUTO_END}\n"
    )


def parse_repo_arg(spec):
    if ":" in spec and "@" in spec.split(":", 1)[1]:
        path, author = spec.split(":", 1)
        return path, author
    return spec, None


def parse_month(spec, today):
    """--month 값('YYYY-MM')을 그 달 1일로. 없거나 형식이 틀리면 이번 달 1일."""
    if spec:
        try:
            dt = datetime.strptime(spec.strip(), "%Y-%m")
            return date(dt.year, dt.month, 1)
        except ValueError:
            pass
    return today.replace(day=1)


def main():
    args = parse_args()
    today = date.today()
    target = parse_month(args.month, today)      # 대상 월 1일
    first_day = target
    last_day = target.replace(day=calendar.monthrange(target.year, target.month)[1])
    until = min(today, last_day)                 # 이번 달은 오늘까지, 과거 달은 말일까지
    is_current_month = (target.year == today.year and target.month == today.month)

    repos = [parse_repo_arg(r) for r in args.repo]
    scan_repo = args.scan_repo or (repos[0][0] if repos else None)

    note_path = args.note
    note_dir = os.path.dirname(note_path)
    if note_dir:
        os.makedirs(note_dir, exist_ok=True)

    existing = None
    if os.path.exists(note_path):
        with open(note_path, "r", encoding="utf-8") as f:
            existing = f.read()

    merged = parse_existing_auto(existing, first_day.year)

    git_days = collect_commits(repos, first_day, until)
    for d, bullets in git_days.items():
        merged[d] = bullets

    # 파일 mtime은 "오늘"만 유효하므로(과거는 못 믿음) 대상이 이번 달일 때만 오늘치 스캔
    if is_current_month and not (today in git_days):
        tb = scan_today_files(scan_repo, today)
        if tb:
            merged[today] = tb

    auto_block = render_auto(merged, today)

    if existing is not None:
        new_content = replace_auto(existing, auto_block)
    else:
        new_content = note_template(target, args.title, auto_block)

    with open(note_path, "w", encoding="utf-8") as f:
        f.write(new_content)

    print(f"갱신 완료: {note_path}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"오류: {e}", file=sys.stderr)
        sys.exit(1)
