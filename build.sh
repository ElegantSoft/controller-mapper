#!/bin/zsh
# Rebuild icon, .app, and .dmg installer. Pass --install to also copy into /Applications.
set -e
cd "$(dirname "$0")"
[ -d .venv ] || { python3 -m venv .venv; }
.venv/bin/pip install -q pygame-ce pynput pyinstaller
SDL_VIDEODRIVER=dummy .venv/bin/python assets/make_icon.py
.venv/bin/pyinstaller --noconfirm --windowed --name "Controller Mapper" \
  --icon assets/icon.icns --osx-bundle-identifier com.local.controllermapper \
  --collect-submodules pynput --hidden-import pygame._sdl2.controller \
  --add-data "assets/icon.png:assets" mapper.py
STAGE=$(mktemp -d)
cp -R "dist/Controller Mapper.app" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
hdiutil create -volname "Controller Mapper" -srcfolder "$STAGE" -ov -format UDZO "Controller Mapper.dmg"
rm -rf "$STAGE"
if [[ "$1" == "--install" ]]; then
  pkill -f "Controller Mapper.app" || true
  rm -rf "/Applications/Controller Mapper.app"
  ditto "dist/Controller Mapper.app" "/Applications/Controller Mapper.app"
  echo "Installed to /Applications"
fi
