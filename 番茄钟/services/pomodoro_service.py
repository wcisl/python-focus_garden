# -*- coding: utf-8 -*-
"""番茄钟核心服务：专注记录 CRUD + “完成长植物 / 放弃就枯萎”的业务联动 + 成就检测。

GUI 的 QTimer 与 CLI 的倒计时都只负责“计时”，计时结束后统一调用这里的方法，
因此界面端与控制台端的行为完全一致。
"""
from datetime import datetime, timedelta

from core.utils import DT_FMT, now_str, to_dt
from services.achievement_service import AchievementService
from services.auth_service import ServiceError
from services.garden_service import GardenService

KINDS = ["专注", "短休息", "长休息"]
STATUSES = ["完成", "放弃"]


class PomodoroService:
    def __init__(self, storage):
        self.storage = storage
        self.garden = GardenService(storage)
        self.achievements = AchievementService(storage)

    # ------------------------------------------------------------ 查询
    def list_records(self, user_id, keyword=None, status=None, kind=None,
                     date_from=None, date_to=None, task_id=None):
        return self.storage.list_records(user_id=user_id, keyword=keyword, status=status, kind=kind,
                                         date_from=date_from, date_to=date_to, task_id=task_id)

    def get_record(self, user_id, record_id):
        record = self.storage.get_record(record_id)
        if not record or record["user_id"] != user_id:
            raise ServiceError("记录不存在或无权访问")
        return record

    # ------------------------------------------------------------ 内部工具
    def _check_task(self, user_id, task_id):
        if not task_id:
            return None
        task = self.storage.get_task(task_id)
        if not task or task["user_id"] != user_id:
            raise ServiceError("绑定的任务不存在或不属于当前用户")
        return task

    def _mark_task_progress(self, user_id, task_id):
        """完成一次专注后，把“待办”任务自动推进为“进行中”。"""
        if not task_id:
            return
        task = self.storage.get_task(task_id)
        if task and task["user_id"] == user_id and task["status"] == "待办":
            self.storage.update_task(task_id, {"status": "进行中"})

    # ------------------------------------------------------------ 新增（手动补录 / 计时完成）
    def add_record(self, user_id, task_id=None, kind="专注", duration_min=25, status="完成",
                   started_at=None, ended_at=None, note="", species=None):
        if kind not in KINDS:
            raise ServiceError("记录类型只能是 专注 / 短休息 / 长休息")
        if status not in STATUSES:
            raise ServiceError("记录状态只能是 完成 / 放弃")
        try:
            duration = int(duration_min)
        except (TypeError, ValueError):
            raise ServiceError("时长必须是正整数（分钟）")
        if duration < 1 or duration > 600:
            raise ServiceError("时长需要在 1~600 分钟之间")
        self._check_task(user_id, task_id)
        started_at = started_at or now_str()
        if ended_at is None:
            st = to_dt(started_at) or datetime.now()
            ended_at = (st + timedelta(minutes=duration)).strftime(DT_FMT)

        record = self.storage.create_record({
            "user_id": user_id, "task_id": task_id, "kind": kind, "duration_min": duration,
            "status": status, "started_at": started_at, "ended_at": ended_at, "note": (note or "").strip(),
        })
        plant, unlocked = None, []
        if kind == "专注":
            if status == "完成":
                plant = self.garden.create_for_record(user_id, record["id"], "已成熟", 100,
                                                      started_at, note, species)
                self._mark_task_progress(user_id, task_id)
                unlocked = self.achievements.check_and_unlock(user_id)
            else:
                plant = self.garden.create_for_record(user_id, record["id"], "已枯萎", 0,
                                                      started_at, note, species)
        return {"record": record, "plant": plant, "unlocked": unlocked}

    def complete_focus(self, user_id, task_id=None, duration_min=25, started_at=None,
                       ended_at=None, note="", species=None):
        """专注倒计时结束：记为完成，长出一棵成熟的植物，并检测成就。"""
        return self.add_record(user_id, task_id=task_id, kind="专注", duration_min=duration_min,
                               status="完成", started_at=started_at, ended_at=ended_at,
                               note=note, species=species)

    def abandon_focus(self, user_id, task_id=None, duration_min=25, elapsed_min=0,
                      started_at=None, note="", species=None, ended_at=None):
        """中途放弃 / 分心超时：记为放弃，植物按已投入比例枯萎。"""
        try:
            total = max(1, int(duration_min))
        except (TypeError, ValueError):
            total = 25
        progress = int(max(0, min(100, round(float(elapsed_min) * 100 / total))))
        result = self.add_record(user_id, task_id=task_id, kind="专注", duration_min=total,
                                 status="放弃", started_at=started_at,
                                 ended_at=ended_at or now_str(),
                                 note=note or "中途放弃", species=species)
        if result["plant"]:
            result["plant"] = self.storage.update_plant(result["plant"]["id"], {"progress": progress}) \
                or result["plant"]
        return result

    # ------------------------------------------------------------ 修改 / 删除
    def update_record(self, user_id, record_id, **fields):
        record = self.get_record(user_id, record_id)
        data = {}
        if "task_id" in fields:
            task_id = fields["task_id"] or None
            self._check_task(user_id, task_id)
            data["task_id"] = task_id
        if "kind" in fields and fields["kind"]:
            if fields["kind"] not in KINDS:
                raise ServiceError("记录类型不合法")
            data["kind"] = fields["kind"]
        if "duration_min" in fields and fields["duration_min"] is not None:
            try:
                duration = int(fields["duration_min"])
            except (TypeError, ValueError):
                raise ServiceError("时长必须是整数")
            if duration < 1 or duration > 600:
                raise ServiceError("时长需要在 1~600 分钟之间")
            data["duration_min"] = duration
        if "status" in fields and fields["status"]:
            if fields["status"] not in STATUSES:
                raise ServiceError("记录状态不合法")
            data["status"] = fields["status"]
        if "note" in fields and fields["note"] is not None:
            data["note"] = fields["note"].strip()
        if "started_at" in fields and fields["started_at"]:
            if not to_dt(fields["started_at"]):
                raise ServiceError("开始时间格式应为 YYYY-MM-DD HH:MM:SS")
            data["started_at"] = fields["started_at"]
        if data:
            self.storage.update_record(record_id, data)

        updated = self.storage.get_record(record_id)
        # 记录状态被手动修正时，同步植物状态
        new_kind = updated["kind"]
        new_status = updated["status"]
        if new_kind == "专注":
            plants = [p for p in self.storage.list_plants(user_id=user_id) if p.get("record_id") == record_id]
            if new_status == "完成" and not plants:
                self.garden.create_for_record(user_id, record_id, "已成熟", 100,
                                              updated["started_at"], updated.get("note", ""))
                self._mark_task_progress(user_id, updated.get("task_id"))
            elif new_status == "完成":
                for p in plants:
                    self.storage.update_plant(p["id"], {"stage": "已成熟", "progress": 100})
            elif new_status == "放弃":
                for p in plants:
                    self.storage.update_plant(p["id"], {"stage": "已枯萎"})
            self.achievements.check_and_unlock(user_id)
        elif new_kind in ("短休息", "长休息"):
            for p in self.storage.list_plants(user_id=user_id):
                if p.get("record_id") == record_id:
                    self.storage.delete_plant(p["id"])
        return self.storage.get_record(record_id)

    def delete_record(self, user_id, record_id):
        self.get_record(user_id, record_id)
        return self.storage.delete_record(record_id)