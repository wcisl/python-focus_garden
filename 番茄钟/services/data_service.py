# -*- coding: utf-8 -*-
"""数据管理服务：全库 / 个人数据导出、导入、清空、统计概览。"""
import json
from datetime import datetime

from config import DB_CONFIG
from core.defaults import CONDITION_TYPES, SPECIES_LIST
from core.utils import DT_FMT, hash_password, now_str, to_str
from services.auth_service import ServiceError

MAX_IMPORT_RECORDS = 5000


class DataService:
    def __init__(self, storage):
        self.storage = storage

    # ------------------------------------------------------------ 概览
    def summary(self, user_id=None):
        if user_id is None:
            users = self.storage.list_users()
            return {
                "storage": self.storage.name, "db_name": DB_CONFIG.get("database", ""),
                "users": len(users),
                "admins": 1,
                "tasks": len(self.storage.list_tasks()),
                "records": len(self.storage.list_records()),
                "plants": len(self.storage.list_plants()),
                "achievements": len(self.storage.list_achievements()),
                "goals": len(self.storage.list_goals()),
            }
        return {
            "storage": self.storage.name,
            "tasks": len(self.storage.list_tasks(user_id=user_id)),
            "records": len(self.storage.list_records(user_id=user_id)),
            "plants": len(self.storage.list_plants(user_id=user_id)),
            "achievements": len(self.storage.list_user_achievements(user_id=user_id)),
            "goals": len(self.storage.list_goals(user_id=user_id)),
        }

    # ------------------------------------------------------------ 导出
    def export_user(self, user_id):
        user = self.storage.get_user(user_id)
        if not user:
            raise ServiceError("用户不存在")
        unlocked = self.storage.list_user_achievements(user_id)
        return {
            "version": 1, "scope": "user", "exported_at": now_str(),
            "owner": {"username": user["username"], "nickname": user.get("nickname") or ""},
            "tasks": self.storage.list_tasks(user_id=user_id),
            "records": [dict(r, task_id=r.get("task_id")) for r in self.storage.list_records(user_id=user_id)],
            "plants": self.storage.list_plants(user_id=user_id),
            "goals": self.storage.list_goals(user_id=user_id),
            "achievements": [a["code"] for a in unlocked],
        }

    def export_all(self):
        payload = self.storage.export_all()
        payload["scope"] = "full"
        return payload

    def export_to_file(self, path, user_id=None):
        payload = self.export_all() if user_id is None else self.export_user(user_id)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return payload

    def export_records_csv(self, path, user_id):
        """把当前用户的番茄记录导出为 CSV（Excel 可直接打开）。"""
        records = self.storage.list_records(user_id=user_id)
        lines = ["ID,开始时间,结束时间,类型,时长(分钟),状态,绑定任务,备注"]
        for r in records:
            note = (r.get("note") or "").replace('"', '""')
            task = (r.get("task_title") or "").replace('"', '""')
            lines.append(f'{r["id"]},{r["started_at"]},{r.get("ended_at") or ""},{r["kind"]},'
                         f'{r["duration_min"]},{r["status"]},"{task}","{note}"')
        with open(path, "w", encoding="utf-8-sig") as f:
            f.write("\n".join(lines))
        return len(records)

    # ------------------------------------------------------------ 导入
    def import_from_file(self, path, user_id=None, replace=False):
        try:
            with open(path, "r", encoding="utf-8") as f:
                payload = json.load(f)
        except Exception as exc:
            raise ServiceError(f"无法读取导入文件：{exc}")
        if user_id is None:
            return self.import_all(payload, replace=replace)
        return self.import_user(user_id, payload, replace=replace)

    def import_user(self, user_id, payload, replace=False):
        if not isinstance(payload, dict):
            raise ServiceError("导入失败：文件内容不是有效的 JSON 对象")
        if not any(k in payload for k in ("tasks", "records", "plants", "goals", "achievements")):
            raise ServiceError("导入失败：缺少 tasks / records / plants / goals / achievements 字段")
        records_in = payload.get("records", []) or []
        if len(records_in) > MAX_IMPORT_RECORDS:
            raise ServiceError(f"导入失败：单次最多导入 {MAX_IMPORT_RECORDS} 条记录")
        if replace:
            self.storage.clear_user_data(user_id)

        counts = {"tasks": 0, "records": 0, "plants": 0, "goals": 0, "achievements": 0}
        task_map, record_map = {}, {}

        for t in payload.get("tasks", []) or []:
            title = str(t.get("title") or "").strip()
            if not title:
                continue
            task = self.storage.create_task({
                "user_id": user_id, "title": title[:100],
                "description": str(t.get("description") or ""),
                "priority": t.get("priority") if t.get("priority") in ("高", "中", "低") else "中",
                "status": t.get("status") if t.get("status") in ("待办", "进行中", "已完成") else "待办",
                "est_pomodoros": max(1, self._to_int(t.get("est_pomodoros"), 1)),
                "created_at": to_str(t.get("created_at")) or now_str(),
                "completed_at": to_str(t.get("completed_at")) or None,
            })
            if t.get("id") is not None:
                task_map[t["id"]] = task["id"]
            counts["tasks"] += 1

        for r in records_in:
            kind = r.get("kind") if r.get("kind") in ("专注", "短休息", "长休息") else "专注"
            status = r.get("status") if r.get("status") in ("完成", "放弃") else "完成"
            duration = min(600, max(1, self._to_int(r.get("duration_min"), 25)))
            started = to_str(r.get("started_at")) or now_str()
            rec = self.storage.create_record({
                "user_id": user_id, "task_id": task_map.get(r.get("task_id")),
                "kind": kind, "duration_min": duration, "status": status,
                "started_at": started,
                "ended_at": to_str(r.get("ended_at")) or started,
                "note": str(r.get("note") or "")[:255],
            })
            if r.get("id") is not None:
                record_map[r["id"]] = rec["id"]
            counts["records"] += 1

        for p in payload.get("plants", []) or []:
            species = p.get("species") if p.get("species") in SPECIES_LIST else SPECIES_LIST[0]
            stage = p.get("stage") if p.get("stage") in ("生长中", "已成熟", "已枯萎") else "已成熟"
            self.storage.create_plant({
                "user_id": user_id, "record_id": record_map.get(p.get("record_id")),
                "name": str(p.get("name") or f"{species}（导入）")[:50], "species": species,
                "stage": stage, "progress": max(0, min(100, self._to_int(p.get("progress"), 100))),
                "planted_at": to_str(p.get("planted_at")) or now_str(),
                "note": str(p.get("note") or "")[:255],
            })
            counts["plants"] += 1

        for g in payload.get("goals", []) or []:
            self.storage.create_goal({
                "user_id": user_id,
                "period": g.get("period") if g.get("period") in ("日", "周", "月") else "日",
                "target_minutes": max(1, self._to_int(g.get("target_minutes"), 120)),
                "note": str(g.get("note") or "")[:100],
                "created_at": to_str(g.get("created_at")) or now_str(),
            })
            counts["goals"] += 1

        for code in payload.get("achievements", []) or []:
            ach = self.storage.get_achievement_by_code(code)
            if ach and self.storage.unlock_achievement(user_id, ach["id"], now_str()):
                counts["achievements"] += 1
        return counts

    def import_all(self, payload, replace=True):
        if not isinstance(payload, dict) or "users" not in payload:
            raise ServiceError("导入失败：全库备份文件缺少 users 字段")
        if replace:
            self.storage.clear_all()

        # 1) 恢复徽章定义（按 code 去重）
        old_ach_to_code = {}
        for a in payload.get("achievements", []) or []:
            if not a.get("code") or a.get("condition_type") not in CONDITION_TYPES:
                continue
            existing = self.storage.get_achievement_by_code(a["code"])
            fields = {
                "name": str(a.get("name") or a["code"])[:50],
                "description": str(a.get("description") or "")[:200],
                "icon": str(a.get("icon") or "🏅")[:4],
                "condition_type": a["condition_type"],
                "threshold": max(1, self._to_int(a.get("threshold"), 1)),
            }
            if existing:
                self.storage.update_achievement(existing["id"], fields)
                old_ach_to_code[a.get("id")] = a["code"]
            else:
                created = self.storage.create_achievement(dict(fields, code=a["code"],
                                                               created_at=to_str(a.get("created_at")) or now_str()))
                old_ach_to_code[a.get("id")] = created["code"]

        ua_by_user = {}
        for ua in payload.get("user_achievements", []) or []:
            code = old_ach_to_code.get(ua.get("achievement_id"))
            if code:
                ua_by_user.setdefault(ua.get("user_id"), []).append(code)

        total = {"users": 0, "tasks": 0, "records": 0, "plants": 0, "goals": 0, "achievements": 0}
        for u in payload.get("users", []) or []:
            username = str(u.get("username") or "").strip()
            if not username:
                continue
            existing = self.storage.get_user_by_username(username)
            if existing:
                uid = existing["id"]
            else:
                user = self.storage.create_user(
                    username, str(u.get("password") or hash_password("123456")),
                    str(u.get("nickname") or username),
                )
                uid = user["id"]
                total["users"] += 1
            old_uid = u.get("id")
            sub = {
                "tasks": [t for t in payload.get("tasks", []) if t.get("user_id") == old_uid],
                # 记录 / 植物里的 user_id 已经在导出时写入；这里按 user_id 归属拆分
                "records": [r for r in payload.get("records", []) if r.get("user_id") == old_uid],
                "plants": [p for p in payload.get("plants", []) if p.get("user_id") == old_uid],
                "goals": [g for g in payload.get("goals", []) if g.get("user_id") == old_uid],
                "achievements": ua_by_user.get(old_uid, []),
            }
            # 只导入原始字段，避免旧主键干扰
            sub["tasks"] = [{k: v for k, v in t.items() if k in (
                "id", "title", "description", "priority", "status", "est_pomodoros", "created_at", "completed_at")}
                for t in sub["tasks"]]
            sub["records"] = [{k: v for k, v in r.items() if k in (
                "id", "task_id", "kind", "duration_min", "status", "started_at", "ended_at", "note")}
                for r in sub["records"]]
            sub["plants"] = [{k: v for k, v in p.items() if k in (
                "record_id", "name", "species", "stage", "progress", "planted_at", "note")}
                for p in sub["plants"]]
            sub["goals"] = [{k: v for k, v in g.items() if k in (
                "period", "target_minutes", "note", "created_at")} for g in sub["goals"]]
            counts = self.import_user(uid, sub, replace=False)
            for k in ("tasks", "records", "plants", "goals", "achievements"):
                total[k] += counts[k]
        return total

    # ------------------------------------------------------------ 清空
    def clear_user(self, user_id):
        self.storage.clear_user_data(user_id)

    def clear_all(self):
        self.storage.clear_all()

    @staticmethod
    def _to_int(value, default):
        try:
            return int(value)
        except (TypeError, ValueError):
            return default