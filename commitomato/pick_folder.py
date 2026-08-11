# -*- coding: utf-8 -*-
"""네이티브 폴더 선택 다이얼로그를 띄우고 고른 경로를 stdout 에 출력한다.

서버 요청 스레드에서 tkinter 를 직접 돌리면 불안정하므로, 서버가 이 모듈을
별도 프로세스로 실행한다(`python -m commitomato.pick_folder [초기경로]`).
tkinter 가 없거나 취소하면 아무것도 출력하지 않는다(서버가 그대로 폴백).
askdirectory 는 Windows 에서도 슬래시 경로를 돌려준다.
"""
import sys


def main():
    initial = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        import tkinter
        from tkinter import filedialog
    except Exception:
        return
    root = tkinter.Tk()
    root.withdraw()
    root.attributes("-topmost", True)  # 브라우저 뒤로 숨지 않도록 앞으로
    path = filedialog.askdirectory(initialdir=initial or None,
                                   title="폴더 선택 — CommiTomato")
    root.destroy()
    if path:
        sys.stdout.write(path)


if __name__ == "__main__":
    main()
