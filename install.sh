#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[[ "$(uname -m)" == arm64 ]] || { echo "Run natively on Apple silicon." >&2; exit 1; }
xcrun --find swiftc >/dev/null || { echo "Install Xcode Command Line Tools with xcode-select --install"; exit 1; }
support="$HOME/Library/Application Support/ChessLabVision"
runtime="$support/runtime"
app="$HOME/Applications/ChessLab Vision.app"
id=io.github.maksimslatov.ChessLabVision
if [[ -e "$app" && "$(plutil -extract CFBundleIdentifier raw "$app/Contents/Info.plist" 2>/dev/null || true)" != "$id" ]]; then
  echo "Another app already exists at $app. Installation stopped." >&2
  exit 1
fi
if pgrep -f "^$app/Contents/MacOS/Lab( |$)" >/dev/null || launchctl list | grep -F "$id.run" >/dev/null; then
  echo "Pause any tournaments and close ChessLab Vision before updating."
  exit 1
fi
mkdir -p "$support" "$HOME/Applications"
need=()
command -v python3.11 >/dev/null || need+=(python@3.11)
if ! openssl version 2>/dev/null | grep -Eq '^OpenSSL [34]'; then need+=(openssl@3); fi
if [[ ! -x "$support/stockfish" && ! -x "$HOME/Library/Application Support/org.encroissant.app/engines/stockfish/stockfish-macos-universal" && ! -x /opt/homebrew/bin/stockfish ]]; then
  need+=(stockfish)
fi
if (( ${#need[@]} )); then
  command -v brew >/dev/null || { echo "Install Homebrew or provide ${need[*]}"; exit 1; }
  brew install "${need[@]}"
  if [[ " ${need[*]} " == *" openssl@3 "* ]]; then export PATH="$(brew --prefix openssl@3)/bin:$PATH"; fi
fi
python3.11 -m venv "$runtime"
"$runtime/bin/python" -m pip install --disable-pip-version-check --only-binary=mlx,mlx-metal,numpy,pillow -r src/python/requirements.txt
"$runtime/bin/python" -c 'import chess,mlx.core,numpy,PIL'
LOCAL_SIGN=1 bash build.sh
stage="$(mktemp -d "$HOME/Applications/.ChessLab.XXXXXXXX")"
ditto .build/Panel "$stage/ChessLab Vision.app"
codesign --verify --deep --strict "$stage/ChessLab Vision.app"
if [[ -e "$app" ]]; then mv "$app" "$stage/previous.app"; fi
if ! mv "$stage/ChessLab Vision.app" "$app"; then
  if [[ -d "$stage/previous.app" ]]; then mv "$stage/previous.app" "$app"; fi
  exit 1
fi
if [[ -d "$stage/previous.app" ]]; then mv "$stage/previous.app" ".build/previous-$(date +%s).app"; fi
rmdir "$stage"
echo "Installed $app"
if [[ ! -f "$support/chessq-lite-v4.safetensors" && ! -f /Applications/en-croissant.app/Contents/Resources/vision/chessq-lite-v4.safetensors ]]; then
  echo "Board recognition needs ChessQ Lite v4. See README.md. Engine benchmarks can run without it."
fi
