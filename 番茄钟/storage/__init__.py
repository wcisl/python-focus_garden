# -*- coding: utf-8 -*-
"""存储工厂：按“MySQL → JSON → 内存”的顺序自动选择可用存储。

返回 (storage, notice)，notice 为降级提示（正常时为空字符串）。
"""
from config import DB_CONFIG, JSON_FILE, STORAGE_MODE, ensure_dirs, DEFAULT_ADMIN
from core.defaults import DEFAULT_ACHIEVEMENTS
from core.utils import hash_password, now_str
from storage.base import Storage
from storage.json_storage import JsonStorage, MemoryStorage
from storage.mysql_storage import MySQLStorage


def ensure_defaults(storage: Storage):
    """写入默认管理员 admin/admin123 与默认徽章（仅在缺失时补充）。"""
    if not storage.get_admin_by_username(DEFAULT_ADMIN["username"]):
        storage.create_admin(DEFAULT_ADMIN["username"], hash_password(DEFAULT_ADMIN["password"]))
    existing = {a["code"] for a in storage.list_achievements()}
    for ach in DEFAULT_ACHIEVEMENTS:
        if ach["code"] not in existing:
            data = dict(ach)
            data["created_at"] = now_str()
            storage.create_achievement(data)


def create_storage(mode=None, db_config=None, json_file=None):
    mode = (mode or STORAGE_MODE or "auto").lower()
    notice = ""

    if mode in ("auto", "mysql"):
        try:
            storage = MySQLStorage(db_config or DB_CONFIG)
            storage.init_schema()
            ensure_defaults(storage)
            return storage, ""
        except Exception as exc:  # 连接失败 / 认证失败 / 服务未启动
            if mode == "mysql":
                raise
            notice = f"MySQL 连接失败（{type(exc).__name__}: {exc}），已自动降级为 JSON 文件存储"

    if mode in ("auto", "json", "memory"):
        try:
            ensure_dirs()
            storage = JsonStorage(json_file or JSON_FILE)
            storage.init_schema()
            ensure_defaults(storage)
            if mode == "json" and not notice:
                notice = ""
            return storage, notice
        except Exception as exc:
            notice = f"JSON 文件存储不可用（{exc}），已降级为内存存储（退出后数据不保存）"
            storage = MemoryStorage()
            storage.init_schema()
            ensure_defaults(storage)
            return storage, notice

    raise ValueError(f"未知的存储模式：{mode}")


__all__ = ["Storage", "MySQLStorage", "JsonStorage", "MemoryStorage", "create_storage", "ensure_defaults"]