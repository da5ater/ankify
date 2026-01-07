#!/bin/bash
set -e

echo "🚀 Setting up Obsidian Anki Exporter (Ankify)..."

# 1. Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed."
    echo "   Please install Python 3.10 or higher."
    exit 1
fi

# 2. Create Virtual Environment
if [ ! -d ".venv" ]; then
    echo "📦 Creating virtual environment (.venv)..."
    python3 -m venv .venv
else
    echo "✅ Virtual environment found."
fi

# 3. Install Dependencies
echo "⬇️  Installing dependencies..."
source .venv/bin/activate
pip install --upgrade pip
pip install -e .

# 4. Install Playwright Browsers
echo "🌐 Installing Chromium for Playwright..."
python -m playwright install chromium

echo ""
echo "🎉 Setup complete!"
echo ""
echo "To start using the tool:"
echo "1. Activate the environment: source .venv/bin/activate"
echo "2. Initialize config:        obsidian-anki-exporter config --init"
echo "3. Launch browser:           obsidian-anki-exporter launch-browser"
echo "4. Export notes:             obsidian-anki-exporter export /path/to/notes"
echo ""
