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
