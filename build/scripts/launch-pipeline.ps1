# Starts a stage of the Zen 5 Thorium build as a detached background process.
#   powershell -ExecutionPolicy Bypass -File C:\src\build-runtime\launch-pipeline.ps1 a
# Safe to run again: it refuses to start a second copy and every stage resumes.
param([Parameter(Mandatory = $true)][string]$Stage)
$ErrorActionPreference = 'Stop'

$py = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
if (-not (Test-Path -LiteralPath $py)) { throw "Python 3.12 not found at $py" }
$script = 'C:\src\build-runtime\z5-pipeline.py'
foreach ($p in @($script, 'C:\src\run-thorium-step.py', 'C:\z5-artifacts\state.json')) {
    if (-not (Test-Path -LiteralPath $p)) { throw "Missing $p" }
}

$running = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" |
    Where-Object { $_.CommandLine -match 'z5-pipeline\.py' }
if ($running) {
    Write-Host "Already running (PID $($running.ProcessId -join ', ')). Not starting another copy."
    return
}

$free = [math]::Round((Get-PSDrive -Name C).Free / 1GB, 1)
Write-Host "Free space on C: $free GiB"
if ($free -lt 45) { throw "Less than 45 GiB free on C: - free some space first." }

$onAc = (Get-CimInstance -Namespace root\wmi -ClassName BatteryStatus -ErrorAction SilentlyContinue |
    Select-Object -First 1).PowerOnline
if ($onAc -eq $false) { Write-Warning 'Laptop is on battery. Plug in AC; the build pauses below 40%.' }

$log = "C:\z5-artifacts\pipeline-$Stage.log"
Start-Process -FilePath $py -WorkingDirectory 'C:\src' -WindowStyle Hidden `
    -ArgumentList @('-u', '-B', $script, $Stage) `
    -RedirectStandardOutput $log -RedirectStandardError "$log.err"

Write-Host "Started stage '$Stage'. It keeps running if you close this window."
Write-Host "Progress : Get-Content '$log' -Tail 20 -Wait"
Write-Host "Status   : C:\z5-artifacts\STATUS.md (and BLOCKED.md if something stops it)"
