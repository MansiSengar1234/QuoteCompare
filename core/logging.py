"""Application-wide logging setup."""

import logging


LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def configure_logging(level: str = "INFO") -> None:
    """Configure consistent logging for the application and its modules."""

    normalized_level = level.upper()
    numeric_level = logging.getLevelName(normalized_level)
    if not isinstance(numeric_level, int):
        raise ValueError(f"Unsupported log level: {level}")

    logging.basicConfig(
        level=numeric_level,
        format=LOG_FORMAT,
        datefmt=DATE_FORMAT,
    )
    logging.getLogger("quotecompare").setLevel(numeric_level)


def get_logger(name: str) -> logging.Logger:
    """Return a logger under the shared QuoteCompare logger namespace."""

    return logging.getLogger(f"quotecompare.{name}")
