' CommiTomato — 콘솔 창 없이 숨겨서 실행하는 진입점.
' 바탕화면 바로가기가 이 파일을 가리킵니다(.bat 은 cmd 창이 잠깐 떠서 대신 사용).
' WScript.Shell.Run 의 windowStyle=0 이 콘솔을 숨기므로 python 이어도 창이 안 뜹니다.
Dim sh, fso
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
sh.CurrentDirectory = fso.GetParentFolderName(WScript.ScriptFullName)   ' 이 스크립트 폴더 = repo 루트
On Error Resume Next
sh.Run "pythonw -m commitomato.launcher", 0, False                      ' 우선 pythonw(창 없음)
If Err.Number <> 0 Then                                                 ' 없으면 python 을 숨김으로
  Err.Clear
  sh.Run "python -m commitomato.launcher", 0, False
End If
