# -*- coding: utf-8 -*-
import json, os, posixpath, shutil, subprocess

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
    return subprocess.run(["wsl", "wslpath", "-a", path],
                          capture_output=True, text=True).stdout.strip()

def to_win(path):
    return subprocess.run(["wsl", "wslpath", "-w", path],
                          capture_output=True, text=True).stdout.strip()
