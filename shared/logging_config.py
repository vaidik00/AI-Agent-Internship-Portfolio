"""Consistent logging configuration across all portfolio projects."""

import logging
import sys
from shared.config import Config


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger with stream output."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        level = getattr(logging, Config.LOG_LEVEL, logging.INFO)
        logger.setLevel(level)
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger
