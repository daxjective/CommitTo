# -*- coding: utf-8 -*-
import functools, json, os, shutil, subprocess, sys, platform
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from commitomato import config

ROOT = os.path.dirname(config.PKG_DIR)          # repo 루트
UI_DIR = os.path.join(ROOT, "ui")
ENGINE = os.path.join(config.PKG_DIR, "engine.py")

@functools.lru_cache(maxsize=1)
def _wsl_home():
    r = subprocess.run(["wsl", "bash", "-lc", 'printf %s "$HOME"'],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       **config.NO_WINDOW)
    return (r.stdout or "").strip()

def _expand_home(path, runner):
    if not path or not path.startswith("~"):
        return path
    if runner == "wsl":
        home = _wsl_home()
        return home + path[1:] if home else path
    return os.path.expanduser(path)

def _expand_repo_arg(ra, runner):
    # ra is "path" or "path:author@email"
    if ":" in ra:
        head, tail = ra.rsplit(":", 1)
        if "@" in tail:
            return f"{_expand_home(head, runner)}:{tail}"
    return _expand_home(ra, runner)

def _target_date(month):
    """'YYYY-MM' → 그 달 1일. 없거나 형식이 틀리면 이번 달 1일."""
    if month:
        try:
            dt = datetime.strptime(month.strip(), "%Y-%m")
            return date(dt.year, dt.month, 1)
        except (ValueError, AttributeError):
            pass
    return date.today().replace(day=1)

def run_engine(cfg, month=None):
    runner = config.resolve_runner(cfg)
    target = _target_date(month)
    note, scan, repo_args, title = config.build_engine_args(cfg, target)
    month_str = target.strftime("%Y-%m")
    scan = _expand_home(scan, runner)
    repo_args = [_expand_repo_arg(ra, runner) for ra in repo_args]
    note = _expand_home(note, runner)
    if runner == "wsl":
        engine = config.to_wsl(ENGINE)
        note_arg = config.to_wsl(note) if config.looks_windows(note) else note
        cmd = ["wsl", "python3", engine, "--note", note_arg,
               "--scan-repo", scan, "--title", title, "--month", month_str]
    else:
        cmd = [sys.executable, ENGINE, "--note", note,
               "--scan-repo", scan, "--title", title, "--month", month_str]
    for ra in repo_args:
        cmd += ["--repo", ra]
    p = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", **config.NO_WINDOW)
    out = (p.stdout or "") + (p.stderr or "")
    note_path = None
    for line in out.splitlines():
        if line.startswith("갱신 완료:"):
            note_path = line.split(":", 1)[1].strip()
    return {"ok": p.returncode == 0, "log": out.strip(), "note_path": note_path}

def _open_path(target):
    """탐색기/파인더로 파일이나 폴더를 연다."""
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

def _cmd_ok(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10,
                              **config.NO_WINDOW).returncode == 0
    except Exception:
        return False

def doctor(cfg):
    """첫 실행/문제 진단: 사전요건(git·wsl)과 설정(노트폴더·저장소) 점검."""
    runner = config.resolve_runner(cfg)
    checks = []
    if runner == "wsl":
        checks.append({"name": "WSL", "ok": bool(shutil.which("wsl")),
                       "hint": "WSL 미설치 — ⚙ 설정에서 runner를 native로 바꾸세요"})
        checks.append({"name": "git (WSL)", "ok": _cmd_ok(["wsl", "bash", "-lc", "command -v git"]),
                       "hint": "WSL 안에 git 설치 필요 (sudo apt install git)"})
    else:
        checks.append({"name": "git", "ok": bool(shutil.which("git")),
                       "hint": "git 설치 필요"})
    nd = (cfg.get("note_dir") or "").strip()
    checks.append({"name": "노트 폴더", "ok": bool(nd), "hint": "⚙ 설정에서 노트 폴더를 지정하세요"})
    checks.append({"name": "저장소", "ok": bool(cfg.get("repos")), "hint": "⚙ 설정에서 저장소를 1개 이상 추가하세요"})
    return {"checks": checks, "first_run": not (nd and cfg.get("repos"))}

def target_note(cfg, month=None):
    """선택한 월(기본: 이번 달)로 갱신하면 써질 노트 파일 경로(표시용)."""
    note, _, _, _ = config.build_engine_args(cfg, _target_date(month))
    note = _expand_home(note, config.resolve_runner(cfg))
    return {"path": note, "name": os.path.basename(note)}

def read_note(cfg, month=None):
    """선택한 월의 노트 파일 내용을 읽어 인앱 미리보기에 넘긴다."""
    note, _, _, _ = config.build_engine_args(cfg, _target_date(month))
    note = _expand_home(note, config.resolve_runner(cfg))
    read_path = note
    # Windows 파이썬(프로덕션)에서 posix 경로(/mnt/c.., /home/..)는 못 읽으니 Windows 경로로 변환
    if os.name == "nt" and read_path.startswith("/"):
        read_path = config.to_win(read_path)
    name = os.path.basename(note)
    try:
        with open(read_path, encoding="utf-8") as f:
            return {"ok": True, "name": name, "text": f.read()}
    except FileNotFoundError:
        return {"ok": False, "name": name, "text": ""}
    except Exception as e:
        return {"ok": False, "name": name, "text": "", "error": str(e)}

def open_note(cfg, note_path):
    if not note_path:
        return False
    runner = config.resolve_runner(cfg)
    target = note_path
    if runner == "wsl" and note_path.startswith("/"):
        target = config.to_win(note_path)
    return _open_path(target)

def open_target(cfg, month=None):
    """선택한 월의 노트 '파일'을 외부 앱으로 연다(미리보기와 별개, 세션 상태와 무관)."""
    note, _, _, _ = config.build_engine_args(cfg, _target_date(month))
    note = _expand_home(note, config.resolve_runner(cfg))
    path = note
    if os.name == "nt" and path.startswith("/"):
        path = config.to_win(path)                 # Windows에서 posix 경로 → Windows 경로
    name = os.path.basename(note)
    if not os.path.isfile(path):
        return {"ok": False, "reason": "missing", "name": name}
    return {"ok": _open_path(path), "name": name}

def open_folder(cfg, path):
    """설정에 적힌 폴더(노트폴더/저장소)를 탐색기로 열어 존재를 눈으로 확인하게."""
    if not path:
        return False
    runner = config.resolve_runner(cfg)
    target = _expand_home(path, runner)                # ~ 확장
    if os.name == "nt" and target.startswith("/"):
        target = config.to_win(target)                 # posix/wsl → Windows 경로
    return _open_path(target)

# wsl.exe interop 에서 `find | while read` 가 빈 값을 읽는 quirk 가 있어 sed 로 변환한다.
# 숨김폴더(.config/.claude/.nvm 등) 밑의 플러그인·의존성 저장소는 grep 으로 제외.
SCAN_SCRIPT = (
    "find \"$HOME\" -maxdepth 6 -type d -name .git -not -path '*/node_modules/*' 2>/dev/null "
    "| sed 's,/\\.git$,,' "
    "| grep -v '/\\.' "
    "| sed \"s,^$HOME,~,\""
)

def scan_repos(cfg):
    """홈 아래에서 git 저장소(.git)를 찾아 ~ 상대경로 목록으로. (WSL 폴더 헤매기 대체)"""
    runner = config.resolve_runner(cfg)
    base = ["wsl", "bash", "-lc", SCAN_SCRIPT] if runner == "wsl" else ["bash", "-lc", SCAN_SCRIPT]
    try:
        r = subprocess.run(base, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=25, **config.NO_WINDOW)
    except Exception:
        return []
    seen, out = set(), []
    for line in (r.stdout or "").splitlines():
        p = line.strip()
        if p and p not in seen:
            seen.add(p)
            out.append(p)
    return sorted(out)

def pick_folder(initial):
    """네이티브 폴더 선택 다이얼로그(별도 프로세스)를 띄우고 고른 경로를 돌려준다."""
    init = initial or ""
    if os.name == "nt" and init.startswith("/"):
        init = config.to_win(init)                     # 다이얼로그 시작폴더는 Windows 경로
    try:
        r = subprocess.run([sys.executable, "-m", "commitomato.pick_folder", init],
                           capture_output=True, text=True,
                           encoding="utf-8", errors="replace", cwd=ROOT, **config.NO_WINDOW)
    except Exception:
        return ""
    picked = (r.stdout or "").strip()
    # WSL 폴더(\\wsl.localhost\..)를 골랐으면 posix 경로로 되돌려 저장소 경로로 쓰기 좋게
    if picked and os.name == "nt" and picked.replace("/", "\\").lower().startswith("\\\\wsl"):
        picked = config.to_wsl(picked)
    return picked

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
        parsed = urlparse(self.path)
        if parsed.path == "/api/config":
            return self._send(200, json.dumps(
                config.load_config(self.config_path), ensure_ascii=False))
        if parsed.path == "/api/target":
            month = (parse_qs(parsed.query).get("month") or [None])[0]
            return self._send(200, json.dumps(
                target_note(config.load_config(self.config_path), month), ensure_ascii=False))
        if parsed.path == "/api/doctor":
            return self._send(200, json.dumps(
                doctor(config.load_config(self.config_path)), ensure_ascii=False))
        if parsed.path == "/api/note-content":
            month = (parse_qs(parsed.query).get("month") or [None])[0]
            return self._send(200, json.dumps(
                read_note(config.load_config(self.config_path), month), ensure_ascii=False))
        return self._serve_static(self.path)

    def do_POST(self):
        if self.path == "/api/config":
            cfg = self._json_body()
            config.save_config(cfg, self.config_path)
            return self._send(200, json.dumps({"ok": True}))
        if self.path == "/api/update":
            cfg = config.load_config(self.config_path)
            month = self._json_body().get("month")
            return self._send(200, json.dumps(run_engine(cfg, month), ensure_ascii=False))
        if self.path == "/api/open":
            cfg = config.load_config(self.config_path)
            body = self._json_body()
            if body.get("note_path"):              # 하위호환: 경로를 직접 준 경우
                return self._send(200, json.dumps({"ok": open_note(cfg, body["note_path"])}))
            return self._send(200, json.dumps(
                open_target(cfg, body.get("month")), ensure_ascii=False))
        if self.path == "/api/open-folder":
            cfg = config.load_config(self.config_path)
            ok = open_folder(cfg, self._json_body().get("path"))
            return self._send(200, json.dumps({"ok": ok}))
        if self.path == "/api/pick-folder":
            picked = pick_folder(self._json_body().get("initial", ""))
            return self._send(200, json.dumps({"ok": bool(picked), "path": picked}))
        if self.path == "/api/scan-repos":
            cfg = config.load_config(self.config_path)
            return self._send(200, json.dumps({"ok": True, "repos": scan_repos(cfg)},
                                              ensure_ascii=False))
        if self.path == "/api/quit":
            self._send(200, json.dumps({"ok": True}))
            import threading
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        return self._send(404, json.dumps({"ok": False, "error": "unknown route"}))

def make_server(host, port, config_path):
    handler = type("BoundHandler", (Handler,), {"config_path": config_path})
    return ThreadingHTTPServer((host, port), handler)
