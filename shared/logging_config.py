"""
shared/logging_config.py

Structured JSON logging setup using python-json-logger.
Both Django and FastAPI can call configure_logging() at startup.
"""
import logging
import sys
from pythonjsonlogger import jsonlogger


def configure_logging(level: str = "INFO", service_name: str = "notion-integration") -> None:
    """
    Configure root logger to emit structured JSON to stdout.

    Args:
        level: Logging level string, e.g. "DEBUG", "INFO", "WARNING".
        service_name: Injected into every log record as 'service' field.
    """
    log_level = getattr(logging, level.upper(), logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)

    formatter = _ServiceJsonFormatter(
        service_name=service_name,
        fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Avoid duplicate handlers on repeated calls (e.g., during tests)
    if not root_logger.handlers:
        root_logger.addHandler(handler)
    else:
        root_logger.handlers.clear()
        root_logger.addHandler(handler)


class _ServiceJsonFormatter(jsonlogger.JsonFormatter):
    """Extends JsonFormatter to inject a static 'service' field into every record."""

    def __init__(self, *args, service_name: str = "app", **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._service_name = service_name

    def add_fields(self, log_record: dict, record: logging.LogRecord, message_dict: dict) -> None:
        super().add_fields(log_record, record, message_dict)
        log_record["service"] = self._service_name
        log_record["level"] = record.levelname


def get_logger(name: str) -> logging.Logger:
    """
    Convenience helper — returns a named logger.

    Usage:
        from shared.logging_config import get_logger
        logger = get_logger(__name__)
        logger.info("Token validated", extra={"connection_id": cid})
    """
    return logging.getLogger(name)
