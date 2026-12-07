$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$frontendPath = Join-Path $repoRoot "frontend"
$envFile = Join-Path $frontendPath ".env.local"
$envExample = Join-Path $frontendPath ".env.local.example"

if (-not (Test-Path (Join-Path $frontendPath "node_modules"))) {
    throw "Frontend dependencies not found. Run npm ci from the frontend directory first."
}
if (-not (Test-Path $envFile)) {
    Copy-Item $envExample $envFile
    Write-Output "Created frontend\.env.local with the local API URL."
}

Push-Location $frontendPath
try {
    npm run dev -- --hostname 127.0.0.1
    if ($LASTEXITCODE -ne 0) {
        throw "Frontend server exited with code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
