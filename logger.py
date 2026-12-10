"""Configure the application logger for terminal and file output."""

import logging

class ColorFormatter(logging.Formatter):
    """Add ANSI colors to log levels in terminal output."""
    COLORS = {
        "DEBUG": "\033[90m",
        "INFO": "\033[34m",
        "WARNING": "\033[33m",
        "ERROR": "\033[31m",
        "CRITICAL": "\033[91m",
    }

    RESET = "\033[0m"

    def format(self, record):
        record = logging.makeLogRecord(record.__dict__)

        warna = self.COLORS.get(record.levelname, "")
        record.levelname = f"{warna}{record.levelname}{self.RESET}"

        return super().format(record)


logger = logging.getLogger("FTpy")
logger.setLevel(logging.DEBUG)

# Configure the terminal log format
console_formatter = ColorFormatter(
    "%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M"
)

# Configure the file log format without ANSI color codes
file_formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M"
)

# Attach the terminal output handler
handler = logging.StreamHandler()
handler.setFormatter(console_formatter)

# Attach the file output handler
file_handler = logging.FileHandler(
    "bot.log",
    encoding="utf-8"
)
file_handler.setFormatter(file_formatter)

logger.addHandler(handler)
logger.addHandler(file_handler)

logger.propagate = False
