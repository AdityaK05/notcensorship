; Windows installer for !Censorship; build.ps1 compiles it.
#ifndef AppVersion
  #error Run installer\build.ps1, which passes /DAppVersion
#endif

#define AppName "!Censorship"
#define AppExe "NotCensorship.exe"
#define AppUrl "https://github.com/AdityaK05/notcensorship"
#define WebView2Key "Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
#define OllamaUrl "https://ollama.com/download/OllamaSetup.exe"

[Setup]
; Never change AppId: upgrades and uninstall find the installed app by it.
AppId={{75B6B616-DAAE-444E-87B4-3EDE092FADD6}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=AdityaK05
AppPublisherURL={#AppUrl}
AppSupportURL={#AppUrl}/issues
DefaultDirName={autopf}\NotCensorship
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
AppMutex=NotCensorship.Desktop
LicenseFile=..\LICENSE
SetupIconFile=icon.ico
UninstallDisplayName={#AppName}
UninstallDisplayIcon={app}\{#AppExe}
OutputDir=..\dist
OutputBaseFilename=NotCensorship-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "ollama"; Description: "Download and install Ollama, which runs the models (about 2 GB)"; GroupDescription: "Ollama is not installed:"; Check: NeedsOllama

[InstallDelete]
; Libraries of an older version must not mix with the new ones.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\build\pyinstaller\NotCensorship\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[Code]
var
  DownloadPage: TDownloadWizardPage;

// A silent install never starts a large download on its own.
function NeedsOllama: Boolean;
begin
  Result := not WizardSilent and
    not FileExists(ExpandConstant('{localappdata}\Programs\Ollama\ollama.exe')) and
    (FileSearch('ollama.exe', GetEnv('PATH')) = '');
end;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage('Downloading Ollama', 'This can take a while.', nil);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID <> wpReady) or not WizardIsTaskSelected('ollama') then
    Exit;
  DownloadPage.Clear;
  DownloadPage.Add('{#OllamaUrl}', 'OllamaSetup.exe', '');
  DownloadPage.Show;
  try
    try
      DownloadPage.Download;
    except
      // !Censorship still installs; it shows where to get Ollama.
      Log(GetExceptionMessage);
      SuppressibleMsgBox('Ollama could not be downloaded. You can install it later from https://ollama.com/download.',
        mbInformation, MB_OK, IDOK);
    end;
  finally
    DownloadPage.Hide;
  end;
end;

// Run the download only if Windows confirms Ollama signed it.
function SignedByOllama(Path: String): Boolean;
var
  Code: Integer;
begin
  StringChangeEx(Path, '''', '''''', True);
  Result := Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    '-NoProfile -NonInteractive -Command "$s = Get-AuthenticodeSignature -LiteralPath ''' + Path + '''; ' +
    'if ($s.Status -eq ''Valid'' -and $s.SignerCertificate.Subject -match ''O=Ollama Inc\.'') { exit 0 }; exit 1"',
    '', SW_HIDE, ewWaitUntilTerminated, Code) and (Code = 0);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Setup: String;
  Code: Integer;
begin
  Setup := ExpandConstant('{tmp}\OllamaSetup.exe');
  if (CurStep <> ssPostInstall) or not FileExists(Setup) then
    Exit;
  if not SignedByOllama(Setup) then
    SuppressibleMsgBox('The downloaded Ollama installer is not signed by Ollama, so it was not run. ' +
      'Install Ollama from https://ollama.com/download.', mbError, MB_OK, IDOK)
  else if not ExecAsOriginalUser(Setup, '', '', SW_SHOWNORMAL, ewWaitUntilTerminated, Code) then
    Log('Ollama setup did not start: ' + SysErrorMessage(Code));
end;

function HasVersion(Root: Integer; Key: String): Boolean;
var
  Version: String;
begin
  Result := RegQueryStringValue(Root, Key, 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0');
end;

function HasWebView2: Boolean;
begin
  Result := HasVersion(HKLM32, 'SOFTWARE\{#WebView2Key}') or HasVersion(HKCU, 'Software\{#WebView2Key}');
end;

// Windows 11 and most Windows 10 already have WebView2; otherwise run Microsoft's bootstrapper.
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Result := '';
  if HasWebView2 then
    Exit;
  try
    DownloadTemporaryFile('https://go.microsoft.com/fwlink/p/?LinkId=2124703', 'MicrosoftEdgeWebview2Setup.exe', '', nil);
    Exec(ExpandConstant('{tmp}\MicrosoftEdgeWebview2Setup.exe'), '/silent /install', '', SW_HIDE, ewWaitUntilTerminated, Code);
  except
    Log(GetExceptionMessage);
  end;
  if not HasWebView2 then
    Result := 'The Microsoft Edge WebView2 Runtime could not be installed. Check your internet connection, ' +
      'or install it from https://developer.microsoft.com/microsoft-edge/webview2 and run this setup again.';
end;

// Silent uninstalls keep the data; otherwise the user decides.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and DirExists(ExpandConstant('{localappdata}\NotCensorship')) then
    if SuppressibleMsgBox('Also delete your saved chat, settings and logs? Models in Ollama are not affected.',
      mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
      DelTree(ExpandConstant('{localappdata}\NotCensorship'), True, True, True);
end;
