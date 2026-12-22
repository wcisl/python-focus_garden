# -*- coding: utf-8 -*-
"""核心工具：时间字符串、密码哈希、格式化等。"""
import hashlib
from datetime import datetime, date, timedelta

DT_FMT = "%Y-%m-%d %H:%M:%S"
DATE_FMT = "%Y-%m-%d"


def now_str() -> str:
    return datetime.now().strftime(DT_FMT)


def today_str() -> str:
    return date.today().strftime(DATE_FMT)


def to_dt(value):
    """把字符串 / datetime 统一转成 datetime，失败返回 None。"""
    if isinstance(value, datetime):
        return value
    if not value:
        return None
    for fmt in (DT_FMT, "%Y-%m-%dT%H:%M:%S", DATE_FMT):
        try:
            return datetime.strptime(str(value)[:19], fmt)
        except ValueError:
            continue
    return None


def to_str(value) -> str:
    if isinstance(value, datetime):
        return value.strftime(DT_FMT)
    return "" if value is None else str(value)


def hash_password(raw: str) -> str:
    """SHA-256 加密密码，避免数据库明文存储。"""
    return hashlib.sha256(("focus_garden$" + raw).encode("utf-8")).hexdigest()


def verify_password(raw: str, hashed: str) -> bool:
    return hash_password(raw) == hashed


def fmt_minutes(minutes) -> str:
    """把分钟数格式化成“x小时y分钟”。"""
    minutes = int(round(minutes or 0))
    h, m = divmod(minutes, 60)
    if h and m:
        return f"{h}小时{m}分钟"
    if h:
        return f"{h}小时"
    return f"{m}分钟"


def week_range(today: date = None):
    """返回本周一 ~ 今天。"""
    today = today or date.today()
    monday = today - timedelta(days=today.weekday())
    return monday.strftime(DATE_FMT), today.strftime(DATE_FMT)


def month_range(today: date = None):
    today = today or date.today()
    return today.replace(day=1).strftime(DATE_FMT), today.strftime(DATE_FMT)


def date_range_days(start: date, end: date):
    """生成 [start, end] 的日期列表。"""
    days = []
    cur = start
    while cur <= end:
        days.append(cur)
        cur += timedelta(days=1)
    return days