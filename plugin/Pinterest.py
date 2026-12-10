"""Provide an example inline panel for placeholder Pinterest features."""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import CallbackQueryHandler, CommandHandler


async def panel(update, context):
  """Display the Pinterest feature selection panel."""
  keyboard = [
    [InlineKeyboardButton("Download", callback_data="download")],
    [InlineKeyboardButton("Informasi", callback_data="info")],
    [InlineKeyboardButton("Generate QR", callback_data="qr")],
    [InlineKeyboardButton("Submit", callback_data="submit")]
  ]

  await update.message.reply_text(
    "Pilih satu fitur:",
    reply_markup=InlineKeyboardMarkup(keyboard)
  )


async def pilih(update, context):
  """Store the selected option and handle the submit action."""
  query = update.callback_query
  await query.answer()

  if query.data == "submit":
    pilihan = context.user_data.get("pilihan")

    if not pilihan:
      await query.answer("Pilih opsi terlebih dahulu!", show_alert=True)
      return

    await jalankan_fitur(query, pilihan)
    return

  context.user_data["pilihan"] = query.data

  await query.edit_message_text(
    f"Pilihan: {query.data}\n\nTekan Submit untuk menjalankan."
  )


async def jalankan_fitur(query, pilihan):
  """Run the selected placeholder feature and update the panel message."""
  fitur = {
    "download": "Fitur Download dijalankan!",
    "info": "Fitur Informasi dijalankan!",
    "qr": "Fitur QR dijalankan!"
  }

  await query.edit_message_text(fitur[pilihan])


def register(application):
  """Register this plugin's command and callback handlers."""
  application.add_handler(CommandHandler("panel", panel))
  application.add_handler(CallbackQueryHandler(pilih))