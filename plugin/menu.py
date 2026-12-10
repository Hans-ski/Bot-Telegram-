"""Build a dynamic Telegram menu from the commands exposed by plugins."""

import sys
import functools
import importlib

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import CommandHandler, ContextTypes, CallbackQueryHandler
from Utils.logger import logger
from plugin.Reload import get_command, get_all_commands


# Keep this callback prefix separate from callbacks owned by other plugins
CALLBACK_PREFIX = "menu:"

# Number of buttons displayed in each row
KOLOM = 3


# ==========================================
# ADAPTER CLASSES
# ==========================================

class MessageAdapter:
  """Meniru telegram.Message untuk plugin yang dipanggil dari tombol."""

  def __init__(self, bot, chat, user, text):
    self.bot = bot
    self.chat = chat
    self.chat_id = chat.id
    self.from_user = user
    self.text = text
    self.message_id = None
    self.date = None

  async def reply_text(self, text, **kwargs):
    return await self.bot.send_message(
      chat_id=self.chat_id,
      text=text,
      **kwargs
    )

  async def reply_html(self, text, **kwargs):
    return await self.reply_text(
      text,
      parse_mode="HTML",
      **kwargs
    )

  async def reply_markdown(self, text, **kwargs):
    return await self.reply_text(
      text,
      parse_mode="Markdown",
      **kwargs
    )

  def __getattr__(self, name):
    # Forward reply_photo, reply_document, reply_sticker, and similar methods
    # Forward these calls to bot.send_photo, bot.send_document, and similar methods.
    if name.startswith("reply_"):
      sender = getattr(
        self.bot,
        "send_" + name[len("reply_"):],
        None
      )
      if sender is not None:
        return functools.partial(
          sender,
          chat_id=self.chat_id
        )

    raise AttributeError(
      f"'MessageAdapter' object has no attribute '{name}'"
    )


class UpdateAdapter:
  def __init__(self, update, context, text):
    self.effective_user = update.effective_user
    self.effective_chat = update.effective_chat
    self.message = MessageAdapter(
      context.bot,
      update.effective_chat,
      update.effective_user,
      text
    )
    # Many plugins use update.effective_message
    self.effective_message = self.message


# ==========================================
# GET THE ACTIVE PLUGIN MODULE
# ==========================================
# Reload.py loads plugins under the _telegram_plugin_<name> module name.
# Reuse that module so the latest /reload version is used,
# rather than an older module imported by import_module.

def get_module(plugin):

  module = sys.modules.get(
    f"_telegram_plugin_{plugin}"
  )

  if module is None:
    module = importlib.import_module(
      f"plugin.{plugin}"
    )

  return module


# ==========================================
# MAIN MENU
# ==========================================

async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):

  try:

    plugins = [
      p for p in get_command()
      if p != "menu"
    ]

    if not plugins:
      await update.message.reply_text(
        "Belum ada menu yang tersedia."
      )
      return

    buttons = [
      InlineKeyboardButton(
        p,
        callback_data=f"{CALLBACK_PREFIX}{p}"
      )
      for p in plugins
    ]

    keyboard = [
      buttons[i:i + KOLOM]
      for i in range(0, len(buttons), KOLOM)
    ]

    await update.message.reply_text(
      "Silakan pilih menu:",
      reply_markup=InlineKeyboardMarkup(keyboard)
    )

  except Exception as e:
    logger.exception(f"Error Plugin menu: {e}")


# ==========================================
# MENU BUTTON CALLBACK
# ==========================================

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):

  query = update.callback_query

  plugin = query.data[len(CALLBACK_PREFIX):]

  try:

    commands = get_all_commands()
    daftar = list(get_command())

    # get_command() returns command names (usually lowercase), while
    # get_all_commands() uses plugin filenames (for example, "Reload").
    # Match the names without case sensitivity.
    key = next(
      (k for k in commands if k.lower() == plugin.lower()),
      None
    )

    if key is None or not commands[key]:

      # Log the available command data to help identify the cause.
      logger.warning(
        f"Menu '{plugin}' tidak ditemukan | "
        f"get_command={daftar} | "
        f"get_all_commands={commands}"
      )

      await query.answer(
        f"Command untuk '{plugin}' tidak ditemukan.",
        show_alert=True
      )
      return

    module = get_module(key)
    fungsi = getattr(module, commands[key][0])

  except Exception as e:

    logger.exception(
      f"Gagal menyiapkan menu {plugin}: {e}"
    )

    await query.answer(
      "Plugin gagal dimuat.",
      show_alert=True
    )

    return

  await query.answer()

  # Try to remove the menu message; deletion may fail for old messages.
  try:
    await query.delete_message()
  except Exception as e:
    logger.debug(f"Gagal menghapus pesan menu: {e}")

  # A button callback has no original command text, so create "/plugin_name".
  adapter = UpdateAdapter(update, context, f"/{plugin}")

  # Callback queries may have context.args set to None; provide an empty list.
  if context.args is None:
    context.args = []

  try:
    await fungsi(adapter, context)
  except Exception as e:

    logger.exception(
      f"Error saat menjalankan menu {plugin}: {e}"
    )

    await adapter.message.reply_text(
      f"❌ Terjadi kesalahan pada menu {plugin}."
    )


# ==========================================
# REGISTER HANDLERS
# ==========================================

def register(application):

  application.add_handler(
    CommandHandler("menu", main_menu)
  )

  application.add_handler(
    CallbackQueryHandler(
      menu,
      pattern=f"^{CALLBACK_PREFIX}"
    )
  )
