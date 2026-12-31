Option Explicit
' Launch pack4gemini.py without a console window (ASCII only, CRLF).
Dim fso, shell, baseDir, pyScript, batFile, cmd, rc
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

baseDir = fso.GetParentFolderName(WScript.ScriptFullName)
pyScript = fso.BuildPath(baseDir, "scripts\pack4gemini.py")
batFile = fso.BuildPath(baseDir, "pack4gemini.bat")

shell.CurrentDirectory = baseDir

On Error Resume Next
rc = shell.Run("cmd /c where pythonw >nul 2>&1", 0, True)
If Err.Number = 0 And rc = 0 Then
    cmd = "pythonw """ & pyScript & """"
    Err.Clear
    shell.Run cmd, 0, False
    If Err.Number = 0 Then
        WScript.Quit 0
    End If
End If

Err.Clear
rc = shell.Run("cmd /c where pyw >nul 2>&1", 0, True)
If Err.Number = 0 And rc = 0 Then
    cmd = "pyw -3.13 """ & pyScript & """"
    Err.Clear
    shell.Run cmd, 0, False
    If Err.Number = 0 Then
        WScript.Quit 0
    End If
End If
On Error GoTo 0

If fso.FileExists(batFile) Then
    shell.Run """" & batFile & """", 1, False
End If
