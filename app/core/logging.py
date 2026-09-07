import logging
import os
from pathlib import Path
from logging.handlers import RotatingFileHandler
from threading import RLock

from app.core.config import settings

ALARM_LOG_TO_FILE = os.getenv("ALARM_LOG_TO_FILE", "1").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
ALARM_LOG_FILE_PATH = os.getenv("ALARM_LOG_FILE_PATH", "logs/alarmas.txt")
ALARM_LOG_MAX_BYTES = int(os.getenv("ALARM_LOG_MAX_BYTES", "5242880"))
ALARM_LOG_BACKUP_COUNT = int(os.getenv("ALARM_LOG_BACKUP_COUNT", "5"))
SIMULATION_LAGOON_ID = "small_sim"
_LOGGER_SETUP_LOCK = RLock()
_alarm_file_handler: RotatingFileHandler | None = None


class ExcludeSimulationFilter(logging.Filter):
    """Keep simulated lagoon traffic out of operational service logs."""

    def filter(self, record: logging.LogRecord) -> bool:
        return SIMULATION_LAGOON_ID not in record.getMessage()


def _ensure_parent_dir(file_path: str) -> None:
    Path(file_path).parent.mkdir(parents=True, exist_ok=True)


def _get_alarm_file_handler(
    formatter: logging.Formatter,
) -> RotatingFileHandler:
    """Return the only rotating handler allowed to own alarmas.txt."""
    global _alarm_file_handler

    if _alarm_file_handler is None:
        _ensure_parent_dir(ALARM_LOG_FILE_PATH)
        file_handler = RotatingFileHandler(
            ALARM_LOG_FILE_PATH,
            maxBytes=ALARM_LOG_MAX_BYTES,
            backupCount=ALARM_LOG_BACKUP_COUNT,
            encoding="utf-8",
        )
        file_handler.addFilter(ExcludeSimulationFilter())
        file_handler.setFormatter(formatter)
        _alarm_file_handler = file_handler

    return _alarm_file_handler


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    with _LOGGER_SETUP_LOCK:
        if logger.handlers:
            return logger

        handler = logging.StreamHandler()
        handler.addFilter(ExcludeSimulationFilter())
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        if ALARM_LOG_TO_FILE and name.startswith("alarms."):
            logger.addHandler(_get_alarm_file_handler(formatter))

        logger.setLevel(
            getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
        )
        logger.propagate = False
        return logger
