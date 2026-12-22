# -*- coding: utf-8 -*-
"""专注目标服务：日 / 周 / 月目标分钟数的增删改查（统计面板模块的列表管理对象）。"""
from core.utils import now_str
from services.auth_service import ServiceError

PERIODS = ["日", "周", "月"]


class GoalService:
    def __init__(self, storage):
        self.storage = storage

    def list_goals(self, user_id, period=None, keyword=None):
        return self.storage.list_goals(user_id=user_id, period=period, keyword=keyword)

    def get_goal(self, user_id, goal_id):
        goal = self.storage.get_goal(goal_id)
        if not goal or goal["user_id"] != user_id:
            raise ServiceError("目标不存在或无权访问")
        return goal

    def add_goal(self, user_id, period="日", target_minutes=120, note=""):
        if period not in PERIODS:
            raise ServiceError("周期只能是 日 / 周 / 月")
        try:
            target = int(target_minutes)
        except (TypeError, ValueError):
            raise ServiceError("目标分钟数必须是整数")
        if target <= 0 or target > 10080:
            raise ServiceError("目标分钟数需要在 1~10080 之间")
        return self.storage.create_goal({
            "user_id": user_id, "period": period, "target_minutes": target,
            "note": (note or "").strip(), "created_at": now_str(),
        })

    def update_goal(self, user_id, goal_id, **fields):
        self.get_goal(user_id, goal_id)
        data = {}
        if "period" in fields and fields["period"]:
            if fields["period"] not in PERIODS:
                raise ServiceError("周期只能是 日 / 周 / 月")
            data["period"] = fields["period"]
        if "target_minutes" in fields and fields["target_minutes"] is not None:
            try:
                target = int(fields["target_minutes"])
            except (TypeError, ValueError):
                raise ServiceError("目标分钟数必须是整数")
            if target <= 0 or target > 10080:
                raise ServiceError("目标分钟数需要在 1~10080 之间")
            data["target_minutes"] = target
        if "note" in fields and fields["note"] is not None:
            data["note"] = fields["note"].strip()
        if data:
            self.storage.update_goal(goal_id, data)
        return self.storage.get_goal(goal_id)

    def delete_goal(self, user_id, goal_id):
        self.get_goal(user_id, goal_id)
        return self.storage.delete_goal(goal_id)