# Script PowerShell – Thiết lập môi trường OCR Electronics Specs
# Chạy: Right-click → "Run with PowerShell"
# Hoặc: PowerShell -ExecutionPolicy Bypass -File setup_env.ps1

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  OCR Electronics Specs - Setup Môi Trường (PowerShell)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# ── Kiểm tra Python ──
$pythonPath = $null
foreach ($cmd in @("python", "python3", "py")) {
    try {
        $ver = & $cmd --version 2>&1
        if ($ver -match "Python 3\.(9|1[0-9])") {
            $pythonPath = $cmd
            Write-Host "[OK] Dùng: $cmd ($ver)" -ForegroundColor Green
            break
        }
    } catch {}
}

if (-not $pythonPath) {
    Write-Host "[LỖI] Không tìm thấy Python 3.9+ trong PATH!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Hãy tải và cài Python 3.11 từ:" -ForegroundColor Yellow
    Write-Host "  https://www.python.org/downloads/release/python-3119/" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Tích chọn 'Add Python to PATH' khi cài đặt." -ForegroundColor Yellow
    Read-Host "Nhấn Enter để thoát"
    exit 1
}

Set-Location $ProjectRoot
Write-Host "[INFO] Thư mục dự án: $ProjectRoot"
Write-Host ""

# ── Xóa .venv cũ nếu có ──
$venvPath = Join-Path $ProjectRoot ".venv"
if (Test-Path $venvPath) {
    Write-Host "[INFO] Xóa môi trường ảo cũ..."
    Remove-Item $venvPath -Recurse -Force
}

# ── Tạo môi trường ảo ──
Write-Host "[INFO] Đang tạo môi trường ảo .venv..."
& $pythonPath -m venv .venv
Write-Host "[OK] Môi trường ảo đã tạo thành công." -ForegroundColor Green
Write-Host ""

# ── Xác định pip và python trong venv ──
$venvPip    = Join-Path $venvPath "Scripts\pip.exe"
$venvPython = Join-Path $venvPath "Scripts\python.exe"

# ── Nâng cấp pip ──
Write-Host "[INFO] Nâng cấp pip..."
& $venvPip install --upgrade pip --quiet

# ── Cài thư viện ──
Write-Host "[INFO] Đang cài thư viện từ requirements.txt..."
Write-Host "       (Lần đầu có thể mất 3-5 phút tùy tốc độ mạng)"
Write-Host ""
& $venvPip install -r requirements.txt

Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  [THÀNH CÔNG] Môi trường đã sẵn sàng!" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
Write-Host ""
Write-Host "Bước tiếp theo:" -ForegroundColor Yellow
Write-Host "  1. Chép 30 ảnh vào thư mục: data\raw_images\"
Write-Host "  2. Chạy: .venv\Scripts\python.exe src\prepare_data.py"
Write-Host "  3. Điền đáp án vào: data\ground_truth.csv"
Write-Host "  4. Chạy: .venv\Scripts\python.exe src\run_easyocr.py"
Write-Host "  5. Chạy: .venv\Scripts\python.exe src\evaluate.py"
Write-Host ""
Read-Host "Nhấn Enter để thoát"
