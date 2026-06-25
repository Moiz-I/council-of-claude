#!/usr/bin/env bash
set -euo pipefail

# Council of Claude Setup Script
# Creates installation directory, virtual environment, and installs dependencies

INSTALL_DIR="${HOME}/.council-of-claude"

echo "Setting up Council of Claude..."

# Create installation directory
mkdir -p "$INSTALL_DIR"
echo "Created $INSTALL_DIR"

# Create virtual environment
python3 -m venv "$INSTALL_DIR/.venv"
echo "Created virtual environment"

# Install dependencies
"$INSTALL_DIR/.venv/bin/pip" install --quiet httpx python-dotenv
echo "Installed dependencies (httpx, python-dotenv)"

echo ""
echo "Setup complete!"
echo ""
echo "Next steps:"
echo "1. Set your OpenRouter API key:"
echo "   export OPENROUTER_API_KEY='sk-or-v1-...'"
echo ""
echo "2. Verify setup:"
echo "   python3 -c 'import asyncio; from council import check_setup; print(asyncio.run(check_setup()))'"
echo ""
echo "3. Run your first deliberation:"
echo "   python3 scripts/council.py 'Your question here' --mode council"
