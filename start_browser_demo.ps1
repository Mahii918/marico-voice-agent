$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$python = Join-Path $root '.venv/Scripts/python.exe'
$preview = Join-Path $root '.demo/public'
$data = Join-Path $preview 'data'
New-Item -ItemType Directory -Path $data -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $root 'data/Marico_Synthetic_Data.xlsx') -Destination $data

# The user chooses when to start the paid-capable worker.
if (Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue) {
    throw 'Port 8765 is in use. Stop the existing dashboard preview before starting voice.'
}
$env:MARICO_DEMO_ACCESS_CODE = [guid]::NewGuid().ToString('N')
$env:MARICO_CONFIG_PATH = Join-Path $root '.env'
$env:PYTHONIOENCODING = 'utf-8'
$dashboard = Join-Path $root 'src/dashboard.py'
$agent = Join-Path $root 'src/agent.py'
$worker = Start-Process -FilePath $python -ArgumentList ('"{0}" start' -f $agent) -WorkingDirectory $preview -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $preview 'worker.log') -RedirectStandardError (Join-Path $preview 'worker.error.log')
try {
    Write-Host "Local dashboard: http://localhost:8765"
    Write-Host "One-call access code: $env:MARICO_DEMO_ACCESS_CODE"
    Push-Location -LiteralPath $preview
    try {
        & $python -m streamlit run $dashboard --server.headless true --server.address 127.0.0.1 --server.port 8765 --browser.gatherUsageStats false
    } finally {
        Pop-Location
    }
} finally {
    if (-not $worker.HasExited) { Stop-Process -Id $worker.Id }
    Remove-Item Env:MARICO_CONFIG_PATH -ErrorAction SilentlyContinue
    Remove-Item Env:MARICO_DEMO_ACCESS_CODE -ErrorAction SilentlyContinue
}

