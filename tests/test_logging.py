import logging
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.core import logging as app_logging


class AlarmLoggingTests(unittest.TestCase):
    def test_alarm_loggers_share_one_rotating_file_handler(self) -> None:
        logger_names = [
            "alarms.test.rotation.one",
            "alarms.test.rotation.two",
        ]

        with TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "alarmas.txt"
            with (
                patch.object(app_logging, "ALARM_LOG_FILE_PATH", str(log_path)),
                patch.object(app_logging, "ALARM_LOG_MAX_BYTES", 128),
                patch.object(app_logging, "ALARM_LOG_BACKUP_COUNT", 2),
                patch.object(app_logging, "_alarm_file_handler", None),
            ):
                loggers = [app_logging.get_logger(name) for name in logger_names]
                file_handlers = [
                    next(
                        handler
                        for handler in logger.handlers
                        if isinstance(handler, logging.handlers.RotatingFileHandler)
                    )
                    for logger in loggers
                ]

                self.assertIs(file_handlers[0], file_handlers[1])

                for index in range(20):
                    loggers[index % 2].warning(
                        "rotation test message %s with enough content",
                        index,
                    )

                self.assertTrue(log_path.exists())
                self.assertTrue((log_path.parent / "alarmas.txt.1").exists())

                for logger in loggers:
                    for handler in list(logger.handlers):
                        logger.removeHandler(handler)
                file_handlers[0].close()


if __name__ == "__main__":
    unittest.main()
