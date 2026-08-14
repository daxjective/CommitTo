# -*- coding: utf-8 -*-
import json, os, posixpath, shutil, subprocess

PKG_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG_PATH = os.path.join(PKG_DIR, "..", "config.json")

# Windows에서 wsl.exe/git 등 콘솔 프로그램을 띄울 때 뜨는 검은 콘솔 창을 숨긴다.
# CREATE_NO_WINDOW 만으로는 wsl.exe 콘솔이 안 숨는 빌드가 있어 STARTUPINFO(SW_HIDE)도 함께 준다.
# 다른 OS(비-nt)에서는 빈 dict 라 아무 영향 없음.
def _no_window():
    if os.name != "nt":
        return {}
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE
    return {"creationflags": subprocess.CREATE_NO_WINDOW, "startupinfo": si}

NO_WINDOW = _no_window()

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
    joiner = os.path.join if looks_windows(note_dir) else posixpath.join
    note_path = joiner(note_dir, f"{prefix}_{ym}.md")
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
    # 백슬래시를 슬래시로 바꿔서 넘긴다: wsl.exe 로 백슬래시 Windows 경로를 전달하면
    # 이스케이프로 먹혀 구분자가 통째로 사라진다("C:\a\b" → "C:ab" → wslpath 실패).
    # 슬래시 경로는 정상 변환된다. 한글 경로 대비로 UTF-8 강제.
    r = subprocess.run(["wsl", "wslpath", "-a", path.replace("\\", "/")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       **NO_WINDOW)
    return r.stdout.strip()

def to_win(path):
    r = subprocess.run(["wsl", "wslpath", "-w", path],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       **NO_WINDOW)
    return r.stdout.strip()
