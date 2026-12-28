$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location ..
python -m uvicorn product.api.main:app --host 127.0.0.1 --port 8000
