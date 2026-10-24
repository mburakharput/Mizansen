#ifndef AppVersion
#define AppVersion "2026.10.24.1"
#endif
[Setup]
AppId=Mizansen.Desktop
AppName=Mizansen
AppVersion={#AppVersion}
AppPublisher=mburakharput
DefaultDirName={autopf}\Mizansen
PrivilegesRequired=admin
UsePreviousAppDir=no
DisableDirPage=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
OutputDir=..\release
OutputBaseFilename=Mizansen-{#AppVersion}-Setup-x64
SetupIconFile=..\mizansen\assets\mizansen.ico
UninstallDisplayIcon={app}\Mizansen.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=no
RestartApplications=no
[Files]
Source: "..\dist\Mizansen\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{autoprograms}\Mizansen"; Filename: "{app}\Mizansen.exe"
[Run]
Filename: "{app}\Mizansen.exe"; Description: "{cm:LaunchProgram,Mizansen}"; Flags: nowait postinstall skipifsilent runasoriginaluser
