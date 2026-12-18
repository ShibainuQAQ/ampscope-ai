#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $(uname -sm) == 'Linux x86_64' ]]
root=$PWD
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
app="$work/AppDir"
mkdir -p "$app" dist
(cd frontend && npm ci && npm run build -- --outDir ../backend/app/static --emptyOutDir)
python -m PyInstaller --noconfirm --onedir --name ampscope-ai \
  --workpath "$work/build" --specpath "$work" --distpath "$app/opt" \
  --paths "$root/backend" --add-data "$root/backend/app/static:app/static" \
  --add-data "$root/backend/seed_data:seed_data" --exclude-module gi --hidden-import optparse --hidden-import gettext \
  --hidden-import pyvisa.ctwrapper --hidden-import webview.platforms.gtk \
  --hidden-import keyring.backends.SecretService --collect-all webview \
  --hidden-import python_multipart.multipart --hidden-import uvicorn.lifespan.on \
  --hidden-import uvicorn.loops.asyncio --hidden-import uvicorn.protocols.http.h11_impl \
  "$root/backend/launcher.py"
cat > "$app/ampscope-ai.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=AmpScope AI
Exec=ampscope-ai
Icon=ampscope-ai
Categories=Science;Education;
Terminal=false
DESKTOP
cp frontend/public/ampscope-logo.png "$app/ampscope-ai.png"
cat > "$app/AppRun" <<'RUN'
#!/bin/sh
exec "$(dirname "$(readlink -f "$0")")/opt/ampscope-ai/ampscope-ai" "$@"
RUN
chmod +x "$app/AppRun"
ARCH=x86_64 appimagetool --no-appstream "$app" "$root/AmpScope-AI-Linux-x86_64.AppImage"
pkg="$work/pkg"
mkdir -p "$pkg/DEBIAN" "$pkg/usr/bin" "$pkg/usr/share/applications" "$pkg/usr/share/pixmaps"
mv "$app/opt" "$pkg/"
ln -s /opt/ampscope-ai/ampscope-ai "$pkg/usr/bin/ampscope-ai"
cp "$app/ampscope-ai.desktop" "$pkg/usr/share/applications/"
cp "$app/ampscope-ai.png" "$pkg/usr/share/pixmaps/"
cat > "$pkg/DEBIAN/control" <<'CONTROL'
Package: ampscope-ai
Version: 1.3.0
Architecture: amd64
Maintainer: AmpScope AI <ShibainuQAQ@users.noreply.github.com>
Depends: python3-gi, python3-gi-cairo, python3 (>= 3.12), python3 (<< 3.13), gir1.2-gtk-3.0, gir1.2-webkit2-4.1, libc6 (>= 2.39)
Description: AmpScope AI desktop waveform analysis and oscilloscope
CONTROL
dpkg-deb --root-owner-group --build "$pkg" "$root/AmpScope-AI-Linux-amd64.deb"
