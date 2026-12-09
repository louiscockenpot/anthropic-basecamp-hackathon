# Runs the Travel Swarm in a visible window (for the demo video) and keeps a log.
Set-Location $PSScriptRoot
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
New-Item -ItemType Directory -Force outputs | Out-Null
$host.UI.RawUI.WindowTitle = "Travel Swarm - live"
.\.venv\Scripts\python.exe -u run_deal_desk.py 2>&1 | Tee-Object -FilePath outputs\run.log
