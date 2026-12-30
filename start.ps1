Set-Location $PSScriptRoot

$mutex = New-Object System.Threading.Mutex($false, "AirQualityPipeline")
if (-not $mutex.WaitOne(0)) { Write-Host "Already running."; exit 0 }

$env:PREFECT_HOME = "$PSScriptRoot\.prefect"
$env:PREFECT_API_URL = "http://127.0.0.1:4200/api"
$py = ".venv\Scripts\python.exe"

function Stop-IfFailed { if ($LASTEXITCODE -ne 0) { Write-Host "Setup failed."; exit 1 } }

if (-not (Test-Path $py)) { python -m venv .venv; Stop-IfFailed }
& $py -m pip install -q -r requirements.txt; Stop-IfFailed
if (-not (Test-Path "model.joblib")) { & $py run_pipeline.py; Stop-IfFailed }

function Test-Server {
    try { Invoke-RestMethod "$env:PREFECT_API_URL/health" | Out-Null; $true }
    catch { $false }
}

if (-not (Test-Server)) {
    Start-Process powershell -ArgumentList '-NoExit', '-Command', '.venv\Scripts\prefect.exe server start'
    $tries = 0
    while (-not (Test-Server)) {
        Start-Sleep -Seconds 3
        if (++$tries -ge 60) { Write-Host "Server did not start."; exit 1 }
    }
}

& $py src\flow.py