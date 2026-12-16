#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $(uname -sm) == "Darwin arm64" ]]
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements-desktop.txt
(cd frontend && npm ci && npm run build -- --outDir ../backend/app/static --emptyOutDir)
backend/.venv/bin/python -m PyInstaller --noconfirm --windowed --onedir \
  --name "AmpScope AI" --osx-bundle-identifier com.shibainuqaq.ampscopeai \
  --specpath build --paths "$PWD/backend" \
  --add-data "$PWD/backend/app/static:app/static" --add-data "$PWD/backend/seed_data:seed_data" \
  --hidden-import pyvisa.ctwrapper --hidden-import webview.platforms.cocoa --hidden-import python_multipart.multipart \
  --hidden-import uvicorn.lifespan.on --hidden-import uvicorn.loops.asyncio \
  --hidden-import uvicorn.protocols.http.h11_impl "$PWD/backend/launcher.py"
codesign --verify --deep --strict "dist/AmpScope AI.app"
ditto -c -k --keepParent "dist/AmpScope AI.app" dist/AmpScope-AI-macOS-arm64.zip
