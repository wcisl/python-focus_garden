# -*- coding: utf-8 -*-
"""认证服务：用户注册 / 登录、管理员登录、用户账号管理（管理端使用）。"""
from core.utils import hash_password, verify_password, now_str


class ServiceError(Exception):
    """业务校验异常：统一由界面层捕获并弹出提示。"""


class AuthService:
    def __init__(self, storage):
        self.storage = storage

    # ------------------------------------------------------------ 用户端
    def register(self, username, password, nickname=""):
        username = (username or "").strip()
        password = password or ""
        if len(username) < 2 or len(username) > 20:
            raise ServiceError("用户名长度需要在 2~20 个字符之间")
        if len(password) < 6:
            raise ServiceError("密码至少需要 6 位")
        if self.storage.get_user_by_username(username):
            raise ServiceError("该用户名已被注册，请换一个试试")
        user = self.storage.create_user(username, hash_password(password), (nickname or "").strip() or username)
        return self._safe_user(user)

    def login(self, username, password):
        username = (username or "").strip()
        user = self.storage.get_user_by_username(username)
        if not user or not verify_password(password or "", user["password"]):
            raise ServiceError("用户名或密码错误")
        return self._safe_user(user)

    def change_password(self, user_id, old_password, new_password):
        user = self.storage.get_user(user_id)
        if not user:
            raise ServiceError("用户不存在")
        if not verify_password(old_password or "", user["password"]):
            raise ServiceError("原密码不正确")
        if len(new_password or "") < 6:
            raise ServiceError("新密码至少需要 6 位")
        self.storage.update_user(user_id, password=hash_password(new_password))
        return True

    # ------------------------------------------------------------ 管理端
    def admin_login(self, username, password):
        username = (username or "").strip()
        admin = self.storage.get_admin_by_username(username)
        if not admin or not verify_password(password or "", admin["password"]):
            raise ServiceError("管理员账号或密码错误")
        return {"id": admin["id"], "username": admin["username"]}

    def list_users(self, keyword=None):
        users = self.storage.list_users(keyword)
        result = []
        for u in users:
            uid = u["id"]
            result.append({
                "id": uid, "username": u["username"], "nickname": u.get("nickname") or "",
                "created_at": u["created_at"],
                "task_count": len(self.storage.list_tasks(user_id=uid)),
                "record_count": len(self.storage.list_records(user_id=uid, kind="专注", status="完成")),
                "plant_count": len(self.storage.list_plants(user_id=uid)),
            })
        return result

    def admin_add_user(self, username, password, nickname=""):
        user = self.register(username, password, nickname)
        return self._safe_user(user)

    def admin_update_user(self, user_id, nickname=None, new_password=None, username=None):
        user = self.storage.get_user(user_id)
        if not user:
            raise ServiceError("用户不存在")
        fields = {}
        if username is not None and username.strip() and username.strip() != user["username"]:
            if self.storage.get_user_by_username(username.strip()):
                raise ServiceError("用户名已存在")
            fields["username"] = username.strip()
        if nickname is not None:
            fields["nickname"] = nickname.strip() or user["username"]
        if new_password:
            if len(new_password) < 6:
                raise ServiceError("新密码至少需要 6 位")
            fields["password"] = hash_password(new_password)
        if fields:
            self.storage.update_user(user_id, **fields)
        return self._safe_user(self.storage.get_user(user_id))

    def admin_delete_user(self, user_id):
        return self.storage.delete_user(user_id)

    def get_user(self, user_id):
        return self._safe_user(self.storage.get_user(user_id))

    @staticmethod
    def _safe_user(user):
        if not user:
            return None
        return {"id": user["id"], "username": user["username"],
                "nickname": user.get("nickname") or user["username"], "created_at": user["created_at"]}