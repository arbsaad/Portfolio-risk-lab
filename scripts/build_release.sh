#!/bin/bash
# Build the release files into dist/: the wheel, and a macOS zip holding the double-click
# launcher, the wheel and a read-me. Run from any folder: bash scripts/build_release.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python3}"
VERSION="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' src/portfolio_risk/__init__.py)"
NAME="Portfolio-Risk-Lab-$VERSION-mac"

rm -rf dist build
"$PYTHON" -m pip wheel . --no-deps --quiet --wheel-dir dist
mkdir "dist/$NAME"
cp "packaging/mac/Portfolio Risk Lab.command" "packaging/mac/Read me first.txt" \
  "dist/portfolio_risk_lab-$VERSION-py3-none-any.whl" "dist/$NAME/"
(cd dist && zip -qry "$NAME.zip" "$NAME")  # zip keeps the launcher's executable bit
rm -rf "dist/$NAME" build
ls -l dist
