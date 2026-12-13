; Inno Setup 6 Script — QELHORA v2.3.0 (Native Windows Desktop + In-App Self-Update)
; Preserves AppId from Koordinat Bola Langit v2.x so existing users upgrade smoothly without duplicate installs.

#define MyAppName "QELHORA"
#define MyAppVersion "2.4.1"
#define MyAppPublisher "QELHORA Astronomy Project"
#define MyAppURL "https://github.com/akuirulanam5-prog/3Koordinat-Transformasi"
#define MyAppExeName "QELHORA.exe"

[Setup]
AppId={{8E9B2F4A-7C1D-4B5E-9A3F-2026KBS20001}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\QELHORA
DefaultGroupName={#MyAppName}
UsePreviousAppDir=yes
UsePreviousGroup=yes
CloseApplications=yes
RestartApplications=no
AllowNoIcons=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\..\release
OutputBaseFilename=QELHORA-Setup-{#MyAppVersion}
SetupIconFile=..\..\python_app\assets\icons\qelhora_icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; Clean up legacy executable & broken shortcuts when upgrading from Koordinat Bola Langit v2.0/v2.1
Type: files; Name: "{app}\KoordinatBolaLangit.exe"
Type: files; Name: "{autodesktop}\Koordinat Bola Langit.lnk"
Type: filesandordirs; Name: "{autoprograms}\Koordinat Bola Langit"

[Files]
Source: "..\..\python_app\dist\QELHORA\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\docs\*.md"; DestDir: "{app}\docs"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
