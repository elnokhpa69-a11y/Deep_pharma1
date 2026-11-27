
name: Build Deep Pharma for Windows 7

on:
  workflow_dispatch:
  push:
    branches: [main]

jobs:
  build:
    runs-on: windows-2022
    steps:
      - uses: actions/checkout@v4

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.8'
          architecture: 'x86'

      - name: Install PyInstaller
        run: python -m pip install pyinstaller==5.13.2

      - name: Build EXE
        run: pyinstaller --noconfirm --clean --onefile --windowed --name DeepPharma deep_pharma.py

      - name: Bundle Windows runtime DLLs
        shell: pwsh
        run: |
          $root = "${env:ProgramFiles(x86)}\Windows Kits\10\Redist"
          $runtime = Get-ChildItem -Path $root -Filter "api-ms-win-crt-runtime-l1-1-0.dll" -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.DirectoryName -match '\\x86$' } |
            Select-Object -First 1
          if (-not $runtime) {
            throw "Windows runtime DLLs not found"
          }
          Copy-Item (Join-Path $runtime.DirectoryName "*.dll") -Destination "dist" -Force

      - name: Upload program
        uses: actions/upload-artifact@v4
        with:
          name: DeepPharma-Windows7
          path: dist/

