# CommiTomato Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** git 커밋 이력을 모아 근무일지 자동 초안을 만들고, 토마토 키캡 웹 GUI로 관리하는 독립 도구 `CommiTomato`를 만든다.

**Architecture:** Windows 파이썬이 표준 라이브러리 HTTP 서버를 로컬(127.0.0.1)에 띄우고, 브라우저 앱모드로 `ui/index.html`(목업)을 연다. GUI의 fetch가 `/api/*`를 호출하면 서버가 `engine.py`를 실행하는데, Windows+WSL이면 `wsl python3`로, 아니면 네이티브로 실행한다(runner 자동 판별). 설정은 `config.json`(git 제외)에 저장.

**Tech Stack:** Python 3 표준 라이브러리만 (http.server, subprocess, json, webbrowser, unittest). 외부 pip 의존성 0. 프론트는 순수 HTML/CSS/JS + 로컬 번들 woff2 폰트.

## Global Constraints

- **의존성:** 파이썬 **표준 라이브러리만**. pip 설치 0. 테스트도 `unittest`(stdlib)로.
- **엔진 인터페이스 불변:** `engine.py`는 원본을 그대로 이식. CLI = `--note`(필수) `--repo`(반복, `path` 또는 `path:author@email`) `--scan-repo` `--title`. 성공 시 stdout에 `갱신 완료: <경로>` 출력.
- **노트 마커:** `<!-- WORKLOG:AUTO:START -->` ~ `<!-- WORKLOG:AUTO:END -->` 구역만 갱신, "정리본" 불가침.
- **이식성:** 하드코딩 경로 금지. repo 경로 `~` 확장. 런처는 self-locating(`%~dp0`/`$(dirname)`).
- **runner:** `auto` = (os.name=='nt' and `wsl` 존재) → `wsl`, 아니면 `native`. `native`/`wsl` 강제 가능.
- **보안:** 서버는 `127.0.0.1`만 바인딩. `config.json`은 `.gitignore`.
- **UI 언어:** 한국어. 목업의 토마토 키캡 룩·타건음·픽셀폰트 로그 유지.
- **repo:** `daxjective/CommiTomato` **Private**.
- **작업 루트:** `C:\Users\cloocus\Documents\CommiTomato` = WSL `/mnt/c/Users/cloocus/Documents/CommiTomato`.

---

## File Structure

| 파일 | 책임 |
|---|---|
| `commitomato/__init__.py` | 패키지 마커 (빈 파일) |
| `commitomato/engine.py` | 커밋로그→자동초안 (원본 이식, 독립 실행 스크립트) |
| `commitomato/config.py` | config.json 로드/저장, 기본값, runner 판별, 경로변환, 엔진 인자 조립 |
| `commitomato/server.py` | HTTP 서버 + `/api/*` 핸들러 + 정적 서빙 |
| `commitomato/launcher.py` | 빈 포트 탐색 + 서버 기동 + 브라우저 앱모드 |
| `ui/index.html` | GUI (메인 + 설정, 단일 페이지) |
| `ui/fonts/*.woff2` | Pretendard 400·500·700·800 + Galmuri11 |
| `tests/test_engine.py` | 엔진 회귀 테스트 |
| `tests/test_config.py` | config 로드/저장·runner·인자조립 |
| `tests/test_server.py` | `/api/*` 엔드포인트 |
| `CommiTomato.bat` / `commitomato.sh` | 진입점 |
| `config.example.json` / `README.md` / `.gitignore` | 템플릿·문서·무시규칙 |

---

## Task 1: 스캐폴드 + 엔진 이식

**Files:**
- Create: `commitomato/__init__.py`, `commitomato/engine.py`, `.gitignore`, `tests/__init__.py`, `tests/test_engine.py`
- Run in: `/mnt/c/Users/cloocus/Documents/CommiTomato`

**Interfaces:**
- Produces: `commitomato/engine.py` 독립 스크립트. 실행 `python3 commitomato/engine.py --note <p> --repo <path[:email]> [--scan-repo <p>] [--title <t>]` → 노트 파일 생성/갱신 + stdout `갱신 완료: <p>`.

- [ ] **Step 1: git init + .gitignore**

```bash
cd /mnt/c/Users/cloocus/Documents/CommiTomato
git init -b main
```

`.gitignore`:
```
config.json
__pycache__/
*.pyc
```

- [ ] **Step 2: 엔진 원본을 그대로 복사**

```bash
mkdir -p commitomato tests
cp ~/.claude/skills/worklog/scripts/gen_worklog.py commitomato/engine.py
touch commitomato/__init__.py tests/__init__.py
```

- [ ] **Step 3: 엔진 회귀 테스트 작성 (실패 확인용)**

`tests/test_engine.py`:
```python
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
            body = open(note, encoding="utf-8").read()
            self.assertIn("<!-- WORKLOG:AUTO:START -->", body)
            self.assertIn("첫 커밋 테스트", body)  # clean_subject가 'feat:' 제거

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 4: 실패 확인**

Run: `cd /mnt/c/Users/cloocus/Documents/CommiTomato && python3 -m unittest tests.test_engine -v`
Expected: 만약 복사 누락이면 FAIL. 복사 정상이면 바로 PASS (엔진은 검증된 원본).

- [ ] **Step 5: PASS 확인 후 커밋**

```bash
python3 -m unittest tests.test_engine -v
git add -A && git commit -m "feat: 스캐폴드 + 엔진 이식 + 회귀 테스트"
```

---

## Task 2: config.py — 설정·runner·인자 조립

**Files:**
- Create: `commitomato/config.py`, `tests/test_config.py`

**Interfaces:**
- Consumes: 없음.
- Produces:
  - `PKG_DIR` (str) = 이 파일이 있는 `commitomato/` 절대경로.
  - `DEFAULTS` (dict).
  - `load_config(path=None) -> dict` : 없으면 DEFAULTS 복사본.
  - `save_config(cfg, path=None) -> None`.
  - `resolve_runner(cfg) -> "wsl"|"native"`.
  - `build_engine_args(cfg, today) -> (note_path:str, scan:str, repo_args:list[str], title:str)`.
  - `to_wsl(path)->str`, `to_win(path)->str`, `looks_windows(path)->bool`.

- [ ] **Step 1: 테스트 작성**

`tests/test_config.py`:
```python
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

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 실패 확인**

Run: `python3 -m unittest tests.test_config -v`
Expected: FAIL (`No module named ... config` 관련).

- [ ] **Step 3: config.py 구현**

`commitomato/config.py`:
```python
# -*- coding: utf-8 -*-
import json, os, shutil, subprocess

PKG_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG_PATH = os.path.join(PKG_DIR, "..", "config.json")

DEFAULTS = {
    "name": "",
    "email": "",
    "note_dir": "",
    "note_prefix": "근무일지",
    "runner": "auto",
    "repos": [],
}

def load_config(path=None):
    path = path or DEFAULT_CONFIG_PATH
    cfg = dict(DEFAULTS)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            cfg.update(json.load(f))
    return cfg

def save_config(cfg, path=None):
    path = path or DEFAULT_CONFIG_PATH
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)

def resolve_runner(cfg):
    r = cfg.get("runner", "auto")
    if r in ("wsl", "native"):
        return r
    if os.name == "nt" and shutil.which("wsl"):
        return "wsl"
    return "native"

def build_engine_args(cfg, today):
    prefix = (cfg.get("note_prefix") or "근무일지").strip()
    ym = today.strftime("%Y-%m")
    note_dir = cfg.get("note_dir") or "."
    note_path = os.path.join(note_dir, f"{prefix}_{ym}.md")
    global_email = (cfg.get("email") or "").strip()
    repo_args, scan = [], ""
    for i, r in enumerate(cfg.get("repos") or []):
        path = (r.get("path") or "").strip()
        if not path:
            continue
        if i == 0 or not scan:
            scan = path
        email = r.get("email")
        email = global_email if email is None else (email or "").strip()
        repo_args.append(f"{path}:{email}" if email else path)
    return note_path, scan, repo_args, prefix

def looks_windows(path):
    return "\\" in path or (len(path) > 1 and path[1] == ":")

def to_wsl(path):
    return subprocess.run(["wsl", "wslpath", "-a", path],
                          capture_output=True, text=True).stdout.strip()

def to_win(path):
    return subprocess.run(["wsl", "wslpath", "-w", path],
                          capture_output=True, text=True).stdout.strip()
```

- [ ] **Step 4: PASS 확인**

Run: `python3 -m unittest tests.test_config -v`
Expected: PASS (5개).

- [ ] **Step 5: 커밋**

```bash
git add -A && git commit -m "feat: config 로드/저장 + runner 판별 + 엔진 인자 조립"
```

---

## Task 3: server.py — 정적 서빙 + config 엔드포인트

**Files:**
- Create: `commitomato/server.py`, `tests/test_server.py`
- Create (임시 stub): `ui/index.html` (한 줄, Task 6에서 교체)

**Interfaces:**
- Consumes: `config.load_config/save_config` (Task 2).
- Produces:
  - `make_server(host, port, config_path) -> ThreadingHTTPServer`.
  - `Handler` (BaseHTTPRequestHandler 서브클래스).
  - 라우트: `GET /` → `ui/index.html`, `GET /ui/...` 정적, `GET /api/config`, `POST /api/config`.

- [ ] **Step 1: ui 임시 stub**

```bash
mkdir -p ui
printf '<!doctype html><title>CommiTomato</title><h1>ok</h1>' > ui/index.html
```

- [ ] **Step 2: 테스트 작성**

`tests/test_server.py`:
```python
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
        self.srv.shutdown(); self.tmp.cleanup()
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
```

- [ ] **Step 3: 실패 확인**

Run: `python3 -m unittest tests.test_server -v`
Expected: FAIL (server 모듈/`make_server` 없음).

- [ ] **Step 4: server.py 구현 (이 태스크 범위: 정적 + config)**

`commitomato/server.py`:
```python
# -*- coding: utf-8 -*-
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from commitomato import config

ROOT = os.path.dirname(config.PKG_DIR)          # repo 루트
UI_DIR = os.path.join(ROOT, "ui")

class Handler(BaseHTTPRequestHandler):
    config_path = None                          # make_server가 주입

    def log_message(self, *a):                  # 콘솔 소음 제거
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json_body(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        return json.loads(raw.decode("utf-8") or "{}")

    def _serve_static(self, rel):
        # rel: "" -> index.html, "ui/..." -> 파일
        if rel in ("", "/"):
            path = os.path.join(UI_DIR, "index.html")
        else:
            safe = os.path.normpath(rel).lstrip("/\\")
            if not safe.startswith("ui" + os.sep) and safe != "ui":
                return self._send(404, "not found", "text/plain; charset=utf-8")
            path = os.path.join(ROOT, safe)
        if not os.path.isfile(path):
            return self._send(404, "not found", "text/plain; charset=utf-8")
        ctype = ("text/html; charset=utf-8" if path.endswith(".html")
                 else "font/woff2" if path.endswith(".woff2")
                 else "application/octet-stream")
        with open(path, "rb") as f:
            self._send(200, f.read(), ctype)

    def do_GET(self):
        if self.path == "/api/config":
            return self._send(200, json.dumps(
                config.load_config(self.config_path), ensure_ascii=False))
        return self._serve_static(self.path)

    def do_POST(self):
        if self.path == "/api/config":
            cfg = self._json_body()
            config.save_config(cfg, self.config_path)
            return self._send(200, json.dumps({"ok": True}))
        return self._send(404, json.dumps({"ok": False, "error": "unknown route"}))

def make_server(host, port, config_path):
    handler = type("BoundHandler", (Handler,), {"config_path": config_path})
    return ThreadingHTTPServer((host, port), handler)
```

- [ ] **Step 5: PASS 확인**

Run: `python3 -m unittest tests.test_server -v`
Expected: PASS (3개).

- [ ] **Step 6: 커밋**

```bash
git add -A && git commit -m "feat: 로컬 서버 + 정적 서빙 + config API"
```

---

## Task 4: server.py — /api/update · /api/open · /api/quit

**Files:**
- Modify: `commitomato/server.py` (do_POST에 라우트 추가, 엔진 실행 로직)
- Modify: `tests/test_server.py` (update 테스트 추가)

**Interfaces:**
- Consumes: `config.build_engine_args`, `resolve_runner`, `to_wsl`, `to_win`, `looks_windows`, `PKG_DIR`.
- Produces:
  - `POST /api/update` → `{"ok":bool, "log":str, "note_path":str|null}`.
  - `POST /api/open` (body `{"note_path": "..."}`) → `{"ok":bool}`.
  - `POST /api/quit` → 서버 종료.
  - 헬퍼 `run_engine(cfg) -> dict`, `open_note(cfg, note_path) -> bool`.

- [ ] **Step 1: update 테스트 추가**

`tests/test_server.py`에 메서드 추가 (native runner + 임시 repo로 실제 엔진 구동):
```python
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
```

- [ ] **Step 2: 실패 확인**

Run: `python3 -m unittest tests.test_server.ServerTest.test_update_runs_engine_native -v`
Expected: FAIL (route 없음 → ok False/404).

- [ ] **Step 3: server.py에 엔진 실행 로직 추가**

`commitomato/server.py` 상단 import에 `import subprocess, sys, platform`, `from datetime import date` 추가. 그리고 헬퍼 + 라우트:
```python
ENGINE = os.path.join(config.PKG_DIR, "engine.py")

def run_engine(cfg):
    runner = config.resolve_runner(cfg)
    note, scan, repo_args, title = config.build_engine_args(cfg, date.today())
    if runner == "wsl":
        engine = config.to_wsl(ENGINE)
        note_arg = config.to_wsl(note) if config.looks_windows(note) else note
        cmd = ["wsl", "python3", engine, "--note", note_arg,
               "--scan-repo", scan, "--title", title]
    else:
        cmd = [sys.executable, ENGINE, "--note", note,
               "--scan-repo", scan, "--title", title]
    for ra in repo_args:
        cmd += ["--repo", ra]
    p = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = (p.stdout or "") + (p.stderr or "")
    note_path = None
    for line in out.splitlines():
        if line.startswith("갱신 완료:"):
            note_path = line.split(":", 1)[1].strip()
    return {"ok": p.returncode == 0, "log": out.strip(), "note_path": note_path}

def open_note(cfg, note_path):
    if not note_path:
        return False
    runner = config.resolve_runner(cfg)
    target = note_path
    if runner == "wsl" and note_path.startswith("/"):
        target = config.to_win(note_path)
    try:
        if os.name == "nt":
            os.startfile(target)                       # noqa
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", target])
        else:
            subprocess.Popen(["xdg-open", target])
        return True
    except Exception:
        return False
```
`do_POST`에 라우트 추가 (기존 `/api/config` 분기 뒤):
```python
        if self.path == "/api/update":
            cfg = config.load_config(self.config_path)
            return self._send(200, json.dumps(run_engine(cfg), ensure_ascii=False))
        if self.path == "/api/open":
            cfg = config.load_config(self.config_path)
            ok = open_note(cfg, self._json_body().get("note_path"))
            return self._send(200, json.dumps({"ok": ok}))
        if self.path == "/api/quit":
            self._send(200, json.dumps({"ok": True}))
            import threading
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
```

- [ ] **Step 4: PASS 확인**

Run: `python3 -m unittest tests.test_server -v`
Expected: PASS (4개, update 포함).

- [ ] **Step 5: 커밋**

```bash
git add -A && git commit -m "feat: /api/update·open·quit + runner별 엔진 실행"
```

---

## Task 5: launcher.py — 포트 탐색 + 브라우저 앱모드

**Files:**
- Create: `commitomato/launcher.py`, `tests/test_launcher.py`

**Interfaces:**
- Consumes: `server.make_server`.
- Produces:
  - `find_free_port(host, candidates) -> int`.
  - `browser_command(url) -> list[str] | None` (Edge/Chrome `--app`, 없으면 None).
  - `main()` : 포트 탐색 → 서버 스레드 → 브라우저 열기 → serve_forever.

- [ ] **Step 1: 테스트 작성**

`tests/test_launcher.py`:
```python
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
```

- [ ] **Step 2: 실패 확인**

Run: `python3 -m unittest tests.test_launcher -v`
Expected: FAIL.

- [ ] **Step 3: launcher.py 구현**

`commitomato/launcher.py`:
```python
# -*- coding: utf-8 -*-
import os, shutil, socket, subprocess, threading, time, webbrowser

from commitomato import config, server

HOST = "127.0.0.1"
PORTS = [8770, 8771, 8772, 8773, 8774]
BROWSERS = ["msedge", "chrome", "google-chrome", "chromium"]

def find_free_port(host, candidates):
    for p in candidates:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind((host, p)); return p
        except OSError:
            continue
        finally:
            s.close()
    s = socket.socket(); s.bind((host, 0)); p = s.getsockname()[1]; s.close()
    return p

def browser_command(url):
    for name in BROWSERS:
        exe = shutil.which(name) or shutil.which(name + ".exe")
        if exe:
            return [exe, f"--app={url}"]
    return None

def main():
    port = find_free_port(HOST, PORTS)
    srv = server.make_server(HOST, port, config.DEFAULT_CONFIG_PATH)
    url = f"http://{HOST}:{port}/"
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    time.sleep(0.3)
    cmd = browser_command(url)
    if cmd:
        subprocess.Popen(cmd)
    else:
        webbrowser.open(url)                 # 기본 브라우저 탭 폴백
    try:
        t.join()                             # /api/quit 가 srv.shutdown() 호출 시 종료
    except KeyboardInterrupt:
        srv.shutdown()

if __name__ == "__main__":
    main()
```
> 주: `/api/quit`(Task 4)가 별도 스레드에서 `server.shutdown()`을 호출하면 `serve_forever` 스레드가 끝나고 `t.join()`이 풀려 프로세스가 종료된다.

- [ ] **Step 4: PASS 확인**

Run: `python3 -m unittest tests.test_launcher -v`
Expected: PASS (4개).

- [ ] **Step 5: 커밋**

```bash
git add -A && git commit -m "feat: 런처 — 포트 탐색 + 브라우저 앱모드 + 폴백"
```

---

## Task 6: ui/index.html — 목업 이식 + API 연동 + 설정 화면

**Files:**
- Replace: `ui/index.html` (Task 3의 stub → 실제 GUI)

**Interfaces:**
- Consumes: `GET/POST /api/config`, `POST /api/update`, `POST /api/open`, `POST /api/quit`.

**기준:** 사용자가 제공한 "Tomato Keycap Edition" 목업을 베이스로 삼는다. 아래 변경만 가한다.

- [ ] **Step 1: 목업을 ui/index.html로 저장**

사용자 제공 목업 HTML 전체를 `ui/index.html`에 넣는다. (CSS/키캡/타건음 JS 그대로.)

- [ ] **Step 2: CDN 폰트 → 로컬 @font-face 교체**

`<style>` 최상단의 `@import ...pretendard...`, `@import ...Galmuri11...` 두 줄을 제거하고 아래로 교체:
```css
@font-face{font-family:'Pretendard';font-weight:400;src:url('ui/fonts/Pretendard-Regular.woff2') format('woff2');font-display:swap;}
@font-face{font-family:'Pretendard';font-weight:500;src:url('ui/fonts/Pretendard-Medium.woff2') format('woff2');font-display:swap;}
@font-face{font-family:'Pretendard';font-weight:700;src:url('ui/fonts/Pretendard-Bold.woff2') format('woff2');font-display:swap;}
@font-face{font-family:'Pretendard';font-weight:800;src:url('ui/fonts/Pretendard-ExtraBold.woff2') format('woff2');font-display:swap;}
@font-face{font-family:'Galmuri11';src:url('ui/fonts/Galmuri11.woff2') format('woff2');font-display:swap;}
```
> 폰트 파일은 Task 7에서 채운다. 지금은 폴백(system/monospace)으로 뜬다.

- [ ] **Step 3: 설정(⚙) 버튼 + 설정 뷰 추가**

헤더의 `ESC` 버튼 옆에 설정 버튼 추가:
```html
<button class="keycap btn-close" id="btnSettings" title="설정">⚙</button>
```
`.widget` 안, `.log-viewer` 뒤에 설정 패널(기본 숨김) 추가:
```html
<div class="settings" id="settingsView" style="display:none;margin-top:16px;">
  <label>이름 <input id="fName"></label>
  <label>이메일 <input id="fEmail"></label>
  <label>노트 폴더 <input id="fNoteDir" placeholder="/mnt/c/.../01.ais 또는 C:\..."></label>
  <div id="repoList"></div>
  <button class="keycap btn-secondary" id="btnAddRepo">+ 저장소 추가</button>
  <div style="margin-top:12px;">
    <button class="keycap btn-primary" id="btnSaveCfg">저장</button>
    <button class="keycap btn-close" id="btnCancelCfg">취소</button>
  </div>
</div>
```
간단한 스타일(입력칸·라벨 세로 배치)을 `<style>`에 추가:
```css
.settings label{display:block;font-size:12px;color:var(--text-sub);margin-bottom:8px;}
.settings input{width:100%;padding:8px;border-radius:8px;border:2px solid var(--key-white-shadow);font-family:inherit;margin-top:4px;}
.repo-row{display:flex;gap:6px;margin-bottom:6px;}
.repo-row input{flex:1;}
```

- [ ] **Step 4: 목업의 가짜 JS를 실제 fetch로 교체**

`btnUpdate`의 setTimeout 가짜 로직을 실제 호출로 교체:
```javascript
let lastNotePath = null;
document.getElementById('btnUpdate').addEventListener('click', async () => {
  if (isProcessing) return; isProcessing = true;
  appendDivider(); appendLog('실행 중... <span class="dim">(커밋/파일 기록 수집)</span>');
  try {
    const r = await fetch('/api/update', {method:'POST'});
    const res = await r.json();
    (res.log || '').split('\n').forEach(l => l && appendLog(escapeHtml(l)));
    if (res.ok && res.note_path) {
      lastNotePath = res.note_path;
      appendLog('<span class="success">✅ 완료</span> - [노트 열기]로 확인하세요.');
    } else {
      appendLog('<span class="highlight">⚠️ 갱신 실패 — 위 로그 확인</span>');
    }
  } catch(e){ appendLog('<span class="highlight">오류: '+escapeHtml(String(e))+'</span>'); }
  isProcessing = false;
});
function escapeHtml(s){return s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
```
`btnOpen`:
```javascript
document.getElementById('btnOpen').addEventListener('click', async () => {
  if (isProcessing) return;
  appendDivider(); appendLog('<span class="success">▶ 노트 앱을 호출합니다...</span>');
  await fetch('/api/open', {method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({note_path:lastNotePath})});
});
```
`ESC`(btn-close) `onclick="window.close()"`를 유지하되, 창 종료 시 서버도 끄도록 `<body>`에:
```javascript
window.addEventListener('unload', () => navigator.sendBeacon('/api/quit'));
```

- [ ] **Step 5: 설정 로드/저장 JS 추가**

```javascript
const $ = id => document.getElementById(id);
async function loadCfg(){
  const c = await (await fetch('/api/config')).json();
  $('fName').value=c.name||''; $('fEmail').value=c.email||''; $('fNoteDir').value=c.note_dir||'';
  $('repoList').innerHTML=''; (c.repos||[]).forEach(addRepoRow);
  if(!c.repos||!c.repos.length) addRepoRow({});
  return c;
}
function addRepoRow(r){
  const row=document.createElement('div'); row.className='repo-row';
  row.innerHTML=`<input class="rp" placeholder="~/repo/path" value="${(r.path||'')}">
    <input class="re" placeholder="이메일(선택)" value="${(r.email!=null?r.email:'')}">
    <button class="keycap btn-close rx">×</button>`;
  row.querySelector('.rx').onclick=()=>row.remove();
  $('repoList').appendChild(row);
}
$('btnAddRepo').onclick=()=>addRepoRow({});
$('btnSettings').onclick=async()=>{await loadCfg(); $('settingsView').style.display='block';};
$('btnCancelCfg').onclick=()=>$('settingsView').style.display='none';
$('btnSaveCfg').onclick=async()=>{
  const repos=[...document.querySelectorAll('.repo-row')].map(row=>{
    const p=row.querySelector('.rp').value.trim(); const e=row.querySelector('.re').value.trim();
    return p?{path:p, ...(e?{email:e}:{})}:null;
  }).filter(Boolean);
  const cur=await (await fetch('/api/config')).json();
  const body={...cur, name:$('fName').value.trim(), email:$('fEmail').value.trim(),
    note_dir:$('fNoteDir').value.trim(), repos};
  await fetch('/api/config',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  $('settingsView').style.display='none';
  appendLog('<span class="success">⚙ 설정 저장됨.</span>');
};
```

- [ ] **Step 6: 서버로 수동 확인**

```bash
cd /mnt/c/Users/cloocus/Documents/CommiTomato
python3 -c "from commitomato import server; s=server.make_server('127.0.0.1',8770,'config.json'); import threading; threading.Thread(target=s.serve_forever,daemon=True).start(); import urllib.request; print('index ok:', 'settingsView' in urllib.request.urlopen('http://127.0.0.1:8770/').read().decode()); s.shutdown()"
```
Expected: `index ok: True` (설정 뷰 포함 확인). 자동 서버 테스트도 여전히 통과:
`python3 -m unittest tests.test_server -v`

- [ ] **Step 7: 커밋**

```bash
git add -A && git commit -m "feat: GUI 목업 이식 + API 연동 + 설정 화면"
```

---

## Task 7: 폰트 로컬 번들

**Files:**
- Create: `ui/fonts/Pretendard-Regular.woff2`, `-Medium.woff2`, `-Bold.woff2`, `-ExtraBold.woff2`, `Galmuri11.woff2`

**Interfaces:** Task 6의 `@font-face src` 경로와 파일명이 일치해야 함.

- [ ] **Step 1: 폰트 5개 다운로드 (인터넷 필요, 최초 1회)**

```bash
cd /mnt/c/Users/cloocus/Documents/CommiTomato && mkdir -p ui/fonts && cd ui/fonts
B=https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.8/dist/web/static/woff2
curl -fsSL -o Pretendard-Regular.woff2   $B/Pretendard-Regular.woff2
curl -fsSL -o Pretendard-Medium.woff2    $B/Pretendard-Medium.woff2
curl -fsSL -o Pretendard-Bold.woff2      $B/Pretendard-Bold.woff2
curl -fsSL -o Pretendard-ExtraBold.woff2 $B/Pretendard-ExtraBold.woff2
curl -fsSL -o Galmuri11.woff2            https://cdn.jsdelivr.net/npm/galmuri/dist/Galmuri11.woff2
```

- [ ] **Step 2: 파일 확인**

```bash
ls -la ui/fonts/ && file ui/fonts/*.woff2
```
Expected: 5개 파일, 각 수백 KB~1MB, `Web Open Font Format`.

- [ ] **Step 3: 서버가 woff2를 200으로 서빙하는지 확인**

```bash
python3 -c "from commitomato import server; s=server.make_server('127.0.0.1',8775,'config.json'); import threading; threading.Thread(target=s.serve_forever,daemon=True).start(); import urllib.request; r=urllib.request.urlopen('http://127.0.0.1:8775/ui/fonts/Galmuri11.woff2'); print('woff2:', r.status, r.headers['Content-Type']); s.shutdown()"
```
Expected: `woff2: 200 font/woff2`.

- [ ] **Step 4: 커밋**

```bash
git add -A && git commit -m "assets: Pretendard 4굵기 + Galmuri11 로컬 번들"
```

---

## Task 8: 런처 스크립트 (bat / sh)

**Files:**
- Create: `CommiTomato.bat`, `commitomato.sh`

**Interfaces:** `commitomato.launcher:main` 호출.

- [ ] **Step 1: CommiTomato.bat**

```bat
@echo off
rem CommiTomato — 더블클릭 진입점. %~dp0 기준 self-locating.
cd /d "%~dp0"
where pythonw >nul 2>nul && (start "" pythonw -m commitomato.launcher) || (start "" python -m commitomato.launcher)
```

- [ ] **Step 2: commitomato.sh (Linux/Mac 네이티브)**

```bash
#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
python3 -m commitomato.launcher
```
```bash
chmod +x commitomato.sh
```

- [ ] **Step 3: 모듈 실행 경로 확인 (native로 헤드리스 기동 후 종료)**

```bash
cd /mnt/c/Users/cloocus/Documents/CommiTomato
python3 -c "from commitomato import launcher; print('port', launcher.find_free_port('127.0.0.1', launcher.PORTS))"
```
Expected: 포트 번호 출력(모듈 import·경로 정상).

- [ ] **Step 4: 커밋**

```bash
git add -A && git commit -m "feat: 런처 스크립트 bat/sh"
```

---

## Task 9: config.example.json + README

**Files:**
- Create: `config.example.json`, `README.md`

- [ ] **Step 1: config.example.json**

```json
{
  "name": "홍길동",
  "email": "me@example.com",
  "note_dir": "C:\\Users\\me\\Documents\\notes",
  "note_prefix": "근무일지",
  "runner": "auto",
  "repos": [
    { "path": "~/work/repo-a" },
    { "path": "~/work/shared-repo", "email": "me@example.com" }
  ]
}
```

- [ ] **Step 2: README.md 작성**

포함할 섹션 (빠른시작 복붙 블록 + "Claude 없이 직접 실행" 상세):
1. **CommiTomato란** — git 커밋 → 근무일지 자동 초안, 토마토 키캡 GUI.
2. **빠른 시작 (Windows+WSL)** — clone → `config.json` 만들기(예시 복사) → `CommiTomato.bat` 더블클릭.
3. **설정 필드 표** — name/email/note_dir/note_prefix/runner/repos (DESIGN.md §4와 동일).
4. **다른 OS** — Linux/Mac: `./commitomato.sh` (runner=native 자동).
5. **동작 원리** — 서버(Windows) + 엔진(WSL/native) 브리지, runner 표.
6. **트러블슈팅** — 포트 충돌/브라우저 안 열림/WSL 없음/폰트.

- [ ] **Step 3: 커밋**

```bash
git add -A && git commit -m "docs: config 예시 + README"
```

---

## Task 10: 볼트 마이그레이션 (기존 도구 → 샥)

**Files (볼트 repo, 별도):**
- Modify: `Obsidian Vault/근무일지 갱신.bat` (샥으로 교체)
- Delete: `.claude/scripts/worklog_gui.py`, `.claude/scripts/gen_worklog.py`, `.claude/scripts/worklog.local.txt`
- Modify: `Obsidian Vault/.gitignore` (worklog.local.txt 줄 제거)
- Modify: `Obsidian Vault/_명령어 사용법.md` (3번 항목 CommiTomato로 갱신)

- [ ] **Step 1: 안전 확인 — gen_worklog 자동 호출 hook 없나**

```bash
cd "/mnt/c/Users/cloocus/Documents/Obsidian Vault"
grep -rn "gen_worklog\|worklog_gui" .claude/ 2>/dev/null | grep -v "scripts/"
```
Expected: 결과 없음(스크립트 자기 자신 외 참조 없음). 있으면 그 hook부터 처리.

- [ ] **Step 2: 볼트 bat을 샥으로 교체**

`Obsidian Vault/근무일지 갱신.bat`:
```bat
@echo off
rem 실제 도구는 옆 폴더 CommiTomato 로 이동함. 이건 호출만.
call "%~dp0..\CommiTomato\CommiTomato.bat"
```

- [ ] **Step 3: 중복 도구 파일 삭제 + gitignore 정리**

```bash
cd "/mnt/c/Users/cloocus/Documents/Obsidian Vault"
git rm .claude/scripts/worklog_gui.py .claude/scripts/gen_worklog.py
rm -f .claude/scripts/worklog.local.txt
```
`.gitignore`에서 `.claude/scripts/worklog.local.txt` 줄 제거 (pycache 줄은 유지).

- [ ] **Step 4: `_명령어 사용법.md` 3번 항목 갱신**

기존 A(스킬)/B(직접실행)/C(GUI) 내용을 CommiTomato 기준으로 축약·갱신: 도구가 `..\CommiTomato`로 이동했고, 볼트에선 `근무일지 갱신.bat`(샥)만 남았음을 명시. 상세 사용법은 `CommiTomato/README.md`로 링크.

- [ ] **Step 5: 볼트 커밋**

```bash
git add -A && git commit -m "refactor: 근무일지 도구를 CommiTomato로 분리, 볼트엔 샥만"
```
> 주: 볼트는 평일 17:40 자동 백업이 있으니 수동 커밋은 선택. 자동 백업에 맡겨도 됨(git-backup 선호).

---

## Task 11: GitHub Private repo 게시

**Files:** 없음 (CommiTomato repo 전체 push)

- [ ] **Step 1: gh 인증 확인**

```bash
gh auth status
```
Expected: 로그인됨. 아니면 `gh auth login` 안내(사용자가 직접).

- [ ] **Step 2: DESIGN.md·PLAN.md 포함 커밋 확인 후 repo 생성 + push**

```bash
cd /mnt/c/Users/cloocus/Documents/CommiTomato
git add DESIGN.md PLAN.md && git commit -m "docs: 설계·구현계획 문서" || true
gh repo create daxjective/CommiTomato --private --source=. --push
```

- [ ] **Step 3: 확인**

```bash
gh repo view daxjective/CommiTomato --web
```
Expected: Private repo에 코드·문서 올라감.

---

## Self-Review 체크 결과

- **Spec 커버리지:** §2 아키텍처→T3~5, §3 컴포넌트→T1~5, §4 설정→T2/T6, §5 GUI→T6, §6 API→T3/T4, §7 runner→T2/T4, §8 repo구조→T1·T6·T7, §9 마이그레이션→T10, §10 배포→T11, §11 에러처리→T4(runner)·T5(포트)·T6(폰트폴백), 폰트번들→T7. 누락 없음.
- **Placeholder:** 모든 코드/테스트 실제 내용 포함. TBD 없음.
- **타입 일관성:** `build_engine_args`(4-튜플)·`run_engine`(dict `ok/log/note_path`)·`/api/config` 스키마가 T2→T4→T6에서 동일하게 사용됨.
- **잔여 리스크:** (해결) launcher 종료는 `thread.join()` + `/api/quit`의 `server.shutdown()`으로 처리 — 내부속성 의존 제거. CDN 폰트 미사용(로컬 번들)로 오프라인 안전. GUI(index.html)는 자동 단위테스트 어려워 T6 Step 6 수동 확인으로 대체.
