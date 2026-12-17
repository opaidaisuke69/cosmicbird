#!/usr/bin/env bash
# One-command Buildozer APK builder for WSL2 Ubuntu / Linux
# Builds Cosmic Birds (Pygame + Pymunk) with ZERO changes to game code or graphics!
set -euo pipefail

echo "=== 1/4 Installing Buildozer & Android NDK system packages ==="
sudo apt-get update
sudo apt-get install -y \
  git zip unzip openjdk-17-jdk python3-pip python3-venv autoconf automake libtool pkg-config \
  zlib1g-dev libncursesw5-dev cmake libffi-dev libssl-dev \
  libsdl2-dev libsdl2-image-dev libsdl2-mixer-dev libsdl2-ttf-dev
sudo apt-get install -y libncurses5-dev libtinfo5 || sudo apt-get install -y libtinfo6 || true

echo "=== 2/4 Creating Buildozer venv & installing Buildozer (master) ==="
python3 -m venv "$HOME/.cosmic_buildozer_venv"
source "$HOME/.cosmic_buildozer_venv/bin/activate"
pip install --upgrade pip setuptools meson ninja "cython<3.1"
pip install --upgrade git+https://github.com/kivy/buildozer.git@master

echo "=== 3/4 Applying Buildozer -rc & Pygame 2.6.1 / Pymunk 6.11.1 patches ==="
python3 tools/patch_buildozer_env.py

echo "=== 4/4 Building Cosmic Birds APK (first run takes ~15-25 min) ==="
export BUILDOZER_WARN_ON_ROOT=0
export PATH="$HOME/.local/bin:$PATH"
yes | buildozer -v android debug

echo ""
echo "=== DONE! Finished APK is inside ./bin/ ==="
ls -lh bin/*.apk
