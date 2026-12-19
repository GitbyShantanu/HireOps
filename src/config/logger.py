import logging
from pathlib import Path


def setup_logging():
    # Ensure the logs directory exists before FileHandler tries to open hireops.log.
    Path("logs").mkdir(exist_ok=True)

    # Configures the global root logger once; module loggers (getLogger(__name__)) ie. main.py, routes, etc. propagate here automatically.
    logging.basicConfig(
        level=logging.INFO,
        # %(key)s pulls LogRecord attributes auto-populated by Python's logging module.
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.StreamHandler(),  # Console output (captured locally and by cloud hosts like Render).
            logging.FileHandler("logs/hireops.log", mode="a", encoding="utf-8"),  # UTF-8 safe on Windows.
        ],
    )
