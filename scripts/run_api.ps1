param(
    [int]$Port = 8000,
    [switch]$ValidateOnly
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $Python)) {
    throw "Project environment not found. Run: py -3.11 -m venv .venv"
}

Push-Location $ProjectRoot
try {
    & $Python --version
    & $Python -c "import cv2, fastapi, uvicorn; print('uvicorn ready')"
    if ($LASTEXITCODE -ne 0) {
        throw "Backend dependencies are missing. Run: .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt"
    }

    if ($ValidateOnly) {
        exit 0
    }

    & $Python -m uvicorn app.main:app --reload --host 127.0.0.1 --port $Port
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}

