[Setup]
AppName=ZikrClick
AppVersion=1.0
DefaultDirName={autopf}\ZikrClick
DefaultGroupName=ZikrClick
PrivilegesRequired=lowest
OutputBaseFilename=ZikrClick_Setup
Compression=lzma
SolidCompression=yes
UninstallDisplayIcon={app}\ZikrClick.exe
DisableProgramGroupPage=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
Name: "startup"; Description: "Start ZikrClick with Windows"

[Files]
Source: "ZikrClick.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\ZikrClick"; Filename: "{app}\ZikrClick.exe"
Name: "{autodesktop}\ZikrClick"; Filename: "{app}\ZikrClick.exe"; Tasks: desktopicon
Name: "{userstartup}\ZikrClick"; Filename: "{app}\ZikrClick.exe"; Tasks: startup

[Run]
Filename: "{app}\ZikrClick.exe"; Description: "Launch ZikrClick"; Flags: nowait postinstall skipifsilent
