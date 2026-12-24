#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .build
work=$(mktemp -d .build/build.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
app="$work/ChessLab Vision.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp Info.plist "$app/Contents/"
swiftc -target arm64-apple-macos15.2 main.swift Capture.swift Autoplay.swift Sharing.swift Clock.swift EloCenter.swift -o "$app/Contents/MacOS/Lab"
cp -R licenses assets/ChessLab.icns benchpieces "$app/Contents/Resources/"
cp index.html panel.js elo.html elo.js benchrun.py benchstats.py screenbench.py vision.py chess.js THIRD_PARTY.md README.md "$app/Contents/Resources/"
if [[ "${LOCAL_SIGN:-0}" == 1 ]]; then
  bash sign-local.sh "$app"
else
  codesign --force --sign - "$app"
fi
codesign --verify --strict "$app"
if [ -d .build/Panel ]; then mv .build/Panel "$work/old"; fi
mv "$app" .build/Panel
