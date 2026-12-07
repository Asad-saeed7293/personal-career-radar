$ErrorActionPreference = "Stop"

$repoRoot = $PSScriptRoot
$backendScript = Join-Path $repoRoot "scripts\start-backend.ps1"
$frontendScript = Join-Path $repoRoot "scripts\start-frontend.ps1"
$backendPython = Join-Path $repoRoot "backend\.venv\Scripts\python.exe"
$frontendModules = Join-Path $repoRoot "frontend\node_modules"
$frontendEnvFile = Join-Path $repoRoot "frontend\.env.local"
$frontendEnvExample = Join-Path $repoRoot "frontend\.env.local.example"
$logDirectory = Join-Path $repoRoot ".startup-logs"
$runId = Get-Date -Format "yyyyMMdd-HHmmss"
$backendLog = Join-Path $logDirectory "backend-$runId.log"
$backendErrorLog = Join-Path $logDirectory "backend-error-$runId.log"
$frontendLog = Join-Path $logDirectory "frontend-$runId.log"
$frontendErrorLog = Join-Path $logDirectory "frontend-error-$runId.log"
$backendUri = "http://127.0.0.1:8000/api/health"
$frontendUri = "http://127.0.0.1:3000/login"
$backendProcess = $null
$frontendProcess = $null
$stopRequested = $false

function Test-Endpoint {
    param(
        [Parameter(Mandatory = $true)][string]$Uri,
        [Parameter(Mandatory = $true)][string]$ExpectedContent
    )

    try {
        $response = Invoke-WebRequest -Uri $Uri -UseBasicParsing -TimeoutSec 2
        return $response.StatusCode -eq 200 -and $response.Content.Contains($ExpectedContent)
    }
    catch {
        return $false
    }
}

function Test-PortInUse {
    param([Parameter(Mandatory = $true)][int]$Port)
    return [bool](Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
}

function Assert-FrontendApiBase {
    $configured = [Environment]::GetEnvironmentVariable("NEXT_PUBLIC_API_BASE_URL", "Process")
    if (-not $configured -and (Test-Path $frontendEnvFile)) {
        $line = Get-Content $frontendEnvFile | Where-Object { $_ -match "^\s*NEXT_PUBLIC_API_BASE_URL\s*=" } | Select-Object -Last 1
        if ($line) {
            $configured = ($line -split "=", 2)[1].Trim().Trim('"').Trim("'")
        }
    }
    if (-not $configured) {
        $configured = "http://localhost:8000/api"
    }

    $apiUri = $null
    if (-not [Uri]::TryCreate($configured, [UriKind]::Absolute, [ref]$apiUri) -or
        $apiUri.Scheme -ne "http" -or
        $apiUri.Port -ne 8000 -or
        $apiUri.AbsolutePath.TrimEnd("/") -ne "/api" -or
        $apiUri.Host -notin @("localhost", "127.0.0.1")) {
        throw "Frontend API configuration must target http://127.0.0.1:8000/api or http://localhost:8000/api. Update frontend\.env.local; existing settings were not overwritten."
    }
}

function Write-RecentLog {
    param([Parameter(Mandatory = $true)][string]$Path)
    if (Test-Path $Path) {
        Get-Content -Path $Path -Tail 30
    }
}

function Get-DescendantProcessIds {
    param([Parameter(Mandatory = $true)][int]$ParentId)
    $allProcesses = Get-CimInstance Win32_Process
    $result = [System.Collections.Generic.List[int]]::new()
    $pending = [System.Collections.Generic.Queue[int]]::new()
    $pending.Enqueue($ParentId)

    while ($pending.Count -gt 0) {
        $currentId = $pending.Dequeue()
        foreach ($child in $allProcesses | Where-Object { $_.ParentProcessId -eq $currentId }) {
            $result.Add([int]$child.ProcessId)
            $pending.Enqueue([int]$child.ProcessId)
        }
    }

    return $result
}

function Stop-OwnedProcess {
    param([System.Diagnostics.Process]$Process)
    if ($null -eq $Process) { return }

    $descendants = Get-DescendantProcessIds -ParentId $Process.Id
    for ($index = $descendants.Count - 1; $index -ge 0; $index--) {
        Stop-Process -Id $descendants[$index] -Force -ErrorAction SilentlyContinue
    }
    Stop-Process -Id $Process.Id -Force -ErrorAction SilentlyContinue
}

function Start-ServiceScript {
    param(
        [Parameter(Mandatory = $true)][string]$ScriptPath,
        [Parameter(Mandatory = $true)][string]$LogPath,
        [Parameter(Mandatory = $true)][string]$ErrorLogPath
    )

    "===== Started $(Get-Date -Format o) =====" | Set-Content -Path $LogPath
    "===== Started $(Get-Date -Format o) =====" | Set-Content -Path $ErrorLogPath
    return Start-Process `
        -FilePath (Join-Path $PSHOME "powershell.exe") `
        -ArgumentList @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "`"$ScriptPath`"") `
        -WorkingDirectory $repoRoot `
        -RedirectStandardOutput $LogPath `
        -RedirectStandardError $ErrorLogPath `
        -PassThru `
        -WindowStyle Hidden
}

function Wait-ForService {
    param(
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][System.Diagnostics.Process]$Process,
        [Parameter(Mandatory = $true)][string]$Uri,
        [Parameter(Mandatory = $true)][string]$ExpectedContent,
        [Parameter(Mandatory = $true)][string]$LogPath,
        [Parameter(Mandatory = $true)][string]$ErrorLogPath,
        [int]$TimeoutSeconds = 120
    )

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        $Process.Refresh()
        if ($Process.HasExited) {
            Write-Host "$Name failed during startup. Recent log output:"
            Write-RecentLog -Path $LogPath
            Write-RecentLog -Path $ErrorLogPath
            throw "$Name exited with code $($Process.ExitCode). See $LogPath"
        }
        if (Test-Endpoint -Uri $Uri -ExpectedContent $ExpectedContent) {
            Write-Host "$Name is ready at $Uri"
            return
        }
        Start-Sleep -Seconds 2
    }

    Write-Host "$Name did not become reachable. Recent log output:"
    Write-RecentLog -Path $LogPath
    Write-RecentLog -Path $ErrorLogPath
    throw "$Name did not become ready within $TimeoutSeconds seconds. See $LogPath"
}

try {
    if (-not (Test-Path $backendScript) -or -not (Test-Path $frontendScript)) {
        throw "A required project startup script is missing from scripts\."
    }
    if (-not (Test-Path $backendPython)) {
        throw "Backend virtual environment is missing. Create backend\.venv and install backend\requirements.txt first."
    }
    if (-not (Test-Path $frontendModules)) {
        throw "Frontend dependencies are missing. Run npm ci from frontend\ first."
    }
    if (-not (Test-Path $frontendEnvFile)) {
        if (-not (Test-Path $frontendEnvExample)) {
            throw "Frontend API configuration and frontend\.env.local.example are both missing."
        }
        Copy-Item $frontendEnvExample $frontendEnvFile
        Write-Host "Created frontend\.env.local from the local API URL example."
    }
    Assert-FrontendApiBase

    New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null

    $backendAlreadyReady = Test-Endpoint -Uri $backendUri -ExpectedContent '"status":"ok"'
    $frontendAlreadyReady = Test-Endpoint -Uri $frontendUri -ExpectedContent 'Sign in'
    if ((Test-PortInUse -Port 8000) -and -not $backendAlreadyReady) {
        throw "Port 8000 is occupied by a service that is not this project's healthy backend. Stop or reconfigure that service; no process was started."
    }
    if ((Test-PortInUse -Port 3000) -and -not $frontendAlreadyReady) {
        throw "Port 3000 is occupied by a service that is not this project's frontend. Stop or reconfigure that service; no process was started."
    }

    if ($backendAlreadyReady) {
        Write-Host "Backend is already healthy at http://127.0.0.1:8000; reusing it without starting a duplicate."
    }
    else {
        Write-Host "Starting backend (migrations run without resetting the database)..."
        $backendProcess = Start-ServiceScript -ScriptPath $backendScript -LogPath $backendLog -ErrorLogPath $backendErrorLog
        Wait-ForService -Name "Backend" -Process $backendProcess -Uri $backendUri -ExpectedContent '"status":"ok"' -LogPath $backendLog -ErrorLogPath $backendErrorLog
    }

    if ($frontendAlreadyReady) {
        Write-Host "Frontend is already reachable at http://127.0.0.1:3000; reusing it without starting a duplicate."
    }
    else {
        Write-Host "Starting frontend..."
        $frontendProcess = Start-ServiceScript -ScriptPath $frontendScript -LogPath $frontendLog -ErrorLogPath $frontendErrorLog
        Wait-ForService -Name "Frontend" -Process $frontendProcess -Uri $frontendUri -ExpectedContent "Sign in" -LogPath $frontendLog -ErrorLogPath $frontendErrorLog
    }

    Write-Host ""
    Write-Host "AI Learning Engine is available at http://127.0.0.1:3000"
    Write-Host "Backend log: $backendLog"
    Write-Host "Backend errors: $backendErrorLog"
    Write-Host "Frontend log: $frontendLog"
    Write-Host "Frontend errors: $frontendErrorLog"
    Write-Host "Press Ctrl+C to stop only the services started by this launcher."

    $cancelHandler = [ConsoleCancelEventHandler]{
        param($sender, $eventArgs)
        $eventArgs.Cancel = $true
        $script:stopRequested = $true
    }
    [Console]::add_CancelKeyPress($cancelHandler)
    $backendFailureSince = $null
    $frontendFailureSince = $null
    try {
        while (-not $stopRequested) {
            if ($null -ne $backendProcess) {
                $backendProcess.Refresh()
                if ($backendProcess.HasExited) {
                    Write-Host "Backend stopped unexpectedly. Recent log output:"
                    Write-RecentLog -Path $backendLog
                    Write-RecentLog -Path $backendErrorLog
                    throw "Backend exited with code $($backendProcess.ExitCode)."
                }
                if (Test-Endpoint -Uri $backendUri -ExpectedContent '"status":"ok"') {
                    $backendFailureSince = $null
                } elseif ($null -eq $backendFailureSince) {
                    $backendFailureSince = Get-Date
                } elseif (((Get-Date) - $backendFailureSince).TotalSeconds -ge 30) {
                    throw "Backend health check has failed for 30 seconds. See $backendLog"
                }
            }
            if ($null -ne $frontendProcess) {
                $frontendProcess.Refresh()
                if ($frontendProcess.HasExited) {
                    Write-Host "Frontend stopped unexpectedly. Recent log output:"
                    Write-RecentLog -Path $frontendLog
                    Write-RecentLog -Path $frontendErrorLog
                    throw "Frontend exited with code $($frontendProcess.ExitCode)."
                }
                if (Test-Endpoint -Uri $frontendUri -ExpectedContent "Sign in") {
                    $frontendFailureSince = $null
                } elseif ($null -eq $frontendFailureSince) {
                    $frontendFailureSince = Get-Date
                } elseif (((Get-Date) - $frontendFailureSince).TotalSeconds -ge 30) {
                    throw "Frontend reachability check has failed for 30 seconds. See $frontendLog"
                }
            }
            Start-Sleep -Seconds 3
        }
    }
    finally {
        [Console]::remove_CancelKeyPress($cancelHandler)
    }
}
finally {
    if ($null -ne $frontendProcess) {
        Stop-OwnedProcess -Process $frontendProcess
    }
    if ($null -ne $backendProcess) {
        Stop-OwnedProcess -Process $backendProcess
    }
    if ($null -ne $backendProcess -or $null -ne $frontendProcess) {
        Write-Host "Stopped launcher-owned services."
    }
}
