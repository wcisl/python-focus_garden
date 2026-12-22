# -*- coding: utf-8 -*-
"""全局配置：路径、MySQL 连接参数、主题色常量。"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
BACKUP_DIR = DATA_DIR / "backups"
JSON_FILE = DATA_DIR / "focus_garden.json"
EXPORT_DIR = DATA_DIR / "exports"

# MySQL 配置：优先读取环境变量，方便在不同电脑上直接运行
DB_CONFIG = {
    "host": os.getenv("FG_DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("FG_DB_PORT", "3306")),
    "user": os.getenv("FG_DB_USER", "root"),
    "password": os.getenv("FG_DB_PASSWORD", "root"),
    "database": os.getenv("FG_DB_NAME", "focus_garden"),
    "charset": "utf8mb4",
}

# 存储模式：auto（先 MySQL，失败自动降级）/ mysql / json / memory
STORAGE_MODE = os.getenv("FG_STORAGE", "auto").lower()

# 默认管理员账号
DEFAULT_ADMIN = {"username": "admin", "password": "admin123"}

# 番茄钟默认时长（分钟）
DEFAULT_FOCUS_MIN = 25
DEFAULT_SHORT_BREAK_MIN = 5
DEFAULT_LONG_BREAK_MIN = 15
# 暂停超过该秒数视为“分心”，植物枯萎
DISTRACTION_LIMIT_SECONDS = 60

# 主题色
COLORS = {
    "bg": "#F4F8F0",
    "card": "#FFFFFF",
    "primary": "#4CAF7A",
    "primary_dark": "#2F7D5B",
    "primary_light": "#E3F3E8",
    "accent": "#F6B44C",
    "text": "#243B33",
    "muted": "#7A8C84",
    "danger": "#E06C5A",
    "border": "#DCE8DF",
}


def ensure_dirs():
    """确保数据目录存在。"""
    for d in (DATA_DIR, BACKUP_DIR, EXPORT_DIR):
        d.mkdir(parents=True, exist_ok=True)