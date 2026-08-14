@echo off
rem CommiTomato 바탕화면 바로가기(🍅 아이콘) 만들기 — 한 번만 실행하면 됩니다.
rem %~dp0 = 이 스크립트가 있는 폴더. 어디에 clone했든 자기 위치 기준으로 만듭니다.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\CommiTomato.lnk'); $s.TargetPath='%~dp0CommiTomato.vbs'; $s.WorkingDirectory='%~dp0'; $s.IconLocation='%~dp0assets\tomato.ico'; $s.Description='CommiTomato - 커밋으로 쓰는 근무일지'; $s.Save()"
echo.
echo 바탕화면에 CommiTomato 바로가기(🍅)를 만들었습니다. 이제 그 아이콘을 더블클릭하세요.
echo (기존 바로가기가 있으면 이 창을 한 번 더 실행해 .vbs 방식으로 갱신하세요 — 검은 창이 사라집니다.)
pause
