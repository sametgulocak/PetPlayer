[Setup]
AppId={{7C1E5B2A-94D3-4F6B-A0C8-3E2D9B51F7A4}
AppName=PetPlayer
AppVersion=1.0
DefaultDirName={autopf}\PetPlayer
DefaultGroupName=PetPlayer
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=kurulum
OutputBaseFilename=PetPlayer-Setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\PetPlayer.exe
Compression=lzma2
SolidCompression=yes
ChangesAssociations=yes

[Languages]
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"

[Files]
Source: "dist\PetPlayer\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\PetPlayer"; Filename: "{app}\PetPlayer.exe"; AppUserModelID: "videoplayer.app"
Name: "{autodesktop}\PetPlayer"; Filename: "{app}\PetPlayer.exe"; Tasks: desktopicon; AppUserModelID: "videoplayer.app"

[Registry]
; "Birlikte ac" listesine ekler, mevcut varsayilan oynaticiyi degistirmez
Root: HKA; Subkey: "Software\Classes\PetPlayer.Video"; ValueType: string; ValueData: "Video"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\PetPlayer.Video\DefaultIcon"; ValueType: string; ValueData: "{app}\PetPlayer.exe,0"
Root: HKA; Subkey: "Software\Classes\PetPlayer.Video\shell\open\command"; ValueType: string; ValueData: """{app}\PetPlayer.exe"" ""%1"""
Root: HKA; Subkey: "Software\Classes\.mp4\OpenWithProgids"; ValueType: string; ValueName: "PetPlayer.Video"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.mkv\OpenWithProgids"; ValueType: string; ValueName: "PetPlayer.Video"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.avi\OpenWithProgids"; ValueType: string; ValueName: "PetPlayer.Video"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.mov\OpenWithProgids"; ValueType: string; ValueName: "PetPlayer.Video"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.webm\OpenWithProgids"; ValueType: string; ValueName: "PetPlayer.Video"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.flv\OpenWithProgids"; ValueType: string; ValueName: "PetPlayer.Video"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.wmv\OpenWithProgids"; ValueType: string; ValueName: "PetPlayer.Video"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.ts\OpenWithProgids"; ValueType: string; ValueName: "PetPlayer.Video"; ValueData: ""; Flags: uninsdeletevalue

[Run]
Filename: "{app}\PetPlayer.exe"; Description: "{cm:LaunchProgram,PetPlayer}"; Flags: nowait postinstall skipifsilent
