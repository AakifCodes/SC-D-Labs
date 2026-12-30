"""Structured logging configuration."""
from __future__ import annotations

import logging
import sys


def configure_logging(debug: bool = False) -> None:
    """Configure application-wide logging cleanly."""
    level = logging.DEBUG if debug else logging.INFO
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(handler)
    # Reduce noisy library logs in normal mode
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING if not debug else logging.INFO)
