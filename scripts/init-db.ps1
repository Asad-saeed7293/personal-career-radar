$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$backendPath = Join-Path $repoRoot "backend"
$python = Join-Path $backendPath ".venv\Scripts\python.exe"
$envFile = Join-Path $backendPath ".env"
$envExample = Join-Path $backendPath ".env.example"

if (-not (Test-Path $python)) {
    throw "Backend virtual environment not found. Create it and install backend\requirements.txt first."
}
if (-not (Test-Path $envFile)) {
    Copy-Item $envExample $envFile
    Write-Output "Created backend\.env from the safe no-key defaults."
}

Push-Location $backendPath
try {
    & $python -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) {
        throw "Database migration failed with code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
