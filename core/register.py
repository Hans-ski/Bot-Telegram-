"""Create and retrieve JSON files containing registered user records."""

from config import LocalData
from Utils.logger import logger
import json
import os
from pathlib import Path


def register_proses(Id=None, name=None):
  """Create a user record, or return the existing record when present."""
  datalocal = str(Path(LocalData))
  os.makedirs(datalocal, exist_ok=True)
  Id = str(Id)+".json"
  if Id in os.listdir(datalocal):
    DATA = LocalData+"/"+Id
    if os.path.exists(DATA):
      try:
        with open(DATA, "r", encoding="utf-8") as f:
          data = json.load(f)
        if isinstance(data, dict):
          return False, data
        return False, None
      except json.JSONDecodeError:
        logger.error("❌ File JSON rusak!")
        return False, None
  else:
    data = {
      "Id": Id,
      "username": name
    }
    DATA = LocalData +"/"+Id
    with open(DATA, "w", encoding="utf-8") as f:
      json.dump(data, f, indent=2)
    return True, None
