# -*- coding: utf-8 -*-
"""成就系统服务：徽章定义的增删改查（管理端）+ 自动检测解锁（用户端）。"""
import re
from collections import defaultdict
from datetime import date, datetime

from core.defaults import CONDITION_TYPES
from core.utils import now_str, to_dt
from services.auth_service import ServiceError
from services.stats_service import StatsService


class AchievementService:
    def __init__(self, storage):
        self.storage = storage

    # ------------------------------------------------------------ 用户端
    def list_for_user(self, user_id, keyword=None, state=None):
        """列出全部徽章并标注当前用户是否解锁；state 可选 已解锁 / 未解锁。"""
        achievements = self.storage.list_achievements(keyword)
        unlocked = {ua["id"]: ua.get("unlocked_at") for ua in self.storage.list_user_achievements(user_id)}
        result = []
        for a in achievements:
            row = dict(a)
            row["unlocked"] = a["id"] in unlocked
            row["unlocked_at"] = unlocked.get(a["id"])
            if state == "已解锁" and not row["unlocked"]:
                continue
            if state == "未解锁" and row["unlocked"]:
                continue
            result.append(row)
        return result

    def user_stats(self, user_id):
        rows = self.list_for_user(user_id)
        return {"total": len(rows), "unlocked": sum(1 for r in rows if r["unlocked"])}

    def _metrics(self, user_id, today=None):
        """汇总解锁判定所需的各项指标。"""
        today = today or date.today()
        records = self.storage.list_records(user_id=user_id, kind="专注", status="完成")
        daily_minutes = defaultdict(int)
        daily_count = defaultdict(int)
        early = night = False
        for r in records:
            day = (r.get("started_at") or "")[:10]
            if day:
                daily_minutes[day] += int(r.get("duration_min") or 0)
                daily_count[day] += 1
            st = to_dt(r.get("started_at"))
            et = to_dt(r.get("ended_at")) or st
            if st and st.hour < 8:
                early = True
            if et and (et.hour >= 22 or (et.hour == 0 and et.minute >= 0 and st and st.hour >= 21)):
                night = True
        stats = StatsService(self.storage)
        streak = stats.calc_streak(list(daily_minutes.keys()), today)
        plants = self.storage.list_plants(user_id=user_id)
        tasks_done = self.storage.list_tasks(user_id=user_id, status="已完成")
        return {
            "total_focus": len(records),
            "streak": streak,
            "daily_count": max(daily_count.values(), default=0),
            "daily_minutes": max(daily_minutes.values(), default=0),
            "plant_total": len(plants),
            "early_bird": 1 if early else 0,
            "night_owl": 1 if night else 0,
            "task_done": len(tasks_done),
        }

    def check_and_unlock(self, user_id, today=None):
        """遍历全部徽章，满足条件且尚未解锁的立即解锁，返回新解锁的徽章列表。"""
        metrics = self._metrics(user_id, today)
        unlocked_ids = {ua["id"] for ua in self.storage.list_user_achievements(user_id)}
        newly = []
        for ach in self.storage.list_achievements():
            if ach["id"] in unlocked_ids:
                continue
            value = metrics.get(ach["condition_type"], 0)
            if value >= int(ach.get("threshold") or 1):
                ts = now_str()
                self.storage.unlock_achievement(user_id, ach["id"], ts)
                row = dict(ach)
                row["unlocked_at"] = ts
                newly.append(row)
        return newly

    # ------------------------------------------------------------ 管理端
    def list_all(self, keyword=None):
        achievements = self.storage.list_achievements(keyword)
        all_users = self.storage.list_users()
        unlocked_count = defaultdict(int)
        for u in all_users:
            for ua in self.storage.list_user_achievements(u["id"]):
                unlocked_count[ua["id"]] += 1
        for a in achievements:
            a["unlocked_users"] = unlocked_count.get(a["id"], 0)
            a["condition_label"] = CONDITION_TYPES.get(a["condition_type"], a["condition_type"])
        return achievements

    def _validate(self, code, name, condition_type, threshold):
        if not re.fullmatch(r"[a-z0-9_]{2,30}", code or ""):
            raise ServiceError("徽章编码需为 2~30 位小写字母、数字或下划线")
        if not (name or "").strip():
            raise ServiceError("徽章名称不能为空")
        if condition_type not in CONDITION_TYPES:
            raise ServiceError("解锁条件类型不合法")
        try:
            threshold = int(threshold)
        except (TypeError, ValueError):
            raise ServiceError("条件阈值必须是正整数")
        if threshold < 1:
            raise ServiceError("条件阈值必须大于 0")
        return threshold

    def add_achievement(self, code, name, description="", icon="🏅", condition_type="total_focus", threshold=1):
        code = (code or "").strip()
        name = (name or "").strip()
        threshold = self._validate(code, name, condition_type, threshold)
        if self.storage.get_achievement_by_code(code):
            raise ServiceError("徽章编码已存在")
        return self.storage.create_achievement({
            "code": code, "name": name, "description": (description or "").strip(),
            "icon": (icon or "🏅").strip()[:4], "condition_type": condition_type,
            "threshold": threshold, "created_at": now_str(),
        })

    def update_achievement(self, achievement_id, **fields):
        ach = self.storage.get_achievement(achievement_id)
        if not ach:
            raise ServiceError("徽章不存在")
        data = {}
        code = fields.get("code", ach["code"])
        name = fields.get("name", ach["name"])
        ctype = fields.get("condition_type", ach["condition_type"])
        threshold = fields.get("threshold", ach["threshold"])
        data["threshold"] = self._validate(code, name, ctype, threshold)
        data["code"], data["name"], data["condition_type"] = code.strip(), name.strip(), ctype
        if "description" in fields:
            data["description"] = (fields["description"] or "").strip()
        if "icon" in fields:
            data["icon"] = (fields["icon"] or "🏅").strip()[:4]
        if data["code"] != ach["code"] and self.storage.get_achievement_by_code(data["code"]):
            raise ServiceError("徽章编码已存在")
        return self.storage.update_achievement(achievement_id, data)

    def delete_achievement(self, achievement_id):
        if not self.storage.get_achievement(achievement_id):
            raise ServiceError("徽章不存在")
        return self.storage.delete_achievement(achievement_id)

    def grant_to_user(self, user_id, achievement_id):
        return self.storage.unlock_achievement(user_id, achievement_id, now_str())

    def revoke_from_user(self, user_id, achievement_id):
        return self.storage.delete_user_achievement(user_id, achievement_id)