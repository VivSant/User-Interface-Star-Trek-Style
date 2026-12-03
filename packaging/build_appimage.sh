#!/usr/bin/env bash
# Build the LCARS AppImage: PyInstaller bundle -> AppDir -> appimagetool.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

ARCH=x86_64
VERSION="$(python -c "import tomllib;print(tomllib.load(open('pyproject.toml','rb'))['project']['version'])")"
BUILD="$ROOT/build/appimage"
APPDIR="$BUILD/LCARS.AppDir"

rm -rf "$BUILD" "$ROOT/dist/lcars"

# 1) Freeze the app. --collect-data ships assets/sounds/*.wav with the package.
pyinstaller --noconfirm --clean \
  --name lcars \
  --paths "$ROOT/src" \
  --collect-data lcars_gui_app \
  --distpath "$ROOT/dist" \
  --workpath "$BUILD/pyinstaller" \
  --specpath "$BUILD" \
  "$ROOT/packaging/lcars_launcher.py"

# 2) Lay out the AppDir.
mkdir -p "$APPDIR/usr/bin"
cp -a "$ROOT/dist/lcars/." "$APPDIR/usr/bin/"
cp "$ROOT/packaging/appimage/lcars.desktop" "$APPDIR/"
cp "$ROOT/packaging/appimage/lcars.png" "$APPDIR/"
install -m 755 "$ROOT/packaging/appimage/AppRun" "$APPDIR/AppRun"

# 3) Pack it.
ARCH=$ARCH appimagetool "$APPDIR" "$ROOT/dist/LCARS-$VERSION-$ARCH.AppImage"
echo "Built dist/LCARS-$VERSION-$ARCH.AppImage"
