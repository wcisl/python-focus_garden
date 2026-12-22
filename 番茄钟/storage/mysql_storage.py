# -*- coding: utf-8 -*-
"""MySQL 存储实现：使用 PyMySQL 连接本地 MySQL，表结构与 sql/schema.sql 保持一致。"""
from datetime import datetime

import pymysql
from pymysql.cursors import DictCursor

from core.utils import now_str, to_str
from storage.base import Storage


def _norm(row):
    """把 Row 中的 datetime 统一转成字符串，保证与 JSON 存储返回格式一致。"""
    if row is None:
        return None
    out = {}
    for k, v in row.items():
        out[k] = to_str(v) if isinstance(v, datetime) else v
    return out


class MySQLStorage(Storage):
    name = "MySQL"

    def __init__(self, db_config: dict):
        self.cfg = dict(db_config)
        self.db_name = self.cfg.pop("database", "focus_garden")
        # 先不指定数据库连接，方便自动建库
        self.conn = pymysql.connect(**self.cfg, autocommit=True, cursorclass=DictCursor, connect_timeout=3)
        self._create_database()

    # ------------------------------------------------------------------ 基础
    def _create_database(self):
        with self.conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{self.db_name}` "
                "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            self.conn.select_db(self.db_name)

    def _exec(self, sql, args=None):
        with self.conn.cursor() as cur:
            cur.execute(sql, args or ())
            return cur.rowcount, cur.lastrowid

    def _query(self, sql, args=None):
        with self.conn.cursor() as cur:
            cur.execute(sql, args or ())
            return [_norm(r) for r in cur.fetchall()]

    def _one(self, sql, args=None):
        rows = self._query(sql, args)
        return rows[0] if rows else None

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass

    # ------------------------------------------------------------------ 建表
    def init_schema(self):
        ddls = [
            """CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(30) NOT NULL UNIQUE,
                password VARCHAR(64) NOT NULL,
                nickname VARCHAR(30) DEFAULT '',
                created_at DATETIME NOT NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
            """CREATE TABLE IF NOT EXISTS admins (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(30) NOT NULL UNIQUE,
                password VARCHAR(64) NOT NULL,
                created_at DATETIME NOT NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
            """CREATE TABLE IF NOT EXISTS tasks (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                title VARCHAR(100) NOT NULL,
                description VARCHAR(255) DEFAULT '',
                priority ENUM('高','中','低') NOT NULL DEFAULT '中',
                status ENUM('待办','进行中','已完成') NOT NULL DEFAULT '待办',
                est_pomodoros INT NOT NULL DEFAULT 1,
                created_at DATETIME NOT NULL,
                completed_at DATETIME NULL,
                CONSTRAINT fk_tasks_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                INDEX idx_tasks_user_status (user_id, status)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
            """CREATE TABLE IF NOT EXISTS pomodoro_records (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                task_id INT NULL,
                kind ENUM('专注','短休息','长休息') NOT NULL DEFAULT '专注',
                duration_min INT NOT NULL DEFAULT 25,
                status ENUM('完成','放弃') NOT NULL DEFAULT '完成',
                started_at DATETIME NOT NULL,
                ended_at DATETIME NULL,
                note VARCHAR(255) DEFAULT '',
                CONSTRAINT fk_records_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                CONSTRAINT fk_records_task FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE SET NULL,
                INDEX idx_records_user_time (user_id, started_at),
                INDEX idx_records_task (task_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
            """CREATE TABLE IF NOT EXISTS plants (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                record_id INT NULL,
                name VARCHAR(50) NOT NULL,
                species VARCHAR(20) NOT NULL DEFAULT '多肉',
                stage ENUM('生长中','已成熟','已枯萎') NOT NULL DEFAULT '已成熟',
                progress INT NOT NULL DEFAULT 100,
                planted_at DATETIME NOT NULL,
                note VARCHAR(255) DEFAULT '',
                CONSTRAINT fk_plants_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                CONSTRAINT fk_plants_record FOREIGN KEY (record_id) REFERENCES pomodoro_records(id) ON DELETE CASCADE,
                INDEX idx_plants_user (user_id),
                INDEX idx_plants_record (record_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
            """CREATE TABLE IF NOT EXISTS achievements (
                id INT AUTO_INCREMENT PRIMARY KEY,
                code VARCHAR(30) NOT NULL UNIQUE,
                name VARCHAR(50) NOT NULL,
                description VARCHAR(200) DEFAULT '',
                icon VARCHAR(10) DEFAULT '🏅',
                condition_type VARCHAR(30) NOT NULL,
                threshold INT NOT NULL DEFAULT 1,
                created_at DATETIME NOT NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
            """CREATE TABLE IF NOT EXISTS user_achievements (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                achievement_id INT NOT NULL,
                unlocked_at DATETIME NOT NULL,
                CONSTRAINT fk_ua_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                CONSTRAINT fk_ua_ach FOREIGN KEY (achievement_id) REFERENCES achievements(id) ON DELETE CASCADE,
                UNIQUE KEY uk_user_achievement (user_id, achievement_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
            """CREATE TABLE IF NOT EXISTS goals (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                period ENUM('日','周','月') NOT NULL DEFAULT '日',
                target_minutes INT NOT NULL DEFAULT 120,
                note VARCHAR(100) DEFAULT '',
                created_at DATETIME NOT NULL,
                CONSTRAINT fk_goals_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                INDEX idx_goals_user (user_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
        ]
        for ddl in ddls:
            self._exec(ddl)

    # ------------------------------------------------------------------ 用户
    def create_user(self, username, password_hash, nickname=""):
        _, uid = self._exec(
            "INSERT INTO users(username, password, nickname, created_at) VALUES(%s,%s,%s,%s)",
            (username, password_hash, nickname or username, now_str()),
        )
        return self.get_user(uid)

    def get_user(self, user_id):
        return self._one("SELECT * FROM users WHERE id=%s", (user_id,))

    def get_user_by_username(self, username):
        return self._one("SELECT * FROM users WHERE username=%s", (username,))

    def list_users(self, keyword=None):
        if keyword:
            kw = f"%{keyword}%"
            return self._query(
                "SELECT * FROM users WHERE username LIKE %s OR nickname LIKE %s ORDER BY id",
                (kw, kw),
            )
        return self._query("SELECT * FROM users ORDER BY id")

    def update_user(self, user_id, **fields):
        allowed = {k: v for k, v in fields.items() if k in ("username", "password", "nickname")}
        if allowed:
            sets = ", ".join(f"{k}=%s" for k in allowed)
            self._exec(f"UPDATE users SET {sets} WHERE id=%s", (*allowed.values(), user_id))
        return self.get_user(user_id)

    def delete_user(self, user_id):
        for table in ("user_achievements", "plants", "pomodoro_records", "goals", "tasks"):
            self._exec(f"DELETE FROM {table} WHERE user_id=%s", (user_id,))
        count, _ = self._exec("DELETE FROM users WHERE id=%s", (user_id,))
        return count > 0

    # ------------------------------------------------------------------ 管理员
    def create_admin(self, username, password_hash):
        _, aid = self._exec(
            "INSERT INTO admins(username, password, created_at) VALUES(%s,%s,%s)",
            (username, password_hash, now_str()),
        )
        return self._one("SELECT * FROM admins WHERE id=%s", (aid,))

    def get_admin_by_username(self, username):
        return self._one("SELECT * FROM admins WHERE username=%s", (username,))

    # ------------------------------------------------------------------ 任务
    def create_task(self, data):
        _, tid = self._exec(
            """INSERT INTO tasks(user_id, title, description, priority, status, est_pomodoros, created_at, completed_at)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
            (data["user_id"], data["title"], data.get("description", ""), data.get("priority", "中"),
             data.get("status", "待办"), int(data.get("est_pomodoros", 1)),
             data.get("created_at") or now_str(), data.get("completed_at")),
        )
        return self.get_task(tid)

    def get_task(self, task_id):
        return self._one("SELECT * FROM tasks WHERE id=%s", (task_id,))

    def list_tasks(self, user_id=None, keyword=None, status=None, priority=None):
        sql, args = "SELECT * FROM tasks WHERE 1=1", []
        if user_id is not None:
            sql += " AND user_id=%s"
            args.append(user_id)
        if keyword:
            sql += " AND (title LIKE %s OR description LIKE %s)"
            args += [f"%{keyword}%", f"%{keyword}%"]
        if status:
            sql += " AND status=%s"
            args.append(status)
        if priority:
            sql += " AND priority=%s"
            args.append(priority)
        sql += " ORDER BY FIELD(status,'待办','进行中','已完成'), FIELD(priority,'高','中','低'), id DESC"
        return self._query(sql, args)

    def update_task(self, task_id, fields):
        allowed = {k: v for k, v in fields.items()
                   if k in ("title", "description", "priority", "status", "est_pomodoros", "completed_at")}
        if allowed:
            sets = ", ".join(f"{k}=%s" for k in allowed)
            self._exec(f"UPDATE tasks SET {sets} WHERE id=%s", (*allowed.values(), task_id))
        return self.get_task(task_id)

    def delete_task(self, task_id):
        self._exec("UPDATE pomodoro_records SET task_id=NULL WHERE task_id=%s", (task_id,))
        count, _ = self._exec("DELETE FROM tasks WHERE id=%s", (task_id,))
        return count > 0

    # ------------------------------------------------------------------ 记录
    def create_record(self, data):
        _, rid = self._exec(
            """INSERT INTO pomodoro_records(user_id, task_id, kind, duration_min, status, started_at, ended_at, note)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
            (data["user_id"], data.get("task_id"), data.get("kind", "专注"),
             int(data.get("duration_min", 25)), data.get("status", "完成"),
             data.get("started_at") or now_str(), data.get("ended_at") or now_str(),
             data.get("note", "")),
        )
        return self.get_record(rid)

    def get_record(self, record_id):
        return self._one(
            """SELECT r.*, t.title AS task_title FROM pomodoro_records r
               LEFT JOIN tasks t ON r.task_id=t.id WHERE r.id=%s""",
            (record_id,),
        )

    def list_records(self, user_id=None, keyword=None, status=None, kind=None,
                     date_from=None, date_to=None, task_id=None):
        sql = """SELECT r.*, t.title AS task_title FROM pomodoro_records r
                 LEFT JOIN tasks t ON r.task_id=t.id WHERE 1=1"""
        args = []
        if user_id is not None:
            sql += " AND r.user_id=%s"
            args.append(user_id)
        if keyword:
            sql += " AND (r.note LIKE %s OR t.title LIKE %s)"
            args += [f"%{keyword}%", f"%{keyword}%"]
        if status:
            sql += " AND r.status=%s"
            args.append(status)
        if kind:
            sql += " AND r.kind=%s"
            args.append(kind)
        if task_id is not None:
            sql += " AND r.task_id=%s"
            args.append(task_id)
        if date_from:
            sql += " AND r.started_at >= %s"
            args.append(f"{date_from} 00:00:00")
        if date_to:
            sql += " AND r.started_at <= %s"
            args.append(f"{date_to} 23:59:59")
        sql += " ORDER BY r.started_at DESC, r.id DESC"
        return self._query(sql, args)

    def update_record(self, record_id, fields):
        allowed = {k: v for k, v in fields.items()
                   if k in ("task_id", "kind", "duration_min", "status", "started_at", "ended_at", "note")}
        if allowed:
            sets = ", ".join(f"{k}=%s" for k in allowed)
            self._exec(f"UPDATE pomodoro_records SET {sets} WHERE id=%s", (*allowed.values(), record_id))
        return self.get_record(record_id)

    def delete_record(self, record_id):
        count, _ = self._exec("DELETE FROM pomodoro_records WHERE id=%s", (record_id,))
        return count > 0

    # ------------------------------------------------------------------ 植物
    def create_plant(self, data):
        _, pid = self._exec(
            """INSERT INTO plants(user_id, record_id, name, species, stage, progress, planted_at, note)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
            (data["user_id"], data.get("record_id"), data["name"], data.get("species", "多肉"),
             data.get("stage", "已成熟"), int(data.get("progress", 100)),
             data.get("planted_at") or now_str(), data.get("note", "")),
        )
        return self.get_plant(pid)

    def get_plant(self, plant_id):
        return self._one(
            """SELECT p.*, r.started_at AS record_time FROM plants p
               LEFT JOIN pomodoro_records r ON p.record_id=r.id WHERE p.id=%s""",
            (plant_id,),
        )

    def list_plants(self, user_id=None, keyword=None, stage=None, species=None):
        sql = """SELECT p.*, r.started_at AS record_time FROM plants p
                 LEFT JOIN pomodoro_records r ON p.record_id=r.id WHERE 1=1"""
        args = []
        if user_id is not None:
            sql += " AND p.user_id=%s"
            args.append(user_id)
        if keyword:
            sql += " AND (p.name LIKE %s OR p.species LIKE %s OR p.note LIKE %s)"
            args += [f"%{keyword}%"] * 3
        if stage:
            sql += " AND p.stage=%s"
            args.append(stage)
        if species:
            sql += " AND p.species=%s"
            args.append(species)
        sql += " ORDER BY p.planted_at DESC, p.id DESC"
        return self._query(sql, args)

    def update_plant(self, plant_id, fields):
        allowed = {k: v for k, v in fields.items()
                   if k in ("name", "species", "stage", "progress", "planted_at", "note")}
        if allowed:
            sets = ", ".join(f"{k}=%s" for k in allowed)
            self._exec(f"UPDATE plants SET {sets} WHERE id=%s", (*allowed.values(), plant_id))
        return self.get_plant(plant_id)

    def delete_plant(self, plant_id):
        count, _ = self._exec("DELETE FROM plants WHERE id=%s", (plant_id,))
        return count > 0

    # ------------------------------------------------------------------ 成就
    def create_achievement(self, data):
        _, aid = self._exec(
            """INSERT INTO achievements(code, name, description, icon, condition_type, threshold, created_at)
               VALUES(%s,%s,%s,%s,%s,%s,%s)""",
            (data["code"], data["name"], data.get("description", ""), data.get("icon", "🏅"),
             data["condition_type"], int(data.get("threshold", 1)), data.get("created_at") or now_str()),
        )
        return self.get_achievement(aid)

    def get_achievement(self, achievement_id):
        return self._one("SELECT * FROM achievements WHERE id=%s", (achievement_id,))

    def get_achievement_by_code(self, code):
        return self._one("SELECT * FROM achievements WHERE code=%s", (code,))

    def list_achievements(self, keyword=None):
        if keyword:
            kw = f"%{keyword}%"
            return self._query(
                "SELECT * FROM achievements WHERE code LIKE %s OR name LIKE %s OR description LIKE %s ORDER BY id",
                (kw, kw, kw),
            )
        return self._query("SELECT * FROM achievements ORDER BY id")

    def update_achievement(self, achievement_id, fields):
        allowed = {k: v for k, v in fields.items()
                   if k in ("code", "name", "description", "icon", "condition_type", "threshold")}
        if allowed:
            sets = ", ".join(f"{k}=%s" for k in allowed)
            self._exec(f"UPDATE achievements SET {sets} WHERE id=%s", (*allowed.values(), achievement_id))
        return self.get_achievement(achievement_id)

    def delete_achievement(self, achievement_id):
        self._exec("DELETE FROM user_achievements WHERE achievement_id=%s", (achievement_id,))
        count, _ = self._exec("DELETE FROM achievements WHERE id=%s", (achievement_id,))
        return count > 0

    def list_user_achievements(self, user_id):
        return self._query(
            """SELECT a.*, ua.unlocked_at, ua.id AS ua_id FROM user_achievements ua
               JOIN achievements a ON ua.achievement_id=a.id
               WHERE ua.user_id=%s ORDER BY ua.unlocked_at DESC""",
            (user_id,),
        )

    def unlock_achievement(self, user_id, achievement_id, unlocked_at=None):
        self._exec(
            "INSERT IGNORE INTO user_achievements(user_id, achievement_id, unlocked_at) VALUES(%s,%s,%s)",
            (user_id, achievement_id, unlocked_at or now_str()),
        )
        return True

    def delete_user_achievement(self, user_id, achievement_id):
        count, _ = self._exec(
            "DELETE FROM user_achievements WHERE user_id=%s AND achievement_id=%s",
            (user_id, achievement_id),
        )
        return count > 0

    # ------------------------------------------------------------------ 目标
    def create_goal(self, data):
        _, gid = self._exec(
            "INSERT INTO goals(user_id, period, target_minutes, note, created_at) VALUES(%s,%s,%s,%s,%s)",
            (data["user_id"], data.get("period", "日"), int(data.get("target_minutes", 120)),
             data.get("note", ""), data.get("created_at") or now_str()),
        )
        return self.get_goal(gid)

    def get_goal(self, goal_id):
        return self._one("SELECT * FROM goals WHERE id=%s", (goal_id,))

    def list_goals(self, user_id=None, period=None, keyword=None):
        sql, args = "SELECT * FROM goals WHERE 1=1", []
        if user_id is not None:
            sql += " AND user_id=%s"
            args.append(user_id)
        if period:
            sql += " AND period=%s"
            args.append(period)
        if keyword:
            sql += " AND note LIKE %s"
            args.append(f"%{keyword}%")
        sql += " ORDER BY FIELD(period,'日','周','月'), id DESC"
        return self._query(sql, args)

    def update_goal(self, goal_id, fields):
        allowed = {k: v for k, v in fields.items() if k in ("period", "target_minutes", "note")}
        if allowed:
            sets = ", ".join(f"{k}=%s" for k in allowed)
            self._exec(f"UPDATE goals SET {sets} WHERE id=%s", (*allowed.values(), goal_id))
        return self.get_goal(goal_id)

    def delete_goal(self, goal_id):
        count, _ = self._exec("DELETE FROM goals WHERE id=%s", (goal_id,))
        return count > 0

    # ------------------------------------------------------------------ 数据管理
    def export_all(self):
        return {
            "version": 1,
            "exported_at": now_str(),
            "users": self._query("SELECT * FROM users ORDER BY id"),
            "tasks": self._query("SELECT * FROM tasks ORDER BY id"),
            "records": self._query("SELECT * FROM pomodoro_records ORDER BY id"),
            "plants": self._query("SELECT * FROM plants ORDER BY id"),
            "achievements": self._query("SELECT * FROM achievements ORDER BY id"),
            "user_achievements": self._query("SELECT * FROM user_achievements ORDER BY id"),
            "goals": self._query("SELECT * FROM goals ORDER BY id"),
        }

    def clear_user_data(self, user_id):
        for table in ("user_achievements", "plants", "pomodoro_records", "goals", "tasks"):
            self._exec(f"DELETE FROM {table} WHERE user_id=%s", (user_id,))

    def clear_all(self):
        for table in ("user_achievements", "plants", "pomodoro_records", "goals", "tasks", "users"):
            self._exec(f"DELETE FROM {table}")