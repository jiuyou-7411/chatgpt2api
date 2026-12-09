; ChatGPT2API 安装包（Inno Setup 6）
; 目标：安装到用户目录，无需管理员权限；程序把 data/ 和 config.json 写在 exe 旁边，
; 所以不能装进 Program Files（普通用户无写权限）。

#ifndef AppVersion
  #define AppVersion "3.2.11"
#endif

#ifndef MySource
  #define MySource "..\dist\ChatGPT2API"
#endif

#ifndef MyOutput
  #define MyOutput "..\build\release"
#endif

#define AppName "ChatGPT2API"
#define AppPublisher "jiuyou-7411"
#define AppURL "https://github.com/jiuyou-7411/chatgpt2api"

[Setup]
AppId={{9C3F1B62-7A5E-4E0D-9B4A-2F6D8C1E5A73}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}/issues
AppUpdatesURL={#AppURL}/releases
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#MyOutput}
OutputBaseFilename=ChatGPT2API-{#AppVersion}-win-x64-setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\ChatGPT2API.exe
UninstallDisplayName={#AppName} {#AppVersion}
LicenseFile=..\LICENSE
CloseApplications=yes
RestartApplications=no
SetupLogging=yes
VersionInfoVersion=3.2.11.0
VersionInfoProductName={#AppName}
VersionInfoProductVersion={#AppVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription={#AppName} 安装程序

[Languages]
; 简体中文翻译取自 jrsoftware/issrc（tag is-6_7_3）的 Unofficial 目录。
Name: "chinesesimp"; MessagesFile: "Languages\ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加图标："; Flags: unchecked

[Files]
Source: "{#MySource}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\ChatGPT2API.exe"; WorkingDir: "{app}"
Name: "{group}\使用说明"; Filename: "{app}\使用说明.txt"
Name: "{group}\卸载 {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\ChatGPT2API.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\ChatGPT2API.exe"; Description: "立即启动 {#AppName}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; 卸载只清理程序文件，data/（数据库、日志）和 config.json 保留，避免误删用户数据。
Type: files; Name: "{app}\config.json"

