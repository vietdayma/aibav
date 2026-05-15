"""
Module cấu hình Logging cho hệ thống Multi-Agent HVNH.
Lưu log xử lý tác vụ vào thư mục backend/logs/.
"""
import logging
import os
from datetime import datetime

# Thư mục logs
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

# Tên file log theo ngày
LOG_FILE = os.path.join(LOG_DIR, f"agent_{datetime.now().strftime('%Y%m%d')}.log")

# Định dạng log
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """
    Tạo logger cho từng module.
    
    Args:
        name: Tên module (vd: "agent.router", "agent.nghien_cuu")
        level: Mức độ log (DEBUG, INFO, WARNING, ERROR)
    
    Returns:
        Logger instance đã cấu hình
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Tránh thêm handler trùng lặp
    if logger.handlers:
        return logger
    
    # Handler ghi ra file
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT))
    
    # Handler ghi ra console
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT))
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger


# Logger mặc định cho hệ thống
system_logger = setup_logger("system")
agent_logger = setup_logger("agent")
db_logger = setup_logger("database")
api_logger = setup_logger("api")
