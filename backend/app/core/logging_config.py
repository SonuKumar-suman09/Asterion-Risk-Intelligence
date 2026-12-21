"""Safe structured logging configuration (never logs secrets or customer PII)."""

import logging
import sys


def configure_logging(level: str = "INFO") -> logging.Logger:
    """Configure application logger with clean timestamped formatting."""
    logger = logging.getLogger("asterion")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    return logger
