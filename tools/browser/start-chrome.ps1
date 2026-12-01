<#
.SYNOPSIS
    Start a visible Chrome window with a remote-debugging port and a dedicated profile.

.DESCRIPTION
    The apply-job skill attaches to this window with Playwright over the Chrome DevTools
    Protocol (CDP). The window is a normal, visible Chrome that you can watch and take over
    at any time (sign-ins, CAPTCHAs, final submit).

    - Uses a dedicated profile directory, never your everyday Chrome profile. Chrome 136 and
      later refuse remote debugging on the default profile, and a separate profile keeps the
      agent away from your personal cookies and saved passwords.
    - The debugging port listens on 127.0.0.1 only.
    - If something already listens on the port, the script reports it and exits without
      starting a second Chrome.
    - The default profile directory is <repo>/chrome-profile/, which is git-ignored.

.PARAMETER Port
    Remote-debugging port. Default 9222.

.PARAMETER ProfileDir
    Directory for the dedicated Chrome profile. Created if missing.
    Default: <repo root>/chrome-profile

.PARAMETER ChromePath
    Full path to chrome.exe. Default: auto-detected from the usual install locations.

.PARAMETER Url
    Page to open first. Default: about:blank

.PARAMETER TimeoutSeconds
    How long to wait for the debugging port to open. Default 15.

.PARAMETER DryRun
    Print the resolved Chrome command line and exit without starting anything.

.EXAMPLE
    .\tools\browser\start-chrome.ps1

.EXAMPLE
    .\tools\browser\start-chrome.ps1 -Port 9223 -Url https://example.com/careers -DryRun
#>
[CmdletBinding()]
param(
    [ValidateRange(1024, 65535)]
    [int]$Port = 9222,
    [string]$ProfileDir = '',
    [string]$ChromePath = '',
    [string]$Url = 'about:blank',
    [ValidateRange(1, 300)]
    [int]$TimeoutSeconds = 15,
    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Find-Chrome {
    $candidates = @(
        (Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'),
        (Join-Path ${env:ProgramFiles(x86)} 'Google\Chrome\Application\chrome.exe'),
        (Join-Path $env:LOCALAPPDATA 'Google\Chrome\Application\chrome.exe')
    )
    foreach ($c in $candidates) {
        if ($c -and (Test-Path -LiteralPath $c)) { return $c }
    }
    $cmd = Get-Command chrome.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

function Test-PortOpen([int]$P) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $iar = $client.BeginConnect('127.0.0.1', $P, $null, $null)
        if (-not $iar.AsyncWaitHandle.WaitOne(500)) { return $false }
        $client.EndConnect($iar)
        return $true
    } catch {
        return $false
    } finally {
        $client.Close()
    }
}

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if (-not $ProfileDir) { $ProfileDir = Join-Path $repoRoot 'chrome-profile' }
$ProfileDir = [System.IO.Path]::GetFullPath($ProfileDir)

if (-not $ChromePath) { $ChromePath = Find-Chrome }
if (-not $ChromePath -or -not (Test-Path -LiteralPath $ChromePath)) {
    throw 'chrome.exe not found. Install Google Chrome or pass -ChromePath.'
}

$chromeArgs = @(
    "--remote-debugging-port=$Port",
    '--remote-debugging-address=127.0.0.1',
    "--user-data-dir=`"$ProfileDir`"",
    '--no-first-run',
    '--no-default-browser-check',
    $Url
)

if ($DryRun) {
    Write-Output "Chrome:  $ChromePath"
    Write-Output "Profile: $ProfileDir"
    Write-Output "Command: `"$ChromePath`" $($chromeArgs -join ' ')"
    Write-Output "CDP URL: http://127.0.0.1:$Port"
    return
}

if (Test-PortOpen $Port) {
    Write-Output "Port $Port is already open; reusing the running debug Chrome."
    Write-Output "CDP URL: http://127.0.0.1:$Port"
    return
}

if (-not (Test-Path -LiteralPath $ProfileDir)) {
    New-Item -ItemType Directory -Path $ProfileDir | Out-Null
}

Start-Process -FilePath $ChromePath -ArgumentList $chromeArgs | Out-Null

$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
while ((Get-Date) -lt $deadline) {
    if (Test-PortOpen $Port) {
        Write-Output "Chrome is ready. CDP URL: http://127.0.0.1:$Port"
        Write-Output "Profile: $ProfileDir"
        return
    }
    Start-Sleep -Milliseconds 300
}
throw "Chrome started but port $Port did not open within $TimeoutSeconds s. " +
      'Close other Chrome windows that use the same profile and try again.'
