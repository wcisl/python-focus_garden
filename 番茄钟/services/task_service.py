# -*- coding: utf-8 -*-
"""任务绑定服务：待办任务的增删改查，并统计每个任务已经投入了几个番茄。"""
from collections import Counter

from core.utils import now_str
from services.auth_service import ServiceError

PRIORITIES = ["高", "中", "低"]
STATUSES = ["待办", "进行中", "已完成"]


class TaskService:
    def __init__(self, storage):
        self.storage = storage
        self.achievements = None  # 由 AppContext 注入，避免循环导入

    def list_tasks(self, user_id, keyword=None, status=None, priority=None):
        tasks = self.storage.list_tasks(user_id=user_id, keyword=keyword, status=status, priority=priority)
        records = self.storage.list_records(user_id=user_id, kind="专注", status="完成")
        counter = Counter(r["task_id"] for r in records if r.get("task_id"))
        for t in tasks:
            done = counter.get(t["id"], 0)
            t["pomodoro_done"] = done
            t["pomodoro_left"] = max(0, int(t.get("est_pomodoros") or 0) - done)
        return tasks

    def get_task(self, user_id, task_id):
        task = self.storage.get_task(task_id)
        if not task or task["user_id"] != user_id:
            raise ServiceError("任务不存在或无权访问")
        return task

    def add_task(self, user_id, title, description="", priority="中", est_pomodoros=1):
        title = (title or "").strip()
        if not title:
            raise ServiceError("任务标题不能为空")
        if len(title) > 100:
            raise ServiceError("任务标题不能超过 100 个字符")
        if priority not in PRIORITIES:
            raise ServiceError("优先级只能是 高 / 中 / 低")
        try:
            est = max(1, int(est_pomodoros))
        except (TypeError, ValueError):
            raise ServiceError("预计番茄数必须是正整数")
        return self.storage.create_task({
            "user_id": user_id, "title": title, "description": (description or "").strip(),
            "priority": priority, "status": "待办", "est_pomodoros": est,
            "created_at": now_str(), "completed_at": None,
        })

    def update_task(self, user_id, task_id, **fields):
        task = self.get_task(user_id, task_id)
        data = {}
        if "title" in fields and fields["title"] is not None:
            title = fields["title"].strip()
            if not title:
                raise ServiceError("任务标题不能为空")
            data["title"] = title
        if "description" in fields and fields["description"] is not None:
            data["description"] = fields["description"].strip()
        if "priority" in fields and fields["priority"]:
            if fields["priority"] not in PRIORITIES:
                raise ServiceError("优先级只能是 高 / 中 / 低")
            data["priority"] = fields["priority"]
        if "est_pomodoros" in fields and fields["est_pomodoros"] is not None:
            try:
                data["est_pomodoros"] = max(1, int(fields["est_pomodoros"]))
            except (TypeError, ValueError):
                raise ServiceError("预计番茄数必须是正整数")
        if "status" in fields and fields["status"]:
            if fields["status"] not in STATUSES:
                raise ServiceError("任务状态不合法")
            data["status"] = fields["status"]
            if fields["status"] == "已完成" and task.get("status") != "已完成":
                data["completed_at"] = now_str()
            elif fields["status"] != "已完成":
                data["completed_at"] = None
        if data:
            self.storage.update_task(task_id, data)
        return self.storage.get_task(task_id)

    def delete_task(self, user_id, task_id):
        self.get_task(user_id, task_id)
        return self.storage.delete_task(task_id)

    def toggle_done(self, user_id, task_id):
        task = self.get_task(user_id, task_id)
        new_status = "待办" if task["status"] == "已完成" else "已完成"
        return self.update_task(user_id, task_id, status=new_status)

    def pending_tasks(self, user_id):
        """番茄钟任务下拉框：只显示未完成的任务。"""
        return [t for t in self.list_tasks(user_id) if t["status"] != "已完成"]