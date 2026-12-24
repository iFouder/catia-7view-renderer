#define MyAppVersion "1.0.0"
#define MyAppName "CATIA 7-View Renderer"
#define MyAppExeName "Catia7Views.exe"

[Setup]
AppId={{8F5A1D2E-6C4B-4A7E-9C2A-3B1D7E6F4A10}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=iFouder / WorkBuddy
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputDir=..\Output
OutputBaseFilename=Catia7Views-Setup-{#MyAppVersion}-win64
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile=app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\Catia7Views\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "..\dist\Catia7ViewsCLI.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "app.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Command Line"; Filename: "{app}\Catia7ViewsCLI.exe"; Parameters: "--help"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
