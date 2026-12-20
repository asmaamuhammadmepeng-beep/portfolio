#!/usr/bin/env bash
# Builds dist/AH-Coil-linux-x64.tar.gz (a self-contained folder with the "AH Coil" executable).
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt pyinstaller
python tools/make_icons.py
pyinstaller --noconfirm --clean installer/ah_coil.spec
cp installer/ah-coil.desktop "dist/AH Coil/"
cp ah_coil/assets/logo-256.png "dist/AH Coil/ah-coil.png"
tar -C dist -czf dist/AH-Coil-linux-x64.tar.gz "AH Coil"
echo "Built dist/AH-Coil-linux-x64.tar.gz"
