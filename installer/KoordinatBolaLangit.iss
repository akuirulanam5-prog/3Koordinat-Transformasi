; ============================================================================
; Inno Setup 6 Script — Koordinat Bola Langit v1.0.0
; Desktop Scientific Astronomy Software | 3D Coordinate Transformation Lab
; ============================================================================

#define MyAppName "Koordinat Bola Langit"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Tim Pengembang Koordinat Bola Langit"
#define MyAppExeName "KoordinatBolaLangit.exe"

[Setup]
AppId={{8F4C7B2A-4D1E-4A93-9B2E-5E12C8A7F401}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=output
OutputBaseFilename=KoordinatBolaLangit-Setup-{#MyAppVersion}
SetupIconFile=..\src-tauri\icons\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Buat shortcut di Desktop (Create a desktop shortcut)"; GroupDescription: "Shortcut Tambahan:"

[Files]
; Native Windows desktop launcher (.exe) with embedded icon & offline server
Source: "stage\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
; Complete offline production frontend bundle (Three.js, KaTeX, Fonts, Astronomy Engine)
Source: "stage\app\*"; DestDir: "{app}\app"; Flags: ignoreversion recursesubdirs createallsubdirs
; Documentation
Source: "..\docs\user-manual\USER_MANUAL.md"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}\docs"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"
Name: "{group}\Manual Pengguna"; Filename: "{app}\docs\USER_MANUAL.md"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Jalankan {#MyAppName} sekarang"; Flags: nowait postinstall skipifsilent
