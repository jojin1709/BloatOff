; BloatOff — Inno Setup installer script
; Per-user install (no admin rights needed): the app keeps its database,
; backups and downloaded ADB under %LOCALAPPDATA%\BloatOff.

#define MyAppName "BloatOff"
#define MyAppVersion "1.2.3"
#define MyAppPublisher "JOJIN JOHN"
#define MyAppExeName "BloatOff.exe"

[Setup]
AppId={{8E4A2C10-B10F-4F2A-9C31-BLOAT0FF2024}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist-installer
OutputBaseFilename=BloatOff-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupIconFile=..\assets\bloat-off.ico
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
CloseApplications=force
RestartApplications=no
SetupLogging=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\BloatOff\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  AdbPath: String;
  ResultCode: Integer;
begin
  if CurUninstallStep = usUninstall then
  begin
    { BloatOff's bundled ADB server locks adb.exe — stop it first so
      uninstall can always delete every file cleanly. }
    AdbPath := ExpandConstant('{app}\platform-tools\adb.exe');
    if FileExists(AdbPath) then
      Exec(AdbPath, 'kill-server', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  end;
end;
