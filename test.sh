#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
py="${PYTHON:-$HOME/Library/Application Support/ChessLabVision/runtime/bin/python}"
export PYTHONPATH="$PWD/src/python${PYTHONPATH:+:$PYTHONPATH}"
for check in tests/ui/test*.cjs; do node "$check"; done
for check in tests/macos/{testtarget,testevents,testclock}.py scripts/check_archive.py; do "$py" "$check"; done
if [[ "${1:-}" == "--vision" ]]; then
  for check in tests/python/test*.py tests/macos/{testlanguage,verifycheck,verifybullet}.py; do "$py" "$check"; done
fi
