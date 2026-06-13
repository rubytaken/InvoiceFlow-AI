param(
    [int]$Port = 8501,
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
    & $Python -c "import streamlit; print('streamlit ready')"
    if ($LASTEXITCODE -ne 0) {
        throw "Dashboard dependencies are missing. Run: .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt"
    }

    if ($ValidateOnly) {
        exit 0
    }

    & $Python -m streamlit run dashboard/streamlit_app.py --server.port $Port
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}

