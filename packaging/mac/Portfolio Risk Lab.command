#!/bin/bash
# Portfolio Risk Lab for macOS. Double-click this file to start the app.
# The first run installs it into ~/Library/Application Support/Portfolio Risk Lab (needs the
# internet and takes a minute or two); later runs start straight away. To stop the app, close
# this window or press Ctrl+C.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
APP_HOME="$HOME/Library/Application Support/Portfolio Risk Lab"
VENV="$APP_HOME/venv"
STAMP="$APP_HOME/installed.txt"

fail() {
  echo
  echo "$1"
  echo
  read -r -p "Press Return to close this window. " _ || true
  exit 1
}

# A double-clicked script does not read the shell profile, so look in the usual places too.
# /usr/bin/python3 is skipped: it is Apple's older Python and may ask to install developer tools.
find_python() {
  local candidate path
  for candidate in \
    /Library/Frameworks/Python.framework/Versions/3.1{5,4,3,2}/bin/python3 \
    /opt/homebrew/bin/python3.1{5,4,3,2} /opt/homebrew/bin/python3 \
    /usr/local/bin/python3.1{5,4,3,2} /usr/local/bin/python3 \
    python3.15 python3.14 python3.13 python3.12 python3; do
    path="$(command -v "$candidate" 2>/dev/null)" || continue
    [ "$path" = /usr/bin/python3 ] && continue
    if "$path" -c 'import sys; sys.exit(sys.version_info < (3, 12))' 2>/dev/null; then
      echo "$path"
      return 0
    fi
  done
  return 1
}

WHEEL="$(ls "$HERE"/portfolio_risk_lab-*-py3-none-any.whl 2>/dev/null | head -n 1 || true)"
[ -n "$WHEEL" ] || fail "The file portfolio_risk_lab-...whl is missing. Keep it in the same folder as this launcher."

if [ ! -x "$VENV/bin/portfolio-risk-lab" ] || [ "$(cat "$STAMP" 2>/dev/null)" != "$(basename "$WHEEL")" ]; then
  PYTHON="$(find_python)" || fail "Portfolio Risk Lab needs Python 3.12 or newer. Install it from https://www.python.org/downloads/macos/ and double-click this file again."
  echo "Setting up Portfolio Risk Lab with $("$PYTHON" --version). This happens once and takes a minute or two..."
  mkdir -p "$APP_HOME"
  rm -rf "$VENV"
  "$PYTHON" -m venv "$VENV" || fail "Could not create the app's Python environment."
  "$VENV/bin/python" -m pip install --quiet --disable-pip-version-check "${WHEEL}[app,data]" \
    || fail "The install failed; the messages above say why. Check the internet connection and try again."
  basename "$WHEEL" > "$STAMP"
  echo "Done."
fi

echo "Starting Portfolio Risk Lab. It opens in your browser; keep this window open while you use it."
exec "$VENV/bin/portfolio-risk-lab"
