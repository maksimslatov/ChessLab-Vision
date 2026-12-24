#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .build
work=$(mktemp -d .build/build.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
app="$work/ChessLab Vision.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp src/macos/Info.plist "$app/Contents/"
swiftc -target arm64-apple-macos15.2 src/macos/*.swift -o "$app/Contents/MacOS/Lab"
cp -R licenses assets/ChessLab.icns src/python/benchpieces "$app/Contents/Resources/"
cp src/ui/*.html src/ui/*.js src/python/*.py vendor/chess.js THIRD_PARTY.md README.md "$app/Contents/Resources/"
sed -i "" "s|../../vendor/chess.js|chess.js|" "$app/Contents/Resources/index.html"
if [[ "${LOCAL_SIGN:-0}" == 1 ]]; then
  bash scripts/sign-local.sh "$app"
else
  codesign --force --sign - "$app"
fi
codesign --verify --strict "$app"
if [ -d .build/Panel ]; then mv .build/Panel "$work/old"; fi
mv "$app" .build/Panel
