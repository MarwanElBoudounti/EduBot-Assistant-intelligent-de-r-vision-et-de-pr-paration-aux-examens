$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
& .\.venv\Scripts\python.exe backend\manage.py migrate
& .\.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8000
