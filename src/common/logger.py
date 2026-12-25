"""Project-wide logging: console + rotating file, configured once."""
from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional, Union

from config.settings import ConfigError, get_settings

ROOT_LOGGER_NAME = "retail"
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
LOG_FILE_NAME = "app.log"


def reset_logging() -> None:
    """Close and remove all handlers from the project logger (used by tests)."""
    root = logging.getLogger(ROOT_LOGGER_NAME)
    for handler in list(root.handlers):
        handler.close()
        root.removeHandler(handler)


def setup_logging(level: str = "INFO", log_dir: Optional[Union[str, Path]] = None) -> logging.Logger:
    """Configure the project logger. Safe to call repeatedly (idempotent)."""
    reset_logging()
    root = logging.getLogger(ROOT_LOGGER_NAME)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.propagate = False
    formatter = logging.Formatter(LOG_FORMAT)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    root.addHandler(console)

    if log_dir is not None:
        try:
            log_path = Path(log_dir)
            log_path.mkdir(parents=True, exist_ok=True)
            file_handler = RotatingFileHandler(
                log_path / LOG_FILE_NAME, maxBytes=5_000_000, backupCount=3, encoding="utf-8"
            )
            file_handler.setFormatter(formatter)
            root.addHandler(file_handler)
        except OSError as exc:  # read-only or missing folder (for example on a hosting platform)
            root.warning("File logging disabled (%s); using console only", type(exc).__name__)
    return root


def get_logger(name: str) -> logging.Logger:
    """Return a child logger, configuring logging from settings on first use."""
    root = logging.getLogger(ROOT_LOGGER_NAME)
    if not root.handlers:
        try:
            settings = get_settings()
            setup_logging(settings.log_level, settings.log_dir)
        except ConfigError:
            setup_logging("INFO", None)  # console-only fallback
    return logging.getLogger(f"{ROOT_LOGGER_NAME}.{name}")