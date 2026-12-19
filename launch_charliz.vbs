Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
folder = "C:\Users\Admin\Desktop\my_ai_coder"
url = "http://127.0.0.1:5000"

' 127.0.0.1:5000 ажиллаж байгаа эсэхийг шалгах
Set http = CreateObject("MSXML2.XMLHTTP")
serverUp = False
On Error Resume Next
http.Open "GET", url & "/api/sessions", False
http.Send
If Err.Number = 0 And http.Status = 200 Then serverUp = True
On Error GoTo 0

' Унтаатай бол терминал цонхгүйгээр ард нь асааж, лог бичих
If Not serverUp Then
  WshShell.Run "cmd /c cd /d """ & folder & """ && set PYTHONWARNINGS=ignore && python server.py >> charliz_boot.log 2>&1", 0, False

  For i = 1 To 20
    WScript.Sleep 300
    Set checkHttp = CreateObject("MSXML2.XMLHTTP")
    On Error Resume Next
    checkHttp.Open "GET", url & "/api/sessions", False
    checkHttp.Send
    If Err.Number = 0 And checkHttp.Status = 200 Then
      serverUp = True
      On Error GoTo 0
      Exit For
    End If
    On Error GoTo 0
  Next
End If

' Google Chrome дээр нээх
chromePath1 = "C:\Program Files\Google\Chrome\Application\chrome.exe"
chromePath2 = "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
localAppData = WshShell.ExpandEnvironmentStrings("%LOCALAPPDATA%")
chromePath3 = localAppData & "\Google\Chrome\Application\chrome.exe"

If fso.FileExists(chromePath1) Then
  WshShell.Run """" & chromePath1 & """ " & url, 1, False
ElseIf fso.FileExists(chromePath2) Then
  WshShell.Run """" & chromePath2 & """ " & url, 1, False
ElseIf fso.FileExists(chromePath3) Then
  WshShell.Run """" & chromePath3 & """ " & url, 1, False
Else
  WshShell.Run url, 1, False
End If