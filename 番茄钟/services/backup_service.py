# -*- coding: utf-8 -*-
"""数据管理模块的“备份”服务：备份的列表、新建、重命名、删除、恢复。

备份文件保存在 data/backups/ 目录下，索引文件为 data/backups/index.json。
owner=0 表示管理员的全库备份；owner>0 表示某个用户的个人备份。
"""
import json
import shutil
from datetime import datetime
from pathlib import Path

from config import BACKUP_DIR
from core.utils import now_str
from services.auth_service import ServiceError

TAGS = ["手动", "自动"]


class BackupService:
    def __init__(self, storage, data_service, backup_dir=None):
        self.storage = storage
        self.data_service = data_service
        self.dir = Path(backup_dir) if backup_dir else BACKUP_DIR
        self.dir.mkdir(parents=True, exist_ok=True)
        self.index_file = self.dir / "index.json"

    # ------------------------------------------------------------ 索引
    def _load_index(self):
        if self.index_file.exists():
            try:
                data = json.loads(self.index_file.read_text(encoding="utf-8"))
                return {"next_id": int(data.get("next_id", 1)), "items": data.get("items", [])}
            except Exception:
                pass
        return {"next_id": 1, "items": []}

    def _save_index(self, index):
        self.index_file.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")

    def _summary_text(self, payload):
        if payload.get("scope") == "full":
            return (f"{len(payload.get('users', []))} 用户 · {len(payload.get('tasks', []))} 任务 · "
                    f"{len(payload.get('records', []))} 记录 · {len(payload.get('plants', []))} 植物")
        return (f"{len(payload.get('tasks', []))} 任务 · {len(payload.get('records', []))} 记录 · "
                f"{len(payload.get('plants', []))} 植物 · {len(payload.get('goals', []))} 目标")

    # ------------------------------------------------------------ 增删改查
    def list_backups(self, owner=None, keyword=None, tag=None):
        items = self._load_index()["items"]
        if owner is not None:
            items = [b for b in items if b.get("owner") == owner]
        if keyword:
            kw = keyword.lower()
            items = [b for b in items if kw in (b.get("name") or "").lower() or kw in (b.get("summary") or "").lower()]
        if tag:
            items = [b for b in items if b.get("tag") == tag]
        items = sorted(items, key=lambda b: (b.get("created_at") or "", b.get("id") or 0), reverse=True)
        return items

    def create_backup(self, owner=0, name=None, tag="手动"):
        """owner=0 新建全库备份；owner>0 新建该用户的个人备份。"""
        if tag not in TAGS:
            tag = "手动"
        payload = self.data_service.export_all() if owner == 0 else self.data_service.export_user(owner)
        index = self._load_index()
        bid = index["next_id"]
        index["next_id"] = bid + 1
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"backup_{bid:04d}_{ts}.json"
        path = self.dir / filename
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        created_at = now_str()
        default_name = f"{'全库' if owner == 0 else '个人'}备份 {created_at[:16]}"
        entry = {
            "id": bid, "name": (name or "").strip() or default_name, "tag": tag,
            "owner": int(owner), "filename": filename, "created_at": created_at,
            "size_kb": max(1, round(path.stat().st_size / 1024)),
            "summary": self._summary_text(payload),
        }
        index["items"].append(entry)
        self._save_index(index)
        return entry

    def rename_backup(self, backup_id, new_name):
        new_name = (new_name or "").strip()
        if not new_name:
            raise ServiceError("备份名称不能为空")
        index = self._load_index()
        for b in index["items"]:
            if b["id"] == backup_id:
                b["name"] = new_name[:50]
                self._save_index(index)
                return b
        raise ServiceError("备份不存在")

    def delete_backup(self, backup_id):
        index = self._load_index()
        target = next((b for b in index["items"] if b["id"] == backup_id), None)
        if not target:
            raise ServiceError("备份不存在")
        path = self.dir / target["filename"]
        try:
            if path.exists():
                path.unlink()
        except OSError:
            pass
        index["items"] = [b for b in index["items"] if b["id"] != backup_id]
        self._save_index(index)
        return True

    def restore_backup(self, backup_id):
        index = self._load_index()
        target = next((b for b in index["items"] if b["id"] == backup_id), None)
        if not target:
            raise ServiceError("备份不存在")
        path = self.dir / target["filename"]
        if not path.exists():
            raise ServiceError("备份文件已丢失，无法恢复")
        payload = json.loads(path.read_text(encoding="utf-8"))
        if target.get("owner", 0) == 0 or payload.get("scope") == "full":
            return self.data_service.import_all(payload, replace=True)
        return self.data_service.import_user(target["owner"], payload, replace=True)

    def read_payload(self, backup_id):
        index = self._load_index()
        target = next((b for b in index["items"] if b["id"] == backup_id), None)
        if not target:
            raise ServiceError("备份不存在")
        return json.loads((self.dir / target["filename"]).read_text(encoding="utf-8"))