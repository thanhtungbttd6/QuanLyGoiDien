; Tạo bộ cài gửi khách. Chạy qua dong-goi.bat, không cần mở file này bằng tay.
#ifndef PhienBan
  #define PhienBan "1.0.0"
#endif
#define Ten "Sổ gọi điện"
#define Ma "SoGoiDien"

[Setup]
AppId={{8C4E2B57-91D3-4F0A-A6B8-2E7D5C1F9A34}
AppName={#Ten}
AppVersion={#PhienBan}
DefaultDirName={autopf}\{#Ma}
DisableProgramGroupPage=yes
; Cài cho người dùng đang đăng nhập nên không cần quyền quản trị.
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\dong-goi
OutputBaseFilename=CaiDat-{#Ma}-{#PhienBan}
SetupIconFile=..\dong-goi\tam\bieu-tuong.ico
UninstallDisplayIcon={app}\{#Ma}.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "vi"; MessagesFile: "Vietnamese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; Bản mới thay hẳn bản cũ. Dữ liệu và license key nằm ở thư mục khác, không bị đụng tới.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dong-goi\tam\dist\{#Ma}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#Ten}"; Filename: "{app}\{#Ma}.exe"
Name: "{autodesktop}\{#Ten}"; Filename: "{app}\{#Ma}.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\{#Ma}.exe"; Description: "{cm:LaunchProgram,{#Ten}}"; Flags: nowait postinstall skipifsilent
