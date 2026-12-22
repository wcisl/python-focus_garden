# -*- coding: utf-8 -*-
"""统一存储抽象接口：MySQL / JSON / 内存三种实现都遵循这一套方法。

Service 层只依赖 Storage 接口，因此底层从 MySQL 降级到 JSON 或内存时，
上层业务代码完全不用改动。
"""
from abc import ABC, abstractmethod


class Storage(ABC):
    # 存储显示名称：MySQL / JSON / 内存
    name = "base"

    @abstractmethod
    def init_schema(self):
        """初始化表结构 / 数据文件。"""

    def close(self):
        """释放连接。"""

    # ------------------------- 用户 -------------------------
    @abstractmethod
    def create_user(self, username, password_hash, nickname=""):
        """新增用户，返回用户字典。"""

    @abstractmethod
    def get_user(self, user_id):
        """按主键查询用户。"""

    @abstractmethod
    def get_user_by_username(self, username):
        """按用户名查询用户。"""

    @abstractmethod
    def list_users(self, keyword=None):
        """用户列表，keyword 模糊匹配用户名 / 昵称。"""

    @abstractmethod
    def update_user(self, user_id, **fields):
        """修改用户字段（username/password/nickname）。"""

    @abstractmethod
    def delete_user(self, user_id):
        """删除用户及其全部关联数据。"""

    # ------------------------- 管理员 -------------------------
    @abstractmethod
    def create_admin(self, username, password_hash):
        """新增管理员。"""

    @abstractmethod
    def get_admin_by_username(self, username):
        """按用户名查询管理员。"""

    # ------------------------- 待办任务 -------------------------
    @abstractmethod
    def create_task(self, data: dict):
        """新增任务。"""

    @abstractmethod
    def get_task(self, task_id):
        """查询单个任务。"""

    @abstractmethod
    def list_tasks(self, user_id=None, keyword=None, status=None, priority=None):
        """任务列表，支持用户 / 关键词 / 状态 / 优先级筛选。"""

    @abstractmethod
    def update_task(self, task_id, fields: dict):
        """修改任务。"""

    @abstractmethod
    def delete_task(self, task_id):
        """删除任务（关联记录的 task_id 置空）。"""

    # ------------------------- 番茄记录 -------------------------
    @abstractmethod
    def create_record(self, data: dict):
        """新增番茄记录。"""

    @abstractmethod
    def get_record(self, record_id):
        """查询单条记录（附带 task_title）。"""

    @abstractmethod
    def list_records(self, user_id=None, keyword=None, status=None, kind=None,
                     date_from=None, date_to=None, task_id=None):
        """记录列表，支持多条件筛选（时间范围为 YYYY-MM-DD）。"""

    @abstractmethod
    def update_record(self, record_id, fields: dict):
        """修改记录。"""

    @abstractmethod
    def delete_record(self, record_id):
        """删除记录（关联植物级联删除）。"""

    # ------------------------- 花园植物 -------------------------
    @abstractmethod
    def create_plant(self, data: dict):
        """新增植物。"""

    @abstractmethod
    def get_plant(self, plant_id):
        """查询单棵植物。"""

    @abstractmethod
    def list_plants(self, user_id=None, keyword=None, stage=None, species=None):
        """植物列表，支持关键词 / 状态 / 品种筛选。"""

    @abstractmethod
    def update_plant(self, plant_id, fields: dict):
        """修改植物。"""

    @abstractmethod
    def delete_plant(self, plant_id):
        """删除植物。"""

    # ------------------------- 成就 -------------------------
    @abstractmethod
    def create_achievement(self, data: dict):
        """新增徽章定义。"""

    @abstractmethod
    def get_achievement(self, achievement_id):
        """查询徽章。"""

    @abstractmethod
    def get_achievement_by_code(self, code):
        """按编码查询徽章。"""

    @abstractmethod
    def list_achievements(self, keyword=None):
        """徽章列表。"""

    @abstractmethod
    def update_achievement(self, achievement_id, fields: dict):
        """修改徽章。"""

    @abstractmethod
    def delete_achievement(self, achievement_id):
        """删除徽章（同时删除用户解锁记录）。"""

    @abstractmethod
    def list_user_achievements(self, user_id):
        """查询用户已解锁的徽章（附带 unlocked_at）。"""

    @abstractmethod
    def unlock_achievement(self, user_id, achievement_id, unlocked_at=None):
        """为用户解锁徽章（重复解锁忽略）。"""

    @abstractmethod
    def delete_user_achievement(self, user_id, achievement_id):
        """撤销用户某个徽章。"""

    # ------------------------- 专注目标 -------------------------
    @abstractmethod
    def create_goal(self, data: dict):
        """新增目标。"""

    @abstractmethod
    def get_goal(self, goal_id):
        """查询目标。"""

    @abstractmethod
    def list_goals(self, user_id=None, period=None, keyword=None):
        """目标列表。"""

    @abstractmethod
    def update_goal(self, goal_id, fields: dict):
        """修改目标。"""

    @abstractmethod
    def delete_goal(self, goal_id):
        """删除目标。"""

    # ------------------------- 数据管理 -------------------------
    @abstractmethod
    def export_all(self):
        """导出全库数据为字典。"""

    @abstractmethod
    def clear_user_data(self, user_id):
        """清空某个用户的业务数据（保留账号）。"""

    @abstractmethod
    def clear_all(self):
        """清空全库业务数据（保留管理员与默认徽章）。"""