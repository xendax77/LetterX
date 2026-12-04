; Optional Windows installer, compile with Inno Setup 6 after tools/build.py.
#define MyAppVersion "0.2.0"
[Setup]
AppId={{E1F7DCEB-A2CB-48AB-A6B6-2FCB397A30C7}
AppName=LetterX
AppVersion={#MyAppVersion}
DefaultDirName={localappdata}\Programs\LetterX
DefaultGroupName=LetterX
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=LetterX-Setup
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\LetterX.exe

[Files]
Source: "..\dist\LetterX\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\LetterX"; Filename: "{app}\LetterX.exe"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "LetterX"; Flags: uninsdeletevalue
