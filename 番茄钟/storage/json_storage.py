# -*- coding: utf-8 -*-
"""JSON 文件存储实现：当 MySQL 连接失败时自动降级到这里。

内存存储（MemoryStorage）直接复用本类，只是不落盘。
"""
import copy
import json
from pathlib import Path

from core.utils import now_str
from storage.base import Storage

TABLES = ["users", "admins", "tasks", "records", "plants", "achievements", "user_achievements", "goals"]


class JsonStorage(Storage):
    name = "JSON"

    def __init__(self, path):
        self.path = Path(path) if path is not None else None
        self.data = {t: [] for t in TABLES}
        self.data["seq"] = {t: 1 for t in TABLES}

    # ------------------------------------------------------------------ 持久化
    def init_schema(self):
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if self.path.exists():
                try:
                    loaded = json.loads(self.path.read_text(encoding="utf-8"))
                    for t in TABLES:
                        self.data[t] = loaded.get(t, [])
                    self.data["seq"] = {t: loaded.get("seq", {}).get(t, 1) for t in TABLES}
                except Exception:
                    # 文件损坏时备份后重建，避免程序无法启动
                    self.path.rename(self.path.with_suffix(".broken.json"))
                    self._save()
            else:
                self._save()

    def _save(self):
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.path)

    def _next_id(self, table):
        nid = int(self.data["seq"].get(table, 1))
        self.data["seq"][table] = nid + 1
        return nid

    def _find(self, table, key, value):
        for row in self.data[table]:
            if row.get(key) == value:
                return row
        return None

    def _like(self, text, keyword):
        return keyword.lower() in (text or "").lower()

    # ------------------------------------------------------------------ 用户
    def create_user(self, username, password_hash, nickname=""):
        row = {"id": self._next_id("users"), "username": username, "password": password_hash,
               "nickname": nickname or username, "created_at": now_str()}
        self.data["users"].append(row)
        self._save()
        return copy.deepcopy(row)

    def get_user(self, user_id):
        row = self._find("users", "id", user_id)
        return copy.deepcopy(row) if row else None

    def get_user_by_username(self, username):
        row = self._find("users", "username", username)
        return copy.deepcopy(row) if row else None

    def list_users(self, keyword=None):
        rows = self.data["users"]
        if keyword:
            rows = [r for r in rows if self._like(r.get("username"), keyword) or self._like(r.get("nickname"), keyword)]
        return copy.deepcopy(sorted(rows, key=lambda r: r["id"]))

    def update_user(self, user_id, **fields):
        row = self._find("users", "id", user_id)
        if row:
            for k in ("username", "password", "nickname"):
                if k in fields and fields[k] is not None:
                    row[k] = fields[k]
            self._save()
        return self.get_user(user_id)

    def delete_user(self, user_id):
        if not self._find("users", "id", user_id):
            return False
        for t in ("user_achievements", "plants", "records", "goals", "tasks"):
            self.data[t] = [r for r in self.data[t] if r.get("user_id") != user_id]
        self.data["users"] = [r for r in self.data["users"] if r["id"] != user_id]
        self._save()
        return True

    # ------------------------------------------------------------------ 管理员
    def create_admin(self, username, password_hash):
        row = {"id": self._next_id("admins"), "username": username, "password": password_hash,
               "created_at": now_str()}
        self.data["admins"].append(row)
        self._save()
        return copy.deepcopy(row)

    def get_admin_by_username(self, username):
        row = self._find("admins", "username", username)
        return copy.deepcopy(row) if row else None

    # ------------------------------------------------------------------ 任务
    def create_task(self, data):
        row = {
            "id": self._next_id("tasks"), "user_id": data["user_id"], "title": data["title"],
            "description": data.get("description", ""), "priority": data.get("priority", "中"),
            "status": data.get("status", "待办"), "est_pomodoros": int(data.get("est_pomodoros", 1)),
            "created_at": data.get("created_at") or now_str(), "completed_at": data.get("completed_at"),
        }
        self.data["tasks"].append(row)
        self._save()
        return copy.deepcopy(row)

    def get_task(self, task_id):
        row = self._find("tasks", "id", task_id)
        return copy.deepcopy(row) if row else None

    def list_tasks(self, user_id=None, keyword=None, status=None, priority=None):
        rows = self.data["tasks"]
        if user_id is not None:
            rows = [r for r in rows if r["user_id"] == user_id]
        if keyword:
            rows = [r for r in rows if self._like(r.get("title"), keyword) or self._like(r.get("description"), keyword)]
        if status:
            rows = [r for r in rows if r["status"] == status]
        if priority:
            rows = [r for r in rows if r["priority"] == priority]
        order = {"待办": 0, "进行中": 1, "已完成": 2}
        pr = {"高": 0, "中": 1, "低": 2}
        rows = sorted(rows, key=lambda r: (order.get(r["status"], 9), pr.get(r["priority"], 9), -r["id"]))
        return copy.deepcopy(rows)

    def update_task(self, task_id, fields):
        row = self._find("tasks", "id", task_id)
        if row:
            for k in ("title", "description", "priority", "status", "est_pomodoros", "completed_at"):
                if k in fields:
                    row[k] = fields[k]
            self._save()
        return self.get_task(task_id)

    def delete_task(self, task_id):
        row = self._find("tasks", "id", task_id)
        if not row:
            return False
        for rec in self.data["records"]:
            if rec.get("task_id") == task_id:
                rec["task_id"] = None
        self.data["tasks"] = [r for r in self.data["tasks"] if r["id"] != task_id]
        self._save()
        return True

    # ------------------------------------------------------------------ 记录
    def _record_view(self, rec):
        out = copy.deepcopy(rec)
        task = self._find("tasks", "id", rec.get("task_id")) if rec.get("task_id") else None
        out["task_title"] = task["title"] if task else None
        return out

    def create_record(self, data):
        row = {
            "id": self._next_id("records"), "user_id": data["user_id"], "task_id": data.get("task_id"),
            "kind": data.get("kind", "专注"), "duration_min": int(data.get("duration_min", 25)),
            "status": data.get("status", "完成"), "started_at": data.get("started_at") or now_str(),
            "ended_at": data.get("ended_at") or now_str(), "note": data.get("note", ""),
        }
        self.data["records"].append(row)
        self._save()
        return self._record_view(row)

    def get_record(self, record_id):
        row = self._find("records", "id", record_id)
        return self._record_view(row) if row else None

    def list_records(self, user_id=None, keyword=None, status=None, kind=None,
                     date_from=None, date_to=None, task_id=None):
        rows = self.data["records"]
        if user_id is not None:
            rows = [r for r in rows if r["user_id"] == user_id]
        if status:
            rows = [r for r in rows if r["status"] == status]
        if kind:
            rows = [r for r in rows if r["kind"] == kind]
        if task_id is not None:
            rows = [r for r in rows if r.get("task_id") == task_id]
        views = [self._record_view(r) for r in rows]
        if keyword:
            kw = keyword.lower()
            views = [v for v in views if kw in (v.get("note") or "").lower()
                     or kw in (v.get("task_title") or "").lower()]
        if date_from:
            views = [v for v in views if (v.get("started_at") or "")[:10] >= date_from]
        if date_to:
            views = [v for v in views if (v.get("started_at") or "")[:10] <= date_to]
        views.sort(key=lambda v: (v.get("started_at") or "", v["id"]), reverse=True)
        return views

    def update_record(self, record_id, fields):
        row = self._find("records", "id", record_id)
        if row:
            for k in ("task_id", "kind", "duration_min", "status", "started_at", "ended_at", "note"):
                if k in fields:
                    row[k] = fields[k]
            self._save()
        return self.get_record(record_id)

    def delete_record(self, record_id):
        if not self._find("records", "id", record_id):
            return False
        self.data["plants"] = [p for p in self.data["plants"] if p.get("record_id") != record_id]
        self.data["records"] = [r for r in self.data["records"] if r["id"] != record_id]
        self._save()
        return True

    # ------------------------------------------------------------------ 植物
    def _plant_view(self, plant):
        out = copy.deepcopy(plant)
        rec = self._find("records", "id", plant.get("record_id")) if plant.get("record_id") else None
        out["record_time"] = rec.get("started_at") if rec else None
        return out

    def create_plant(self, data):
        row = {
            "id": self._next_id("plants"), "user_id": data["user_id"], "record_id": data.get("record_id"),
            "name": data["name"], "species": data.get("species", "多肉"), "stage": data.get("stage", "已成熟"),
            "progress": int(data.get("progress", 100)), "planted_at": data.get("planted_at") or now_str(),
            "note": data.get("note", ""),
        }
        self.data["plants"].append(row)
        self._save()
        return self._plant_view(row)

    def get_plant(self, plant_id):
        row = self._find("plants", "id", plant_id)
        return self._plant_view(row) if row else None

    def list_plants(self, user_id=None, keyword=None, stage=None, species=None):
        rows = self.data["plants"]
        if user_id is not None:
            rows = [r for r in rows if r["user_id"] == user_id]
        if keyword:
            rows = [r for r in rows if self._like(r.get("name"), keyword)
                    or self._like(r.get("species"), keyword) or self._like(r.get("note"), keyword)]
        if stage:
            rows = [r for r in rows if r["stage"] == stage]
        if species:
            rows = [r for r in rows if r["species"] == species]
        rows = sorted(rows, key=lambda r: (r.get("planted_at") or "", r["id"]), reverse=True)
        return [self._plant_view(r) for r in rows]

    def update_plant(self, plant_id, fields):
        row = self._find("plants", "id", plant_id)
        if row:
            for k in ("name", "species", "stage", "progress", "planted_at", "note"):
                if k in fields:
                    row[k] = fields[k]
            self._save()
        return self.get_plant(plant_id)

    def delete_plant(self, plant_id):
        if not self._find("plants", "id", plant_id):
            return False
        self.data["plants"] = [p for p in self.data["plants"] if p["id"] != plant_id]
        self._save()
        return True

    # ------------------------------------------------------------------ 成就
    def create_achievement(self, data):
        row = {
            "id": self._next_id("achievements"), "code": data["code"], "name": data["name"],
            "description": data.get("description", ""), "icon": data.get("icon", "🏅"),
            "condition_type": data["condition_type"], "threshold": int(data.get("threshold", 1)),
            "created_at": data.get("created_at") or now_str(),
        }
        self.data["achievements"].append(row)
        self._save()
        return copy.deepcopy(row)

    def get_achievement(self, achievement_id):
        row = self._find("achievements", "id", achievement_id)
        return copy.deepcopy(row) if row else None

    def get_achievement_by_code(self, code):
        row = self._find("achievements", "code", code)
        return copy.deepcopy(row) if row else None

    def list_achievements(self, keyword=None):
        rows = self.data["achievements"]
        if keyword:
            rows = [r for r in rows if self._like(r.get("code"), keyword)
                    or self._like(r.get("name"), keyword) or self._like(r.get("description"), keyword)]
        return copy.deepcopy(sorted(rows, key=lambda r: r["id"]))

    def update_achievement(self, achievement_id, fields):
        row = self._find("achievements", "id", achievement_id)
        if row:
            for k in ("code", "name", "description", "icon", "condition_type", "threshold"):
                if k in fields:
                    row[k] = fields[k]
            self._save()
        return self.get_achievement(achievement_id)

    def delete_achievement(self, achievement_id):
        if not self._find("achievements", "id", achievement_id):
            return False
        self.data["user_achievements"] = [
            ua for ua in self.data["user_achievements"] if ua["achievement_id"] != achievement_id
        ]
        self.data["achievements"] = [a for a in self.data["achievements"] if a["id"] != achievement_id]
        self._save()
        return True

    def list_user_achievements(self, user_id):
        result = []
        for ua in self.data["user_achievements"]:
            if ua["user_id"] != user_id:
                continue
            ach = self._find("achievements", "id", ua["achievement_id"])
            if ach:
                view = copy.deepcopy(ach)
                view["unlocked_at"] = ua["unlocked_at"]
                view["ua_id"] = ua["id"]
                result.append(view)
        result.sort(key=lambda r: r.get("unlocked_at") or "", reverse=True)
        return result

    def unlock_achievement(self, user_id, achievement_id, unlocked_at=None):
        for ua in self.data["user_achievements"]:
            if ua["user_id"] == user_id and ua["achievement_id"] == achievement_id:
                return False
        self.data["user_achievements"].append({
            "id": self._next_id("user_achievements"), "user_id": user_id,
            "achievement_id": achievement_id, "unlocked_at": unlocked_at or now_str(),
        })
        self._save()
        return True

    def delete_user_achievement(self, user_id, achievement_id):
        before = len(self.data["user_achievements"])
        self.data["user_achievements"] = [
            ua for ua in self.data["user_achievements"]
            if not (ua["user_id"] == user_id and ua["achievement_id"] == achievement_id)
        ]
        if len(self.data["user_achievements"]) != before:
            self._save()
            return True
        return False

    # ------------------------------------------------------------------ 目标
    def create_goal(self, data):
        row = {
            "id": self._next_id("goals"), "user_id": data["user_id"], "period": data.get("period", "日"),
            "target_minutes": int(data.get("target_minutes", 120)), "note": data.get("note", ""),
            "created_at": data.get("created_at") or now_str(),
        }
        self.data["goals"].append(row)
        self._save()
        return copy.deepcopy(row)

    def get_goal(self, goal_id):
        row = self._find("goals", "id", goal_id)
        return copy.deepcopy(row) if row else None

    def list_goals(self, user_id=None, period=None, keyword=None):
        rows = self.data["goals"]
        if user_id is not None:
            rows = [r for r in rows if r["user_id"] == user_id]
        if period:
            rows = [r for r in rows if r["period"] == period]
        if keyword:
            rows = [r for r in rows if self._like(r.get("note"), keyword)]
        order = {"日": 0, "周": 1, "月": 2}
        rows = sorted(rows, key=lambda r: (order.get(r["period"], 9), -r["id"]))
        return copy.deepcopy(rows)

    def update_goal(self, goal_id, fields):
        row = self._find("goals", "id", goal_id)
        if row:
            for k in ("period", "target_minutes", "note"):
                if k in fields:
                    row[k] = fields[k]
            self._save()
        return self.get_goal(goal_id)

    def delete_goal(self, goal_id):
        if not self._find("goals", "id", goal_id):
            return False
        self.data["goals"] = [g for g in self.data["goals"] if g["id"] != goal_id]
        self._save()
        return True

    # ------------------------------------------------------------------ 数据管理
    def export_all(self):
        return {
            "version": 1, "exported_at": now_str(),
            "users": copy.deepcopy(self.data["users"]),
            "tasks": copy.deepcopy(self.data["tasks"]),
            "records": copy.deepcopy(self.data["records"]),
            "plants": copy.deepcopy(self.data["plants"]),
            "achievements": copy.deepcopy(self.data["achievements"]),
            "user_achievements": copy.deepcopy(self.data["user_achievements"]),
            "goals": copy.deepcopy(self.data["goals"]),
        }

    def clear_user_data(self, user_id):
        for t in ("user_achievements", "plants", "records", "goals", "tasks"):
            self.data[t] = [r for r in self.data[t] if r.get("user_id") != user_id]
        self._save()

    def clear_all(self):
        for t in ("user_achievements", "plants", "records", "goals", "tasks", "users"):
            self.data[t] = []
        self._save()


class MemoryStorage(JsonStorage):
    """内存存储：不读写磁盘，用于 MySQL 与 JSON 都不可用时兜底 / 单元测试。"""
    name = "内存"

    def __init__(self):
        super().__init__(None)