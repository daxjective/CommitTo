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
    print(f"CommiTomato → {url}", flush=True)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    time.sleep(0.3)
    cmd = browser_command(url)
    if cmd:
        try:
            subprocess.Popen(cmd, **config.NO_WINDOW)
        except Exception:
            webbrowser.open(url)              # 앱모드 실행 실패 시 폴백
    else:
        webbrowser.open(url)                 # 기본 브라우저 탭 폴백
    try:
        t.join()                             # /api/quit 가 srv.shutdown() 호출 시 종료
    except KeyboardInterrupt:
        srv.shutdown()

if __name__ == "__main__":
    main()
