#!/bin/bash
# Folio — Setup Script
# Installs system dependencies and creates Python virtual environment

set -e

echo "=== Folio Setup ==="
echo ""

# 1. Install system dependencies
echo "[1/3] Installing system dependencies..."
sudo apt install -y \
    python3-full \
    python3-venv \
    python3-gi \
    python3-gi-cairo \
    gir1.2-gtk-4.0 \
    gir1.2-gtksource-5 \
    gir1.2-webkit2-4.1 \
    gir1.2-poppler-0.18

# 2. Create virtual environment
echo ""
echo "[2/3] Creating Python virtual environment..."
cd "$(dirname "$0")"
python3 -m venv --system-site-packages venv

# 3. Install pip dependencies
echo ""
echo "[3/3] Installing Python packages into venv..."
./venv/bin/pip install --upgrade pip
./venv/bin/pip install markdown python-docx

echo ""
echo "=== Setup complete! ==="
echo "Run: bash run.sh"
