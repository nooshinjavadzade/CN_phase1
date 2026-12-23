import logging
import os

def get_logger():
    os.makedirs("/app/logs", exist_ok=True)
    logger = logging.getLogger("reverse_proxy")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(message)s"
    )
    file_handler = logging.FileHandler("/app/logs/proxy.log")
    file_handler.setFormatter(formatter)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger
