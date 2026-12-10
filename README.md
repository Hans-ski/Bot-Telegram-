# Telegram Veoriy (Beta)

A modular Telegram bot built with Python and `python-telegram-bot`. Features are separated into plugins, so handlers can be enabled, disabled, and reloaded without editing the main application file.

## Features

- Plugin-based command registration.
- Runtime plugin loading and `/reload` support.
- Dynamic `/menu` generated from registered plugin commands.
- User registration records stored as JSON files in `Data/User/`.
- Console logging with colored levels and plain-text logging in `bot.log`.
- Periodic Telegram connectivity checks.

## Requirements

- Python 3.10 or newer.
- A Telegram bot token created through [@BotFather](https://t.me/BotFather).
- Internet access while installing dependencies and while the bot is running.

## Installation

### Linux, macOS, or Termux

1. Extract the project archive and open the project directory.
2. Run the setup script:

   ```bash
   bash setup.sh
   ```

3. Open `.env` and set your token:

   ```env
   TELEGRAM_BOT_TOKEN=put_your_bot_token_here
   ```

4. Activate the environment and start the bot:

   ```bash
   source .venv/bin/activate
   python app.py
   ```

   On Termux, install Python first if needed with `pkg install python`, then run `bash setup.sh`.

### Windows

1. Extract the archive and open the project folder in Command Prompt.
2. Run `setup.bat`.
3. Edit `.env` and set `TELEGRAM_BOT_TOKEN`.
4. Activate and start:

   ```bat
   .venv\Scripts\activate
   python app.py
   ```

### Manual installation

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

On Windows, activate with `.venv\Scripts\activate` and copy `.env.example` to `.env` manually if it was not created by `setup.bat`.

## Project structure

```text
Telegram-Veoriy/
├── app.py                       # Application entry point and polling lifecycle
├── config.py                    # Environment-based configuration
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variable template
├── setup.sh                     # Linux/macOS/Termux installer
├── setup.bat                    # Windows installer
├── Utils/
│   └── logger.py                # Console and file logging configuration
├── core/
│   └── register.py              # JSON user registration storage
├── plugin/
│   ├── Reload.py                # Plugin discovery, loading, and reloading
│   ├── menu.py                  # Dynamic command menu
│   ├── start.py                 # /start command
│   ├── register.py              # /register command
│   └── Pinterest.py             # Example feature panel
└── Data/
    ├── Plugins_Data/
    │   └── plugins.json         # Plugin enable/disable state
    └── User/                    # Per-user JSON records
```

## Plugin development

Every plugin must be a Python file inside `plugin/` and expose a synchronous `register(application)` function. The argument is a `PluginProxy` during plugin loading; register Telegram handlers through it.

```python
from telegram.ext import CommandHandler

async def hello(update, context):
  """Send a greeting to the user."""
  await update.effective_message.reply_text("Hello!")

def register(application):
  """Attach this plugin's handlers to the application."""
  application.add_handler(CommandHandler("hello", hello))
```

After creating or changing a plugin, use `/reload` to reload plugins. The current reload command does not enforce the `ADMIN_IDS` setting, so restrict bot access appropriately before deploying it in a public group. Plugin code runs inside the bot process and should be treated as trusted code.

## Plugin configuration

`Data/Plugins_Data/plugins.json` is maintained by the plugin loader. It records whether a plugin is enabled. A plugin must contain a top-level `def register(application):` function to be recognized as loadable.

## Logging

- Terminal output uses colored log levels.
- `bot.log` stores plain-text logs without ANSI color codes.
- The `httpx` and `telegram` library loggers are reduced to `CRITICAL` in `app.py`.

## Data and security notes

- Keep `.env` private. Never publish your Telegram bot token.
- User registration files are stored in `Data/User/`.
- Back up `Data/` before changing or reinstalling the project.
- Do not upload real user data when sharing the source code.

## Current beta limitations

- The Pinterest panel actions are placeholders; they currently send status messages rather than downloading or generating content.
- The `/start` handler currently sends the registration prompt based on its existing condition; registration-state validation should be implemented before treating it as an access-control mechanism.
- The configured admin ID set in `plugin/Reload.py` is not currently used to authorize `/reload`.

## License

No license file is included. Add a license before redistributing this project.
