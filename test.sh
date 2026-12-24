#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
py="${PYTHON:-$HOME/Library/Application Support/ChessLabVision/runtime/bin/python}"
for check in test*.cjs; do node "$check"; done
for check in testtarget.py testevents.py testclock.py tools/check_archive.py; do "$py" "$check"; done
if [[ "${1:-}" == "--vision" ]]; then
  for check in testbench.py testvision.py testcheck.py verifycheck.py verifybullet.py; do "$py" "$check"; done
fi
