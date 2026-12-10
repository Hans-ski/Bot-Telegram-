"""Handle the bot start command and send its current welcome response."""

from telegram.ext import CommandHandler, ContextTypes
from Utils.logger import logger
from telegram import Update
import os

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
  """Handle the /start command and send the current welcome message."""
  try:
    user = update.effective_user
    pesan = update.message.text
    if user.id:
      await update.message.reply_text("Maaf Anda belum terdaftar. Silakan Ketik /register untuk Register")
      
      logger.debug(f"Respon User : {user.username} | id : {user.id} | message : {pesan}")
      
    else:
      await update.message.reply_text("Silakan ketik /menu untuk menampilkan menu")
      logger.debug(f"Respon User : {user.username} | id : {user.id} | message : {pesan}")
  except Exception as e:
    logger.exception(f"start.py Terjadi masalah ({e})")

def register(application):
  """Register the /start command handler."""
  application.add_handler(CommandHandler("start", start))
