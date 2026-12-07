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
    Write-Output "Created backend\.env from the safe no-key defaults. Add provider keys there if desired."
}

$configuration = Get-Content $envFile -Raw
$generated = & $python -c "from cryptography.fernet import Fernet; import secrets; print(Fernet.generate_key().decode()); print(secrets.token_urlsafe(48))"
if ($LASTEXITCODE -ne 0 -or $generated.Count -lt 2) {
    throw "Could not generate secure account setup and encryption values."
}
$encryptionKey = $generated[0].Trim()
$setupToken = $generated[1].Trim()
if ($configuration -match "(?m)^APP_ENCRYPTION_KEY=\s*$") {
    $configuration = [regex]::Replace($configuration, "(?m)^APP_ENCRYPTION_KEY=\s*$", "APP_ENCRYPTION_KEY=$encryptionKey")
} elseif ($configuration -notmatch "(?m)^APP_ENCRYPTION_KEY=.+$") {
    $configuration += "`r`nAPP_ENCRYPTION_KEY=$encryptionKey`r`n"
}
if ($configuration -match "(?m)^ADMIN_SETUP_TOKEN=\s*$") {
    $configuration = [regex]::Replace($configuration, "(?m)^ADMIN_SETUP_TOKEN=\s*$", "ADMIN_SETUP_TOKEN=$setupToken")
} elseif ($configuration -notmatch "(?m)^ADMIN_SETUP_TOKEN=.+$") {
    $configuration += "`r`nADMIN_SETUP_TOKEN=$setupToken`r`n"
}
Set-Content -Path $envFile -Value $configuration -NoNewline
Write-Output "Secure encryption and initial-admin setup values are stored in backend\.env. Use ADMIN_SETUP_TOKEN on the first-run setup page."

Push-Location $backendPath
try {
    & $python -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) {
        throw "Database migration failed with code $LASTEXITCODE; the API was not started."
    }
    & $python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
    if ($LASTEXITCODE -ne 0) {
        throw "Backend server exited with code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
