"""Discover, load, disable, and reload Telegram bot plugins."""


import os
import sys
import json
import ast
import html
import inspect
import importlib.util
from pathlib import Path

from telegram.constants import ParseMode
from telegram.ext import CommandHandler
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from Utils.logger import logger
from config import modules_dir


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
MODULES_DIR = os.path.abspath(modules_dir)

PLUGIN_CONFIG = str(
  BASE_DIR / "Data" / "Plugins_Data" / "plugins.json"
)

ADMIN_IDS = {
  123456789
}

PLUGIN_REGISTRY = {}


# ==========================================
# APPLICATION PROXY
# ==========================================

class PluginProxy:

  def __init__(self, application):
    self.application = application
    self.handlers = []
    self.error_handlers = []

  def add_handler(self, handler, group=0):
    self.handlers.append((handler, group))

  def add_handlers(self, handlers, group=0):
    if isinstance(handlers, dict):
      for group_id, items in handlers.items():
        for handler in items:
          self.handlers.append((handler, group_id))
    else:
      for handler in handlers:
        self.handlers.append((handler, group))

  def add_error_handler(self, callback, block=True):
    self.error_handlers.append((callback, block))

  def __getattr__(self, name):
    return getattr(self.application, name)


# ==========================================
# EXTRACT COMMANDS FROM HANDLERS
# ==========================================

def get_plugin_commands(handlers):

  commands = []

  for handler, group in handlers:

    if isinstance(handler, CommandHandler):
      commands.extend(handler.commands)

  return sorted(set(commands))


# ==========================================
# COLLECT ALL PLUGIN COMMANDS
# ==========================================

def get_all_commands():
  result = {}

  for plugin_name, data in PLUGIN_REGISTRY.items():
    functions = []

    for handler, group in data["handlers"]:
      if isinstance(handler, CommandHandler):
        callback = handler.callback

        name = getattr(callback, "__name__", None)

        if name:
          functions.append(name)

    result[plugin_name] = functions

  return result


# ==========================================
# COLLECT ALL COMMAND NAMES
# ==========================================

def get_command():

  commands = []

  for data in PLUGIN_REGISTRY.values():

    commands.extend(
      data.get("commands", [])
    )

  return sorted(set(commands))


# ==========================================
# READ PLUGIN CONFIGURATION
# ==========================================

def get_plugin_config():

  os.makedirs(MODULES_DIR, exist_ok=True)

  if not os.path.isfile(PLUGIN_CONFIG):
    save_plugin_config({})

  try:

    with open(PLUGIN_CONFIG, "r", encoding="utf-8") as f:
      config = json.load(f)

    if not isinstance(config, dict):
      raise ValueError(
        "Format plugins.json harus dictionary"
      )

    return config

  except (json.JSONDecodeError, ValueError) as e:

    logger.error(
      f"plugins.json rusak, dicadangkan ke .bak: {e}"
    )

    os.replace(
      PLUGIN_CONFIG,
      PLUGIN_CONFIG + ".bak"
    )

    return {}

  except OSError as e:

    logger.error(
      f"Gagal membaca konfigurasi plugin: {e}"
    )

    raise


# ==========================================
# SAVE PLUGIN CONFIGURATION
# ==========================================

def save_plugin_config(config):

  os.makedirs(MODULES_DIR, exist_ok=True)

  os.makedirs(
    os.path.dirname(PLUGIN_CONFIG),
    exist_ok=True
  )

  temp_file = PLUGIN_CONFIG + ".tmp"

  with open(temp_file, "w", encoding="utf-8") as f:

    json.dump(
      config,
      f,
      indent=2
    )

  os.replace(temp_file, PLUGIN_CONFIG)


# ==========================================
# DETECT THE REGISTER FUNCTION
# ==========================================

def has_register(file_path):

  with open(file_path, "r", encoding="utf-8") as f:
    source = f.read()

  if not source.strip():
    return False

  tree = ast.parse(source, filename=file_path)

  for node in tree.body:

    if (
      isinstance(node, ast.AsyncFunctionDef)
      and node.name == "register"
    ):

      raise TypeError(
        "register() harus def biasa, bukan async def"
      )

    if (
      isinstance(node, ast.FunctionDef)
      and node.name == "register"
    ):

      return True

  return False


# ==========================================
# REMOVE PREVIOUS HANDLERS
# ==========================================

def remove_plugin_handlers(application, plugin_name):

  registry = PLUGIN_REGISTRY.pop(
    plugin_name,
    None
  )

  if not registry:
    return

  for handler, group in registry["handlers"]:

    application.remove_handler(
      handler,
      group
    )

  for callback, block in registry["errors"]:

    application.remove_error_handler(callback)

  logger.info(
    f"Handler plugin {plugin_name} dihapus"
  )


# ==========================================
# DISABLE A PLUGIN
# ==========================================

def disable_plugin(application, plugin_name):

  remove_plugin_handlers(
    application,
    plugin_name
  )

  module_name = f"_telegram_plugin_{plugin_name}"

  sys.modules.pop(module_name, None)

  logger.info(
    f"Plugin {plugin_name} dinonaktifkan"
  )


# ==========================================
# LOAD A PLUGIN
# ==========================================

def load_plugin(application, plugin_name):

  file_path = os.path.join(
    MODULES_DIR,
    f"{plugin_name}.py"
  )

  if not os.path.isfile(file_path):
    raise FileNotFoundError(file_path)

  module_name = f"_telegram_plugin_{plugin_name}"

  is_self = (
    plugin_name == os.path.splitext(
      os.path.basename(__file__)
    )[0]
  )

  old_module = sys.modules.get(module_name)

  try:

    if is_self:

      module = sys.modules[__name__]

    else:

      spec = importlib.util.spec_from_file_location(
        module_name,
        file_path
      )

      if spec is None or spec.loader is None:
        raise ImportError(
          f"Gagal membaca plugin {plugin_name}"
        )

      module = importlib.util.module_from_spec(spec)
      sys.modules[module_name] = module

      spec.loader.exec_module(module)

    register = getattr(
      module,
      "register",
      None
    )

    if not callable(register):
      raise AttributeError(
        f"Plugin {plugin_name} tidak memiliki register()"
      )

    if inspect.iscoroutinefunction(register):
      raise TypeError(
        f"register() plugin {plugin_name} tidak boleh async"
      )

    proxy = PluginProxy(application)

    register(proxy)

    added_handlers = []
    added_errors = []

    try:

      for handler, group in proxy.handlers:

        application.add_handler(
          handler,
          group
        )

        added_handlers.append(
          (handler, group)
        )

      for callback, block in proxy.error_handlers:

        application.add_error_handler(
          callback,
          block
        )

        added_errors.append(
          (callback, block)
        )

    except Exception:

      for handler, group in added_handlers:

        application.remove_handler(
          handler,
          group
        )

      for callback, block in added_errors:

        application.remove_error_handler(callback)

      raise

    # Collect commands before saving the registry
    plugin_commands = get_plugin_commands(
      proxy.handlers
    )

    # Remove old handlers after the new handlers have been installed
    remove_plugin_handlers(
      application,
      plugin_name
    )

    # Store the plugin handlers and commands
    PLUGIN_REGISTRY[plugin_name] = {
      "handlers": proxy.handlers,
      "errors": proxy.error_handlers,
      "commands": plugin_commands
    }

    logger.info(
      f"Command plugin {plugin_name}: {plugin_commands}"
    )

    return True

  except Exception:

    if not is_self:

      if old_module is not None:
        sys.modules[module_name] = old_module

      else:
        sys.modules.pop(module_name, None)

    raise


# ==========================================
# RELOAD ALL PLUGINS
# ==========================================

def reload_all_plugins(application):

  results = {
    "success": [],
    "skipped": [],
    "failed": []
  }

  if not os.path.isdir(MODULES_DIR):
    raise FileNotFoundError(MODULES_DIR)

  plugin_config = get_plugin_config()

  files = sorted(os.listdir(MODULES_DIR))

  detected = {}
  invalid = set()

  # DETECT AVAILABLE PLUGINS

  for file in files:

    if not file.endswith(".py"):
      continue

    if file.startswith("_"):
      continue

    plugin_name = file[:-3]

    file_path = os.path.join(
      MODULES_DIR,
      file
    )

    try:

      active = has_register(file_path)

      detected[plugin_name] = active

      if active:

        logger.info(
          f"Plugin {plugin_name} terdeteksi aktif"
        )

      else:

        logger.info(
          f"Plugin {plugin_name} kosong / tanpa register(), dinonaktifkan"
        )

    except Exception as error:

      invalid.add(plugin_name)

      results["failed"].append(
        f"{plugin_name} ({type(error).__name__})"
      )

      logger.exception(
        f"Gagal memeriksa plugin {plugin_name}: {error}"
      )

  # REMOVE CONFIGURATION FOR MISSING PLUGINS

  for plugin_name in list(plugin_config):

    if plugin_name not in detected and plugin_name not in invalid:

      plugin_config.pop(plugin_name, None)

      disable_plugin(
        application,
        plugin_name
      )

  # PROCESS DETECTED PLUGINS

  for plugin_name, enabled in detected.items():

    if not enabled:

      try:

        disable_plugin(
          application,
          plugin_name
        )

        plugin_config[plugin_name] = False

        results["skipped"].append(plugin_name)

      except Exception as error:

        results["failed"].append(
          f"{plugin_name} ({type(error).__name__})"
        )

        logger.exception(
          f"Gagal menonaktifkan plugin {plugin_name}: {error}"
        )

      continue

    try:

      is_new = plugin_name not in PLUGIN_REGISTRY

      load_plugin(
        application,
        plugin_name
      )

      status = (
        "ditambahkan"
        if is_new
        else "diperbarui"
      )

      plugin_config[plugin_name] = True

      results["success"].append(
        f"{plugin_name} ({status})"
      )

      logger.info(
        f"Plugin {plugin_name} berhasil {status}"
      )

    except Exception as error:

      results["failed"].append(
        f"{plugin_name} ({type(error).__name__}: {error})"
      )

      logger.exception(
        f"Gagal memuat plugin {plugin_name}: {error}"
      )

  save_plugin_config(plugin_config)

  return results


# ==========================================
# FORMAT THE RELOAD REPORT
# ==========================================

def _section(title, items):

  if not items:
    return []

  return [
    "",
    f"<b>{title}</b>",
    *[
      f"• {html.escape(str(name))}"
      for name in items
    ]
  ]


# ==========================================
# RELOAD COMMAND
# ==========================================

async def reload_plugins(update, context):

  user = update.effective_user

  if user is None:

    await update.effective_message.reply_text(
      "⛔ Kamu tidak memiliki akses."
    )

    return

  logger.info(
    f"User {user.first_name} ({user.id}) mereload plugin"
  )

  try:

    results = reload_all_plugins(
      context.application
    )

  except Exception as error:

    logger.exception(
      f"Reload gagal total: {error}"
    )

    await update.effective_message.reply_text(
      f"❌ Reload gagal: {html.escape(str(error))}",
      parse_mode=ParseMode.HTML
    )

    return

  success = results["success"]
  skipped = results["skipped"]
  failed = results["failed"]

  message = [
    "🔄 <b>PLUGIN RELOAD REPORT</b>",
    "",
    f"✅ Berhasil: {len(success)}",
    f"⏸️ Dilewati: {len(skipped)}",
    f"❌ Gagal: {len(failed)}"
  ]

  message.extend(
    _section("Plugin berhasil:", success)
  )

  message.extend(
    _section("Plugin nonaktif:", skipped)
  )

  message.extend(
    _section("Plugin gagal:", failed)
  )

  await update.effective_message.reply_text(
    "\n".join(message),
    parse_mode=ParseMode.HTML
  )


# ==========================================
# REGISTER THE RELOAD COMMAND
# ==========================================

def register(application):

  application.add_handler(
    CommandHandler(
      "reload",
      reload_plugins
    )
  )
