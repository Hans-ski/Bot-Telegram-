"""Expose the Telegram command used to register a user locally."""

from telegram.ext import CommandHandler, ContextTypes
from Utils.logger import logger
from telegram import Update

from core.register import register_proses


async def register_Command(update: Update, context: ContextTypes.DEFAULT_TYPE):
  """Register the Telegram user and report the registration result."""
  try:
    user = update.effective_user

    Id = user.id
    username = user.username or user.first_name
    hasil, data = register_proses(Id, username)
    logger.debug(f"User : {username}, register")
    if hasil:
      await update.message.reply_text(
        f"Registrasi berhasil!\n"
        f"ID: {Id}\n"
        f"Username: {username}"
      )
      logger.info(f"Registrasi berhasil! ID: {Id} Username: {username}")
    else:
      await update.message.reply_text(
        "Anda sudah pernah register. Jika anda ingin unregister data anda akan hilang permanen"
      )

  except Exception as e:
    logger.exception(
      f"Register.py Terjadi masalah ({e})"
    )


def register(application):
  """Register the /register command handler."""
  application.add_handler(
    CommandHandler("register", register_Command)
  )