"""Start and manage the Telegram bot application."""

from config import token_bot, modules_dir
from telegram.error import NetworkError
from telegram.ext import Application
from Utils.logger import logger

import os
import sys
import signal
try:
  import termios
except ImportError:
  termios = None
import importlib
import logging
import asyncio
import time


# ========================================
# LOGGING CONFIGURATION
# ========================================

logging.getLogger("httpx").setLevel(logging.CRITICAL)
logging.getLogger("telegram").setLevel(logging.CRITICAL)


# ========================================
# PLUGIN LOADER
# ========================================

from plugin.Reload import reload_all_plugins


def Loader_plugins(application):
  """Load enabled plugins and log a summary of the results."""
  results = reload_all_plugins(application)

  logger.info(
    "Startup plugin selesai")
  logger.info(
    f"Berhasil: {len(results['success'])} | ")
  logger.info(
    f"Dilewati: {len(results['skipped'])} | ")
  logger.info(
    f"Gagal: {len(results['failed'])}"
  )

  return results


# ========================================
# CONNECTION STATUS
# ========================================

koneksi_terputus = False


async def error_handler(update, context):
  """Log polling network errors and unexpected application errors."""
  global koneksi_terputus

  if isinstance(context.error, NetworkError):
    if not koneksi_terputus:
      logger.warning(
        "Koneksi terputus, mencoba menghubungkan kembali..."
      )
      koneksi_terputus = True
  else:
    logger.error(
      f"Terjadi kesalahan pada bot: {context.error}"
    )


async def cek_koneksi(app):
  """Periodically check whether the bot can reach Telegram."""
  global koneksi_terputus

  try:
    while True:
      try:
        await app.bot.get_me()

        if koneksi_terputus:
          logger.info(
            "✅ Berhasil terkoneksi kembali!"
          )
          koneksi_terputus = False

      except Exception:
        if not koneksi_terputus:
          logger.warning(
            "⚠️ Koneksi terputus, mencoba menghubungkan kembali..."
          )
          koneksi_terputus = True

      await asyncio.sleep(10)

  except asyncio.CancelledError:
    raise


# ========================================
# MAIN APPLICATION
# ========================================

def run():
  """Build the application, load plugins, and start long polling."""
  if not token_bot:
    logger.critical("TELEGRAM_BOT_TOKEN is missing. Set it in the .env file.")
    return

  task_koneksi = None
  shutdown_started = False

  # --------------------------------------
  # SIGNAL HANDLER
  # --------------------------------------

  def on_shutdown_signal(signum, frame):
    nonlocal shutdown_started

    if not shutdown_started:
      shutdown_started = True
      logger.info(
        "⏳ Menerima Ctrl+C, menghentikan Bot..."
      )

    raise KeyboardInterrupt

  # --------------------------------------
  # APPLICATION CALLBACKS
  # --------------------------------------

  async def post_init(app):
    nonlocal task_koneksi

    task_koneksi = asyncio.create_task(
      cek_koneksi(app)
    )

  async def post_stop(app):
    nonlocal task_koneksi

    if task_koneksi and not task_koneksi.done():
      task_koneksi.cancel()

      try:
        await task_koneksi
      except asyncio.CancelledError:
        logger.info(
          "✅ Task koneksi berhasil dihentikan"
        )

  # --------------------------------------
  # CREATE APPLICATION
  # --------------------------------------

  try:
    app = (
      Application.builder()
      .token(token_bot)
      .post_init(post_init)
      .post_stop(post_stop)
      .build()
    )

  except Exception as e:
    logger.critical(
      f"Gagal membuat aplikasi. Periksa token/config: {e}"
    )
    return

  app.add_error_handler(error_handler)

  # --------------------------------------
  # LOAD PLUGINS
  # --------------------------------------

  print("\nRunning Bot\n")
  time.sleep(0.10)

  try:
    Loader_plugins(app)
  except Exception as e:
    logger.error(
      f"Terjadi masalah saat memuat plugin: {e}"
    )
    return

  # --------------------------------------
  # TERMINAL CONFIGURATION
  # --------------------------------------

  terminal_ready = sys.stdin.isatty() and termios is not None
  old_settings = None

  try:
    if terminal_ready:
      fd = sys.stdin.fileno()
      old_settings = termios.tcgetattr(fd)

      new_settings = termios.tcgetattr(fd)
      new_settings[3] &= ~termios.ECHO

      if hasattr(termios, "ECHOCTL"):
        new_settings[3] &= ~termios.ECHOCTL

      termios.tcsetattr(
        fd,
        termios.TCSANOW,
        new_settings
      )

    # ------------------------------------
    # START THE BOT
    # ------------------------------------

    old_signal = signal.signal(
      signal.SIGINT,
      on_shutdown_signal
    )

    try:
      app.run_polling(stop_signals=None)

    finally:
      signal.signal(
        signal.SIGINT,
        old_signal
      )

  except KeyboardInterrupt:
    pass

  except Exception as e:
    logger.error(
      f"Bot mengalami kesalahan: {e}"
    )

  finally:
    if terminal_ready and old_settings is not None:
      termios.tcsetattr(
        sys.stdin.fileno(),
        termios.TCSADRAIN,
        old_settings
      )


# ========================================
# SCRIPT ENTRY POINT
# ========================================

if __name__ == "__main__":
  run()