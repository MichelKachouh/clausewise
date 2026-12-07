# Builds dist\Clausewise\Clausewise.exe (Windows). Needs: pip install pywebview pyinstaller
# Close Clausewise.exe first (a running exe locks its files).
python -m PyInstaller --noconfirm --windowed --name Clausewise `
  --icon assets/icon.ico `
  --add-data "app/static;app/static" `
  --add-data "assets/icon.ico;assets" `
  --collect-submodules uvicorn `
  --collect-all google.genai `
  desktop.py

# The build wipes dist\, so put the key file back. It is never bundled by PyInstaller.
if (Test-Path .env) {
  Copy-Item .env dist\Clausewise\.env
  Write-Host "Copied .env next to the exe."
} else {
  Write-Host "No .env found: copy yours into dist\Clausewise\ before running the exe."
}
Write-Host "Done: dist\Clausewise\Clausewise.exe"
