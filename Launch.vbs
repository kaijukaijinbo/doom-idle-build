' Launch.vbs -- DOOM IDLE launcher.
' Double-click to run. Writes every step to .log\launcher.log before
' showing any message box, so the log has it even if a dialog is closed
' without being read. Optional first argument "temp" passes --art=temp
' to the exe; no argument passes nothing (final mode).

Option Explicit

Dim fso, sh, scriptDir, logDir, logFile, exePath, args

Set fso = CreateObject("Scripting.FileSystemObject")
Set sh  = CreateObject("WScript.Shell")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
logDir    = fso.BuildPath(scriptDir, ".log")
logFile   = fso.BuildPath(logDir, "launcher.log")
exePath   = fso.BuildPath(scriptDir, "bin\DOOM_IDLE.exe")

If Not fso.FolderExists(logDir) Then fso.CreateFolder(logDir)

Sub LogLine(level, msg)
    Dim ts, f
    ts = Year(Now) & "-" & Right("0" & Month(Now), 2) & "-" & Right("0" & Day(Now), 2) _
       & "T" & Right("0" & Hour(Now), 2) & ":" & Right("0" & Minute(Now), 2) _
       & ":" & Right("0" & Second(Now), 2) & "Z"
    Set f = fso.OpenTextFile(logFile, 8, True)
    f.WriteLine "[" & ts & "] [" & level & "] [Launch.vbs] " & msg
    f.Close
End Sub

LogLine "INFO", "=== launch start ==="
LogLine "INFO", "scriptDir: " & scriptDir
LogLine "INFO", "exePath: " & exePath

If WScript.Arguments.Count > 0 Then
    If LCase(WScript.Arguments(0)) = "temp" Then
        args = "--art=temp"
    Else
        args = ""
    End If
Else
    args = ""
End If
LogLine "INFO", "args: " & args

If Not fso.FileExists(exePath) Then
    LogLine "FATAL", "exe not found at " & exePath
    MsgBox "DOOM_IDLE.exe not found at:" & vbCrLf & exePath & vbCrLf & _
           "See .log\launcher.log.", 16, "DOOM IDLE"
    WScript.Quit 1
End If
LogLine "INFO", "exe exists: Y"

On Error Resume Next
sh.CurrentDirectory = scriptDir
If Len(args) > 0 Then
    sh.Run """" & exePath & """ " & args, 0, False
Else
    sh.Run """" & exePath & """", 0, False
End If
If Err.Number <> 0 Then
    LogLine "FATAL", "Run failed: " & Err.Description
    MsgBox "Failed to launch DOOM IDLE. See .log\launcher.log.", 16, "DOOM IDLE"
    WScript.Quit 1
End If
On Error GoTo 0

LogLine "INFO", "launch result: command issued, window style hidden (0)"
LogLine "INFO", "=== launch end ==="
