# -*- coding: utf-8 -*-
"""专注花园服务：植物的增删改查与统计。

植物状态：生长中 / 已成熟 / 已枯萎。
- 专注完成 → 生成一棵“已成熟”的植物；
- 放弃 / 分心超时 → 生成一棵“已枯萎”的植物（进度按已专注比例保留）。
"""
import random

from core.defaults import SPECIES_LIST
from core.utils import now_str
from services.auth_service import ServiceError

STAGES = ["生长中", "已成熟", "已枯萎"]


class GardenService:
    def __init__(self, storage):
        self.storage = storage

    def list_plants(self, user_id, keyword=None, stage=None, species=None):
        return self.storage.list_plants(user_id=user_id, keyword=keyword, stage=stage, species=species)

    def get_plant(self, user_id, plant_id):
        plant = self.storage.get_plant(plant_id)
        if not plant or plant["user_id"] != user_id:
            raise ServiceError("植物不存在或无权访问")
        return plant

    def _auto_name(self, user_id, species):
        count = len(self.storage.list_plants(user_id=user_id)) + 1
        return f"{species} #{count}"

    def add_plant(self, user_id, name=None, species="多肉", stage="已成熟", progress=100, note="", record_id=None,
                  planted_at=None):
        if species not in SPECIES_LIST:
            species = SPECIES_LIST[0]
        if stage not in STAGES:
            raise ServiceError("植物状态不合法")
        try:
            progress = max(0, min(100, int(progress)))
        except (TypeError, ValueError):
            progress = 100
        return self.storage.create_plant({
            "user_id": user_id, "record_id": record_id,
            "name": (name or "").strip() or self._auto_name(user_id, species),
            "species": species, "stage": stage, "progress": progress,
            "planted_at": planted_at or now_str(), "note": (note or "").strip(),
        })

    def create_for_record(self, user_id, record_id, stage, progress, planted_at=None, note="", species=None):
        """番茄钟结束后自动种下一棵植物（由 PomodoroService 调用）。"""
        species = species or random.choice(SPECIES_LIST)
        return self.add_plant(user_id, name=None, species=species, stage=stage, progress=progress,
                              note=note, record_id=record_id, planted_at=planted_at)

    def update_plant(self, user_id, plant_id, **fields):
        self.get_plant(user_id, plant_id)
        data = {}
        if "name" in fields and fields["name"] is not None:
            name = fields["name"].strip()
            if not name:
                raise ServiceError("植物名称不能为空")
            data["name"] = name
        if "species" in fields and fields["species"]:
            if fields["species"] not in SPECIES_LIST:
                raise ServiceError("植物品种不合法")
            data["species"] = fields["species"]
        if "stage" in fields and fields["stage"]:
            if fields["stage"] not in STAGES:
                raise ServiceError("植物状态不合法")
            data["stage"] = fields["stage"]
        if "progress" in fields and fields["progress"] is not None:
            try:
                data["progress"] = max(0, min(100, int(fields["progress"])))
            except (TypeError, ValueError):
                raise ServiceError("生长进度必须是 0~100 的整数")
        if "note" in fields and fields["note"] is not None:
            data["note"] = fields["note"].strip()
        if data:
            self.storage.update_plant(plant_id, data)
        return self.storage.get_plant(plant_id)

    def delete_plant(self, user_id, plant_id):
        self.get_plant(user_id, plant_id)
        return self.storage.delete_plant(plant_id)

    def stats(self, user_id):
        plants = self.storage.list_plants(user_id=user_id)
        return {
            "total": len(plants),
            "mature": sum(1 for p in plants if p["stage"] == "已成熟"),
            "growing": sum(1 for p in plants if p["stage"] == "生长中"),
            "withered": sum(1 for p in plants if p["stage"] == "已枯萎"),
        }