# Starts (or resumes) the retrain-v2 orchestrator as a detached background process.
#   powershell -ExecutionPolicy Bypass -File C:\src\build-runtime\launch-retrain.ps1
$ErrorActionPreference = 'Stop'
$py = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
$running = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" | Where-Object { $_.CommandLine -match 'z5-retrain\.py' }
if ($running) { Write-Host "Already running (PID $($running.ProcessId -join ', '))."; return }
Start-Process -FilePath $py -WorkingDirectory 'C:\src' -WindowStyle Hidden `
  -ArgumentList @('-u', '-B', 'C:\src\build-runtime\z5-retrain.py') `
  -RedirectStandardOutput 'C:\z5-artifacts\retrain.out' -RedirectStandardError 'C:\z5-artifacts\retrain.err'
Write-Host "Started. Status: C:\z5-artifacts\STATUS.md   Log: C:\z5-artifacts\retrain.log"
