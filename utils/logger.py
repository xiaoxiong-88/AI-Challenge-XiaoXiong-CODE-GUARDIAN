import logging
import json
import os
from pythonjsonlogger import jsonlogger
from config.settings import settings


def setup_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(settings.LOG_LEVEL)

    # 确保日志目录存在
    log_dir = "logs"
    os.makedirs(log_dir, exist_ok=True)

    # File handler with JSON format
    file_handler = logging.FileHandler(os.path.join(log_dir, "code_guardian.log"))
    formatter = jsonlogger.JsonFormatter()
    file_handler.setFormatter(formatter)

    # Console handler
    console_handler = logging.StreamHandler()
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def get_logger(name: str = "code-guardian") -> logging.Logger:
    """获取日志记录器实例"""
    return setup_logger(name)


logger = setup_logger("code-guardian")
