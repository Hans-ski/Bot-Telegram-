#!/usr/bin/env bash
set -e

# Create an isolated Python environment and install project dependencies.
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is required. Install Python 3.10 or newer first."
  exit 1
fi

python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env. Add your Telegram bot token before starting the bot."
fi

echo "Installation completed. Run: source .venv/bin/activate && python app.py"
