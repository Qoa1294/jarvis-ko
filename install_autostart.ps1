# 자비스를 윈도우 시작프로그램에 등록하고 지금 바로 (숨긴 채) 실행한다.
# 실행: powershell -ExecutionPolicy Bypass -File install_autostart.ps1
# 해제: powershell -ExecutionPolicy Bypass -File install_autostart.ps1 -Remove
param([switch]$Remove)

$here = $PSScriptRoot
$link = Join-Path ([Environment]::GetFolderPath("Startup")) "Jarvis.lnk"

if ($Remove) {
    Remove-Item $link -ErrorAction SilentlyContinue
    Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
        Where-Object { $_.CommandLine -like "*jarvis.app*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
    Write-Host "자동 실행을 해제하고 자비스를 껐습니다."
    exit
}

$pythonw = Join-Path $here ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $pythonw)) {
    Write-Host "가상환경이 없습니다: $pythonw" -ForegroundColor Red
    exit 1
}

$shell = New-Object -ComObject WScript.Shell
$s = $shell.CreateShortcut($link)
$s.TargetPath = $pythonw
$s.Arguments = "-m jarvis.app --hidden"
$s.WorkingDirectory = $here
$s.Save()

Start-Process -FilePath $pythonw -ArgumentList "-m", "jarvis.app", "--hidden" -WorkingDirectory $here
Write-Host "등록 완료. 이제 컴퓨터를 켜면 자비스가 숨은 채로 켜집니다. Ctrl+Alt로 꺼내세요."
