[Setup]
AppId=CIO-FUSION-YAMOUSSOUKRO
AppName=CIO FUSION – YAMOUSSOUKRO
AppVersion=1.0.0
DefaultDirName={localappdata}\Programs\CIO Fusion
DefaultGroupName=CIO Fusion
PrivilegesRequired=lowest
OutputDir=.
OutputBaseFilename=CIO-FUSION-Setup-Windows
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
Compression=lzma
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=CIO FUSION – YAMOUSSOUKRO

[Files]
Source: "runtime\*"; DestDir: "{app}\runtime"; Flags: recursesubdirs ignoreversion
Source: "start-cio-fusion.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "README-WINDOWS.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: ".env.example"; DestDir: "{app}"; Flags: ignoreversion

[Tasks]
Name: "desktopicon"; Description: "Créer une icône sur le bureau"; GroupDescription: "Options supplémentaires :"; Flags: unchecked

[Icons]
Name: "{userstartmenu}\CIO Fusion"; Filename: "{app}\start-cio-fusion.bat"
Name: "{userdesktop}\CIO Fusion"; Filename: "{app}\start-cio-fusion.bat"; Tasks: desktopicon

[Run]
Filename: "{app}\start-cio-fusion.bat"; Description: "Lancer CIO Fusion"; Flags: nowait postinstall skipifsilent
