<#
.SYNOPSIS
Local deployment of the E2EPS demo as two local processes (ADR-E2EPS-048), Windows.

.DESCRIPTION
1. Installs everything inside the repository, never in shared environments:
   - the Python 3.11 virtual environment .venv with the locked dependencies (Poetry), including the optional
     scenario assistant SDK;
   - Poetry itself in .tools\poetry when it is not on PATH;
   - the locked npm packages in frontend\node_modules.
2. Starts the API (uvicorn, http://127.0.0.1:8000) and the frontend (Vite, http://127.0.0.1:5180) from those
   environments, and stops both on Ctrl+C.

Needs Python 3.11 (the py launcher or python on PATH) and Node 20 or later. Runs on Windows PowerShell 5.1 and
PowerShell 7. From cmd.exe or Explorer, use scripts\local-deploy.cmd. The Linux version is scripts/local-deploy.sh.

.PARAMETER InstallOnly
Install, do not start the processes.

.PARAMETER SkipInstall
Start with the environments already installed.

.PARAMETER NoAssistant
Skip the optional Copilot SDK of the scenario assistant.

.PARAMETER SmokeTest
Start both processes, check they answer, then stop them.

.PARAMETER ApiPort
API port (default: E2EPS_API_PORT, or 8000).

.PARAMETER Python
Python 3.11 interpreter used to create .venv (default: PYTHON, then py -3.11, python3.11, python).
#>
[CmdletBinding()]
param(
    [switch]$InstallOnly,
    [switch]$SkipInstall,
    [switch]$NoAssistant,
    [switch]$SmokeTest,
    [int]$ApiPort = $(if ($env:E2EPS_API_PORT) { [int]$env:E2EPS_API_PORT } else { 8000 }),
    [string]$Python = $env:PYTHON
)

$ErrorActionPreference = 'Stop'

$RepoRoot = Split-Path -Parent $PSScriptRoot
$OnWindows = ($PSVersionTable.PSVersion.Major -lt 6) -or $IsWindows
$BinDir = if ($OnWindows) { 'Scripts' } else { 'bin' }
$Exe = if ($OnWindows) { '.exe' } else { '' }
$Venv = Join-Path $RepoRoot '.venv'
$VenvPython = Join-Path (Join-Path $Venv $BinDir) "python$Exe"
$PoetryVenv = Join-Path $RepoRoot (Join-Path '.tools' 'poetry')
$PoetryVersion = '1.8.5'
$Frontend = Join-Path $RepoRoot 'frontend'
$ViteJs = Join-Path $Frontend (Join-Path 'node_modules' (Join-Path 'vite' (Join-Path 'bin' 'vite.js')))
$ApiHost = '127.0.0.1'
# The API's CORS allows only this frontend port (ADR-E2EPS-035).
$FrontendPort = 5180

function Write-Step([string]$Message) { Write-Host "[local-deploy] $Message" }

function Invoke-Native {
    param([string]$FilePath, [string[]]$Arguments)
    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) { throw "'$FilePath $($Arguments -join ' ')' failed with exit code $LASTEXITCODE" }
}

function Test-Python311([string]$FilePath, [string[]]$Prefix) {
    if (-not (Get-Command $FilePath -ErrorAction SilentlyContinue)) { return $null }
    $code = 'import sys; print(sys.executable) if sys.version_info[:2] == (3, 11) else sys.exit(1)'
    try {
        $out = & $FilePath @Prefix -c $code 2>$null
        if ($LASTEXITCODE -eq 0 -and $out) { return ([string]$out).Trim() }
    } catch { }
    return $null
}

function Find-Python {
    $candidates = @()
    if ($Python) { $candidates += , @($Python, @()) }
    $candidates += , @('py', @('-3.11'))
    $candidates += , @('python3.11', @())
    $candidates += , @('python', @())
    $candidates += , @('python3', @())
    foreach ($candidate in $candidates) {
        $found = Test-Python311 $candidate[0] $candidate[1]
        if ($found) { return $found }
    }
    throw 'Python 3.11 not found; install it (https://www.python.org/downloads/) or pass -Python <path>'
}

function Assert-Node {
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw 'Node.js not found; install Node 20 or later' }
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { throw 'npm not found; install Node 20 or later' }
    $major = [int](([string](& node --version)).Trim().TrimStart('v').Split('.')[0])
    if ($major -lt 20) { throw "Node $major found; Node 20 or later is needed" }
}

function Find-Poetry([string]$BasePython) {
    $onPath = Get-Command poetry -ErrorAction SilentlyContinue
    if ($onPath) { return $onPath.Source }
    $poetry = Join-Path (Join-Path $PoetryVenv $BinDir) "poetry$Exe"
    if (-not (Test-Path $poetry)) {
        Write-Step "Poetry not on PATH; installing Poetry $PoetryVersion in .tools\poetry"
        Invoke-Native $BasePython @('-m', 'venv', $PoetryVenv)
        $toolPython = Join-Path (Join-Path $PoetryVenv $BinDir) "python$Exe"
        Invoke-Native $toolPython @('-m', 'pip', 'install', '--quiet', '--upgrade', 'pip')
        Invoke-Native $toolPython @('-m', 'pip', 'install', '--quiet', "poetry==$PoetryVersion")
    }
    return $poetry
}

function Install-Python {
    $basePython = Find-Python
    if (-not (Test-Path $VenvPython)) {
        Write-Step "Creating .venv with $basePython"
        Invoke-Native $basePython @('-m', 'venv', $Venv)
    }
    $poetry = Find-Poetry $basePython
    $arguments = @('install', '--no-interaction')
    if (-not $NoAssistant) { $arguments += @('--with', 'assistant') }
    Write-Step 'Installing the locked Python dependencies in .venv'
    $savedVirtualEnv = $env:VIRTUAL_ENV
    $savedPath = $env:PATH
    try {
        $env:VIRTUAL_ENV = $Venv
        $env:PATH = (Join-Path $Venv $BinDir) + [IO.Path]::PathSeparator + $env:PATH
        Push-Location $RepoRoot
        try { Invoke-Native $poetry $arguments } finally { Pop-Location }
    } finally {
        $env:VIRTUAL_ENV = $savedVirtualEnv
        $env:PATH = $savedPath
    }
}

function Install-Frontend {
    Assert-Node
    $marker = Join-Path $Frontend (Join-Path 'node_modules' '.package-lock.json')
    $lock = Join-Path $Frontend 'package-lock.json'
    if ((Test-Path $marker) -and ((Get-Item -Force $marker).LastWriteTimeUtc -gt (Get-Item $lock).LastWriteTimeUtc)) {
        Write-Step 'frontend\node_modules is up to date'
        return
    }
    Write-Step 'Installing the locked npm packages in frontend\node_modules'
    Push-Location $Frontend
    try { Invoke-Native 'npm' @('ci', '--no-audit', '--no-fund') } finally { Pop-Location }
}

function Test-PortFree([int]$Port) {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Parse('127.0.0.1'), $Port)
    try { $listener.Start(); return $true } catch { return $false } finally { $listener.Stop() }
}

function Wait-Http([string]$Url, [System.Diagnostics.Process[]]$Processes) {
    $deadline = (Get-Date).AddSeconds(120)
    while ((Get-Date) -lt $deadline) {
        foreach ($process in $Processes) {
            if ($process.HasExited) { return $false }
        }
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2
            if ($response.StatusCode -eq 200) { return $true }
        } catch { }
        Start-Sleep -Seconds 1
    }
    return $false
}

function Stop-ProcessTree([System.Diagnostics.Process]$Process) {
    if ($null -eq $Process -or $Process.HasExited) { return }
    if ($OnWindows) {
        # The venv python.exe is a launcher with a child interpreter, so stop the whole tree.
        & taskkill /PID $Process.Id /T /F 2>&1 | Out-Null
    } else {
        Stop-Process -Id $Process.Id -ErrorAction SilentlyContinue
    }
    $Process.WaitForExit(10000) | Out-Null
}

function Start-Demo {
    if (-not (Test-Path $VenvPython)) { throw '.venv not found; run without -SkipInstall first' }
    if (-not (Test-Path $ViteJs)) { throw 'frontend\node_modules not found; run without -SkipInstall first' }
    Assert-Node
    if (-not (Test-PortFree $ApiPort)) { throw "port $ApiPort is in use; stop that process or pass -ApiPort" }
    if (-not (Test-PortFree $FrontendPort)) { throw "port $FrontendPort is in use; stop that process first" }

    $api = $null
    $web = $null
    $savedApiUrl = $env:VITE_E2EPS_API_URL
    try {
        Write-Step "Starting the API on http://${ApiHost}:$ApiPort"
        $api = Start-Process -FilePath $VenvPython -WorkingDirectory $RepoRoot -NoNewWindow -PassThru -ArgumentList @(
            '-m', 'uvicorn', 'e2eps.api.app:create_app', '--factory', '--host', $ApiHost, '--port', "$ApiPort")

        Write-Step "Starting the frontend on http://127.0.0.1:$FrontendPort"
        $env:VITE_E2EPS_API_URL = "http://${ApiHost}:$ApiPort"
        $node = (Get-Command node).Source
        $web = Start-Process -FilePath $node -WorkingDirectory $Frontend -NoNewWindow -PassThru -ArgumentList @(
            $ViteJs, '--port', "$FrontendPort", '--strictPort')

        if (-not (Wait-Http "http://${ApiHost}:$ApiPort/health" @($api, $web))) { throw "the API did not answer on port $ApiPort" }
        if (-not (Wait-Http "http://127.0.0.1:$FrontendPort/" @($api, $web))) { throw "the frontend did not answer on port $FrontendPort" }

        if ($SmokeTest) {
            Write-Step 'Smoke test passed: API and frontend answer'
            return
        }
        Write-Step "Ready: open http://127.0.0.1:$FrontendPort (API docs at http://${ApiHost}:$ApiPort/docs). Ctrl+C stops both."
        while (-not $api.HasExited -and -not $web.HasExited) { Start-Sleep -Seconds 1 }
        throw 'a process stopped; stopping the other one'
    } finally {
        $env:VITE_E2EPS_API_URL = $savedApiUrl
        Stop-ProcessTree $web
        Stop-ProcessTree $api
    }
}

if (-not $SkipInstall) {
    Install-Python
    Install-Frontend
}
if (-not $InstallOnly) {
    Start-Demo
}
