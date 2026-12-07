# Builds dist\Clausewise\Clausewise.exe (Windows). Needs: pip install pywebview pyinstaller
# Put your .env next to the .exe afterwards (it is never bundled into the build).
python -m PyInstaller --noconfirm --windowed --name Clausewise `
  --add-data "app/static;app/static" `
  --collect-submodules uvicorn `
  --collect-all google.genai `
  desktop.py
Write-Host "Done. Copy your .env into dist\Clausewise\ and run Clausewise.exe"
