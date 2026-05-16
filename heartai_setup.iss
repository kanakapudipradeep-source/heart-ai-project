; ============================================================
; heartai_setup.iss — Inno Setup Installer Script
; PostgreSQL/Supabase version
; ============================================================

#define AppName      "HeartAI"
#define AppVersion   "1.0.0"
#define AppPublisher "HeartAI Medical Systems"
#define AppExeName   "HeartAI.exe"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=no
OutputDir=Output
OutputBaseFilename=HeartAI_Setup
SetupIconFile=dist\heartai.ico
Compression=lzma2/ultra64
SolidCompression=yes
PrivilegesRequired=admin
MinVersion=10.0
WizardStyle=modern
UninstallDisplayIcon={app}\{#AppExeName}
UninstallDisplayName={#AppName} {#AppVersion}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; Flags: unchecked

[Files]
; Main executable
Source: "dist\{#AppExeName}";        DestDir: "{app}"; Flags: ignoreversion

; ML models
Source: "dist\heart_model.pkl";      DestDir: "{app}"; Flags: ignoreversion
Source: "dist\scaler.pkl";           DestDir: "{app}"; Flags: ignoreversion
Source: "dist\heartai.ico";          DestDir: "{app}"; Flags: ignoreversion

; ECG model (optional)
Source: "dist\resnet_ecg_model.pth"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist

; .env file — contains Supabase connection string
; IMPORTANT: Edit this file with your real password before building
Source: ".env";                      DestDir: "{app}"; Flags: ignoreversion

; WebView2 bootstrapper (optional — download separately)
Source: "MicrosoftEdgeWebview2Setup.exe"; DestDir: "{tmp}"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
Name: "{group}\{#AppName}";           Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\heartai.ico"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}";     Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\heartai.ico"; Tasks: desktopicon

[Run]
; Install WebView2 if bundled
Filename: "{tmp}\MicrosoftEdgeWebview2Setup.exe"; Parameters: "/silent /install"; StatusMsg: "Installing Microsoft Edge WebView2..."; Flags: skipifdoesntexist waituntilterminated

; Launch after install
Filename: "{app}\{#AppExeName}"; Description: "Launch {#AppName} now"; Flags: nowait postinstall skipifsilent

[Code]
function IsWebView2Installed(): Boolean;
var Version: String;
begin
  Result := RegQueryStringValue(
    HKLM,
    'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}',
    'pv', Version
  ) and (Version <> '') and (Version <> '0.0.0.0');
end;

procedure InitializeWizard();
begin
  if not IsWebView2Installed() then
    MsgBox(
      'Microsoft Edge WebView2 is required to run HeartAI.' + #13#10 +
      'It will be installed automatically, or download from:' + #13#10 +
      'https://go.microsoft.com/fwlink/p/?LinkId=2124703',
      mbInformation, MB_OK
    );
end;
