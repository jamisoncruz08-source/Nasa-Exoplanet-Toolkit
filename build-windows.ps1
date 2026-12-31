$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
& .\.buildenv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name NASA-Toolkit --collect-data certifi --log-level WARN main.py
exit $LASTEXITCODE
