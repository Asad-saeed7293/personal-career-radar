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
    # Some Next.js builds halt once on a security-advisory notice: the dev server
    # prints the notice and exits non-zero within a few seconds, then runs
    # normally when restarted. Retry an early non-zero exit so this one-time halt
    # does not take the whole launcher down. A server that ran a while before
    # exiting is treated as a genuine stop, not the advisory halt.
    $maxAttempts = 5
    for ($attempt = 1; $attempt -le $maxAttempts; $attempt++) {
        $startedAt = Get-Date
        npm run dev -- --hostname 127.0.0.1
        $exitCode = $LASTEXITCODE
        $ranSeconds = [int]((Get-Date) - $startedAt).TotalSeconds

        if ($exitCode -eq 0) {
            break
        }
        if ($ranSeconds -ge 30) {
            throw "Frontend server exited with code $exitCode after running for ${ranSeconds}s."
        }
        if ($attempt -ge $maxAttempts) {
            throw "Frontend server exited with code $exitCode on all $maxAttempts startup attempts."
        }
        Write-Output "Frontend dev server exited early (code $exitCode, ${ranSeconds}s); retrying ($attempt/$maxAttempts) past the one-time Next.js advisory halt..."
        Start-Sleep -Seconds 1
    }
}
finally {
    Pop-Location
}
