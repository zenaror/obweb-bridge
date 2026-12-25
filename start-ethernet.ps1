param([string]$Adapter)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Run start-ethernet.ps1 from a regular PowerShell window. The network step requests administrator approval separately.'
}
'OBWEB_RUN_MODE','OBWEB_USERNAME','OBWEB_REO_CODE' | ForEach-Object { Remove-Item "Env:$_" -ErrorAction SilentlyContinue }
if (-not (Test-Path '.venv\Scripts\python.exe')) {
    py -3 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.10 or newer with the Python launcher.' }
}
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -m pip install --quiet --upgrade --no-cache-dir -r requirements.txt
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $python app/login_web.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# Start-Process joins ArgumentList into one Windows command line.
$arguments = '-u "' + (Join-Path $PSScriptRoot 'app\ethernet.py') + '"'
if ($Adapter) {
    if ($Adapter -match '["\\\r\n]') { throw 'Invalid TAP adapter name.' }
    $arguments += ' --adapter="' + $Adapter + '"'
}
Write-Host 'Approve the network prompt. Press Ctrl+C in the network window to stop the bridge.'
$network = Start-Process -FilePath $python -ArgumentList $arguments -WorkingDirectory $PSScriptRoot -Verb RunAs -PassThru -Wait
exit $network.ExitCode
