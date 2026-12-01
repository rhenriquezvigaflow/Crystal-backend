import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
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
_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_AUTH_LOG_CONFIGURED_PATH = Path(settings.AUTH_EVENT_LOG_FILE_PATH)
AUTH_LOG_FILE_PATH = str(
    _AUTH_LOG_CONFIGURED_PATH
    if _AUTH_LOG_CONFIGURED_PATH.is_absolute()
    else _BACKEND_ROOT / _AUTH_LOG_CONFIGURED_PATH
)
AUTH_LOG_BACKUP_COUNT = settings.AUTH_EVENT_LOG_BACKUP_COUNT
SIMULATION_LAGOON_ID = "small_sim"
_LOGGER_SETUP_LOCK = RLock()
_alarm_file_handler: RotatingFileHandler | None = None
_auth_file_handler: TimedRotatingFileHandler | None = None


class AuthEventFormatter(logging.Formatter):
    """Serialize authentication audit records as one JSON object per line."""

    def format(self, record: logging.LogRecord) -> str:
        event_data = getattr(record, "event_data", {})
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "category": "authentication",
            **event_data,
        }
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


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


def _get_auth_file_handler(
    formatter: logging.Formatter | None = None,
) -> TimedRotatingFileHandler:
    """Return the shared daily rotating handler for authentication events."""
    global _auth_file_handler

    if _auth_file_handler is None:
        _ensure_parent_dir(AUTH_LOG_FILE_PATH)
        file_handler = TimedRotatingFileHandler(
            AUTH_LOG_FILE_PATH,
            when="midnight",
            interval=1,
            backupCount=AUTH_LOG_BACKUP_COUNT,
            encoding="utf-8",
            utc=True,
        )
        file_handler.setFormatter(formatter or AuthEventFormatter())
        _auth_file_handler = file_handler

    return _auth_file_handler


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    with _LOGGER_SETUP_LOCK:
        if logger.handlers:
            return logger

        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s"
        )
        if name == "auth.events":
            logger.addHandler(_get_auth_file_handler())
        else:
            handler = logging.StreamHandler()
            handler.addFilter(ExcludeSimulationFilter())
            handler.setFormatter(formatter)
            logger.addHandler(handler)

            if ALARM_LOG_TO_FILE and name.startswith("alarms."):
                logger.addHandler(_get_alarm_file_handler(formatter))

        logger.setLevel(
            logging.INFO
            if name == "auth.events"
            else getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
        )
        logger.propagate = False
        return logger


def log_auth_event(
    event: str,
    outcome: str,
    *,
    user_id: str | int | None = None,
    email: str | None = None,
    auth_method: str | None = None,
    client_ip: str | None = None,
    reason: str | None = None,
) -> None:
    fields = {
        "event": event,
        "outcome": outcome,
        "user_id": str(user_id) if user_id is not None else None,
        "email": email,
        "auth_method": auth_method,
        "client_ip": client_ip,
        "reason": reason,
    }
    get_logger("auth.events").info(
        "authentication event",
        extra={"event_data": fields},
    )
