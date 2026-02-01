import logging
from typing import Optional

from .config import get_config


_LOGGER: Optional[logging.Logger] = None


def get_logger(name: str = "fund_valuation") -> logging.Logger:
    global _LOGGER
    if _LOGGER is None:
        config = get_config()
        logger = logging.getLogger(name)
        if not logger.handlers:
            logger.setLevel(config.log_level)
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        _LOGGER = logger
    return _LOGGER
