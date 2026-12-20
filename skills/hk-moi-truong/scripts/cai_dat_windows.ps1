# cai_dat_windows.ps1 - Cài những gì còn thiếu cho bộ skill hậu kỳ video trên Windows 10/11.
# Cài: ffmpeg (bản full của gyan.dev qua winget), Python 3.12, numpy. Tuỳ chọn: faster-whisper, opencv, psd-tools.
# Script HỎI trước mỗi lần cài; không tự chấp nhận điều khoản của winget (winget sẽ hỏi bạn).
# Chạy trong PowerShell của BẠN (không chạy ẩn):
#   powershell -ExecutionPolicy Bypass -File .\cai_dat_windows.ps1            # kiểm tra + hỏi cài
#   powershell -ExecutionPolicy Bypass -File .\cai_dat_windows.ps1 -ChiKiemTra
#   powershell -ExecutionPolicy Bypass -File .\cai_dat_windows.ps1 -TuyChon  # hỏi cả gói tuỳ chọn
param([switch]$ChiKiemTra, [switch]$TuyChon)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

function Co($ten) { return [bool](Get-Command $ten -ErrorAction SilentlyContinue) }
function Hoi($cau) { $t = Read-Host "$cau (y/n)"; return ($t -eq "y" -or $t -eq "Y") }
function LamMoiPath {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}

$coWinget = Co "winget"
$coFfmpeg = (Co "ffmpeg") -and (Co "ffprobe")
$lenhPy = $null
if (Co "py") { $lenhPy = "py" } elseif (Co "python") { $lenhPy = "python" }
$pyDuMoi = $false
if ($lenhPy) {
    $v = & $lenhPy -c "import sys;print(int(sys.version_info>=(3,9)))" 2>$null
    $pyDuMoi = ($v -eq "1")
}
$coNumpy = $false
if ($pyDuMoi) { & $lenhPy -c "import numpy, PIL" 2>$null; $coNumpy = ($LASTEXITCODE -eq 0) }

Write-Host "winget : $coWinget"
Write-Host "ffmpeg : $coFfmpeg"
Write-Host "Python : $(if ($pyDuMoi) { 'OK (' + $lenhPy + ')' } else { 'thiếu hoặc < 3.9' })"
Write-Host "numpy  : $coNumpy"
if ($ChiKiemTra) { exit [int](-not ($coFfmpeg -and $pyDuMoi -and $coNumpy)) }

if (-not $coWinget -and (-not $coFfmpeg -or -not $pyDuMoi)) {
    Write-Host "Không có winget. Cài 'App Installer' từ Microsoft Store, hoặc tải tay:"
    Write-Host "  ffmpeg : https://www.gyan.dev/ffmpeg/builds/  (bản full, giải nén rồi thêm thư mục bin vào PATH)"
    Write-Host "  Python : https://www.python.org/downloads/windows/  (tick 'Add python.exe to PATH')"
    exit 1
}
if (-not $coFfmpeg -and (Hoi "Cài ffmpeg (Gyan.FFmpeg) bằng winget?")) {
    winget install -e --id Gyan.FFmpeg
    LamMoiPath
}
if (-not $pyDuMoi -and (Hoi "Cài Python 3.12 bằng winget?")) {
    winget install -e --id Python.Python.3.12
    LamMoiPath
    if (Co "py") { $lenhPy = "py" } elseif (Co "python") { $lenhPy = "python" }
    $pyDuMoi = [bool]$lenhPy
}
if ($pyDuMoi -and -not $coNumpy -and (Hoi "Cài numpy cho Python ($lenhPy)?")) {
    & $lenhPy -m pip install --user numpy pillow
}
if ($TuyChon -and $pyDuMoi) {
    if (Hoi "Cài faster-whisper (soát lời, ~200 MB kèm model khi chạy lần đầu)?") { & $lenhPy -m pip install --user faster-whisper }
    if (Hoi "Cài opencv-python (che mờ bám vật, ổn định)?") { & $lenhPy -m pip install --user opencv-python }
    if (Hoi "Cài psd-tools (tách layer PSD)?") { & $lenhPy -m pip install --user psd-tools }
}
Write-Host ""
Write-Host "Xong. Mở cửa sổ terminal MỚI (để PATH cập nhật) rồi chạy lại kiểm tra:"
Write-Host "  py -X utf8 kiem_tra_moi_truong.py"
