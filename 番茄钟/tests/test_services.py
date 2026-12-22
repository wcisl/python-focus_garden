# -*- coding: utf-8 -*-
"""业务层单元测试：覆盖内存存储、JSON 文件存储与 MySQL 存储三种实现。

运行：python -m unittest tests.test_services -v
"""
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from config import DB_CONFIG
from core.utils import hash_password, now_str
from services import AppContext, ServiceError
from storage import MySQLStorage, JsonStorage, MemoryStorage, create_storage, ensure_defaults


def make_ctx(storage=None):
    storage = storage or MemoryStorage()
    storage.init_schema()
    ensure_defaults(storage)
    return AppContext(storage)


def dt_str(days_ago=0, hour=9, minute=0):
    d = datetime.now().replace(hour=hour, minute=minute, second=0, microsecond=0) - timedelta(days=days_ago)
    return d.strftime("%Y-%m-%d %H:%M:%S")


class TestAuth(unittest.TestCase):
    def setUp(self):
        self.ctx = make_ctx()

    def test_register_and_login(self):
        u = self.ctx.auth.register("alice", "123456", "爱丽丝")
        self.assertEqual(u["username"], "alice")
        self.assertEqual(u["nickname"], "爱丽丝")
        self.assertNotIn("password", u)
        self.assertEqual(self.ctx.auth.login("alice", "123456")["id"], u["id"])
        with self.assertRaises(ServiceError):
            self.ctx.auth.login("alice", "wrong")
        with self.assertRaises(ServiceError):
            self.ctx.auth.register("alice", "654321")
        with self.assertRaises(ServiceError):
            self.ctx.auth.register("bob", "123")
        with self.assertRaises(ServiceError):
            self.ctx.auth.register("x" * 30, "123456")

    def test_admin_login_and_defaults(self):
        admin = self.ctx.auth.admin_login("admin", "admin123")
        self.assertEqual(admin["username"], "admin")
        with self.assertRaises(ServiceError):
            self.ctx.auth.admin_login("admin", "bad")
        self.assertEqual(len(self.ctx.achievements.list_all()), 10)

    def test_change_password(self):
        u = self.ctx.auth.register("carol", "123456")
        with self.assertRaises(ServiceError):
            self.ctx.auth.change_password(u["id"], "bad", "abcdef")
        self.ctx.auth.change_password(u["id"], "123456", "abcdef")
        self.ctx.auth.login("carol", "abcdef")


class TestTaskAndPomodoro(unittest.TestCase):
    def setUp(self):
        self.ctx = make_ctx()
        self.user = self.ctx.auth.register("u1", "123456", "小U")

    def test_task_crud_and_filter(self):
        t1 = self.ctx.tasks.add_task(self.user["id"], "复习数据库", "第三章", "高", 3)
        t2 = self.ctx.tasks.add_task(self.user["id"], "背英语单词", "", "低", 1)
        self.assertEqual(len(self.ctx.tasks.list_tasks(self.user["id"])), 2)
        self.assertEqual(self.ctx.tasks.list_tasks(self.user["id"], keyword="数据")[0]["id"], t1["id"])
        self.assertEqual(self.ctx.tasks.list_tasks(self.user["id"], priority="低")[0]["id"], t2["id"])
        with self.assertRaises(ServiceError):
            self.ctx.tasks.add_task(self.user["id"], "   ")
        updated = self.ctx.tasks.update_task(self.user["id"], t1["id"], status="已完成")
        self.assertIsNotNone(updated["completed_at"])
        self.assertEqual(self.ctx.tasks.list_tasks(self.user["id"], status="已完成")[0]["id"], t1["id"])
        reopened = self.ctx.tasks.update_task(self.user["id"], t1["id"], status="待办")
        self.assertIsNone(reopened["completed_at"])
        self.ctx.tasks.delete_task(self.user["id"], t2["id"])
        self.assertEqual(len(self.ctx.tasks.list_tasks(self.user["id"])), 1)

    def test_complete_focus_creates_plant_and_binds_task(self):
        t = self.ctx.tasks.add_task(self.user["id"], "写实验报告", "", "中", 2)
        res = self.ctx.pomodoro.complete_focus(self.user["id"], t["id"], 25, started_at=dt_str(0, 9), species="向日葵")
        self.assertEqual(res["record"]["status"], "完成")
        self.assertEqual(res["plant"]["stage"], "已成熟")
        self.assertEqual(res["plant"]["species"], "向日葵")
        self.assertEqual(res["plant"]["record_id"], res["record"]["id"])
        self.assertEqual(self.ctx.storage.get_task(t["id"])["status"], "进行中")
        self.assertEqual([a["code"] for a in res["unlocked"]], ["first_sprout"])
        tasks = self.ctx.tasks.list_tasks(self.user["id"])
        self.assertEqual(tasks[0]["pomodoro_done"], 1)
        self.assertEqual(tasks[0]["pomodoro_left"], 1)
        # 25 分钟专注生成植物 + 解锁徽章
        self.assertEqual(len(self.ctx.garden.list_plants(self.user["id"])), 1)
        # 重复检测不应重复解锁
        self.assertEqual(self.ctx.achievements.check_and_unlock(self.user["id"]), [])

    def test_abandon_focus_withers_plant(self):
        res = self.ctx.pomodoro.abandon_focus(self.user["id"], None, 25, elapsed_min=10, species="玫瑰")
        self.assertEqual(res["record"]["status"], "放弃")
        self.assertEqual(res["plant"]["stage"], "已枯萎")
        self.assertEqual(res["plant"]["progress"], 40)
        # 放弃不计入统计时长，也不会解锁“初芽”
        s = self.ctx.stats.summary(self.user["id"])
        self.assertEqual(s["total_minutes"], 0)
        self.assertEqual(s["total_plants"], 1)
        self.assertEqual(s["withered_plants"], 1)

    def test_record_crud_search_filter_and_cascade(self):
        r1 = self.ctx.pomodoro.add_record(self.user["id"], kind="专注", duration_min=25, note="高数极限")["record"]
        r2 = self.ctx.pomodoro.add_record(self.user["id"], kind="短休息", duration_min=5, note="喝水")["record"]
        self.assertEqual(len(self.ctx.pomodoro.list_records(self.user["id"])), 2)
        self.assertEqual(len(self.ctx.pomodoro.list_records(self.user["id"], kind="专注")), 1)
        self.assertEqual(self.ctx.pomodoro.list_records(self.user["id"], keyword="极限")[0]["id"], r1["id"])
        self.assertEqual(self.ctx.pomodoro.list_records(self.user["id"], status="完成")[0]["id"], r2["id"])
        self.ctx.pomodoro.update_record(self.user["id"], r1["id"], note="改备注", duration_min=30)
        self.assertEqual(self.ctx.storage.get_record(r1["id"])["note"], "改备注")
        self.assertEqual(self.ctx.storage.get_record(r1["id"])["duration_min"], 30)
        # 删除记录时，关联植物一并删除
        self.assertEqual(len(self.ctx.garden.list_plants(self.user["id"])), 1)
        self.ctx.pomodoro.delete_record(self.user["id"], r1["id"])
        self.assertEqual(len(self.ctx.garden.list_plants(self.user["id"])), 0)
        with self.assertRaises(ServiceError):
            self.ctx.pomodoro.update_record(self.user["id"], 9999, note="x")
        # 非本人不能访问
        other = self.ctx.auth.register("u2", "123456")
        with self.assertRaises(ServiceError):
            self.ctx.pomodoro.get_record(other["id"], r2["id"])

    def test_update_record_status_syncs_plant(self):
        res = self.ctx.pomodoro.add_record(self.user["id"], kind="专注", duration_min=25, status="放弃")
        rid = res["record"]["id"]
        pid = res["plant"]["id"]
        self.assertEqual(self.ctx.storage.get_plant(pid)["stage"], "已枯萎")
        self.ctx.pomodoro.update_record(self.user["id"], rid, status="完成")
        self.assertEqual(self.ctx.storage.get_plant(pid)["stage"], "已成熟")
        self.assertEqual(self.ctx.storage.get_plant(pid)["progress"], 100)


class TestGardenGoalsStatsAchievements(unittest.TestCase):
    def setUp(self):
        self.ctx = make_ctx()
        self.user = self.ctx.auth.register("u1", "123456", "小U")
        self.uid = self.user["id"]

    def test_garden_crud_and_filters(self):
        p1 = self.ctx.garden.add_plant(self.uid, name="小绿", species="多肉", stage="生长中", progress=30, note="书桌")
        p2 = self.ctx.garden.add_plant(self.uid, species="仙人掌")
        self.assertEqual(len(self.ctx.garden.list_plants(self.uid)), 2)
        self.assertEqual(self.ctx.garden.list_plants(self.uid, stage="生长中")[0]["id"], p1["id"])
        self.assertEqual(self.ctx.garden.list_plants(self.uid, species="仙人掌")[0]["id"], p2["id"])
        self.assertEqual(self.ctx.garden.list_plants(self.uid, keyword="书桌")[0]["id"], p1["id"])
        self.ctx.garden.update_plant(self.uid, p1["id"], name="大绿", progress=80)
        self.assertEqual(self.ctx.garden.get_plant(self.uid, p1["id"])["name"], "大绿")
        self.ctx.garden.delete_plant(self.uid, p2["id"])
        st = self.ctx.garden.stats(self.uid)
        self.assertEqual(st["total"], 1)
        self.assertEqual(st["growing"], 1)

    def test_goals_crud_and_progress(self):
        g = self.ctx.goals.add_goal(self.uid, "日", 50, "每日目标")
        self.ctx.goals.add_goal(self.uid, "周", 500, "每周")
        self.assertEqual(len(self.ctx.goals.list_goals(self.uid, period="日")), 1)
        self.assertEqual(len(self.ctx.goals.list_goals(self.uid, keyword="每周")), 1)
        self.ctx.pomodoro.complete_focus(self.uid, None, 25)
        self.ctx.pomodoro.complete_focus(self.uid, None, 25)
        prog = {p["period"]: p for p in self.ctx.stats.goal_progress(self.uid)}
        self.assertEqual(prog["日"]["current_minutes"], 50)
        self.assertEqual(prog["日"]["percent"], 100)
        self.assertEqual(prog["周"]["current_minutes"], 50)
        self.ctx.goals.update_goal(self.uid, g["id"], target_minutes=100)
        self.assertEqual(self.ctx.goals.get_goal(self.uid, g["id"])["target_minutes"], 100)
        with self.assertRaises(ServiceError):
            self.ctx.goals.add_goal(self.uid, "年", 100)
        self.ctx.goals.delete_goal(self.uid, g["id"])
        self.assertEqual(len(self.ctx.goals.list_goals(self.uid, period="日")), 0)

    def test_stats_streak_and_heatmap(self):
        # 连续 5 天（含今天），每天 2 个番茄；另加 10 天前的 1 个
        for ago in range(0, 5):
            for k in range(2):
                self.ctx.pomodoro.complete_focus(self.uid, None, 25, started_at=dt_str(ago, 9 + k))
        self.ctx.pomodoro.complete_focus(self.uid, None, 25, started_at=dt_str(10, 9))
        s = self.ctx.stats.summary(self.uid)
        self.assertEqual(s["streak"], 5)
        self.assertEqual(s["today_count"], 2)
        self.assertEqual(s["today_minutes"], 50)
        self.assertEqual(s["total_count"], 11)
        self.assertEqual(s["total_minutes"], 275)
        self.assertEqual(s["active_days"], 6)
        self.assertEqual(s["best_streak"], 5)
        bars = self.ctx.stats.daily_bars(self.uid, 7)
        self.assertEqual(len(bars), 7)
        self.assertEqual(bars[-1]["minutes"], 50)
        hm = self.ctx.stats.heatmap(self.uid, 16)
        self.assertEqual(len(hm["cells"]), 16)
        self.assertTrue(all(len(w) == 7 for w in hm["cells"]))
        flat = [c for w in hm["cells"] for c in w]
        today_cell = [c for c in flat if c["date"] == date.today().strftime("%Y-%m-%d")][0]
        self.assertEqual(today_cell["minutes"], 50)
        self.assertEqual(today_cell["level"], 2)

    def test_achievement_unlock_rules(self):
        # 连续 3 天 + 每天 8 个番茄 → 触发 三日不辍 / 番茄收割机 / 深度专注 / 初芽 / 小园丁
        for ago in range(0, 3):
            for k in range(8):
                self.ctx.pomodoro.complete_focus(self.uid, None, 30, started_at=dt_str(ago, 9),
                                                 ended_at=dt_str(ago, 9 + 1))
        codes = {ua["code"] for ua in self.ctx.storage.list_user_achievements(self.uid)}
        for c in ("first_sprout", "little_gardener", "three_days", "tomato_harvester", "deep_focus"):
            self.assertIn(c, codes)
        self.assertNotIn("seven_days", codes)
        self.assertNotIn("focus_master", codes)

    def test_achievement_early_bird_and_night_owl(self):
        self.ctx.pomodoro.complete_focus(self.uid, None, 25, started_at=dt_str(0, 7), ended_at=dt_str(0, 7))
        self.ctx.pomodoro.complete_focus(self.uid, None, 25, started_at=dt_str(0, 22), ended_at=dt_str(0, 23))
        codes = {ua["code"] for ua in self.ctx.storage.list_user_achievements(self.uid)}
        self.assertIn("early_bird", codes)
        self.assertIn("night_owl", codes)

    def test_achievement_admin_crud(self):
        a = self.ctx.achievements.add_achievement("custom_50", "焦点新星", "累计 50 个番茄", "⭐", "total_focus", 50)
        self.assertEqual(a["code"], "custom_50")
        with self.assertRaises(ServiceError):
            self.ctx.achievements.add_achievement("custom_50", "重复", "", "⭐", "total_focus", 1)
        with self.assertRaises(ServiceError):
            self.ctx.achievements.add_achievement("Bad Code", "x", "", "⭐", "total_focus", 1)
        self.ctx.achievements.update_achievement(a["id"], name="焦点之星", threshold=20)
        self.assertEqual(self.ctx.storage.get_achievement(a["id"])["name"], "焦点之星")
        found = self.ctx.achievements.list_all(keyword="焦点")
        self.assertEqual(found[0]["unlocked_users"], 0)
        self.assertEqual(found[0]["condition_label"], "累计完成番茄数")
        self.ctx.achievements.delete_achievement(a["id"])
        self.assertIsNone(self.ctx.storage.get_achievement(a["id"]))


class TestDataAndBackup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ctx = make_ctx(JsonStorage(Path(self.tmp.name) / "store.json"))
        self.user = self.ctx.auth.register("u1", "123456", "小U")
        self.uid = self.user["id"]
        self.ctx.backup.dir = Path(self.tmp.name) / "backups"
        self.ctx.backup.dir.mkdir(parents=True, exist_ok=True)
        self.ctx.backup.index_file = self.ctx.backup.dir / "index.json"

    def tearDown(self):
        self.tmp.cleanup()

    def _seed(self):
        t = self.ctx.tasks.add_task(self.uid, "任务A", "描述", "高", 2)
        self.ctx.pomodoro.complete_focus(self.uid, t["id"], 25, started_at=dt_str(0, 9), species="竹子")
        self.ctx.goals.add_goal(self.uid, "日", 100, "目标")

    def test_export_import_replace(self):
        self._seed()
        payload = self.ctx.data.export_user(self.uid)
        self.assertEqual(len(payload["tasks"]), 1)
        self.assertEqual(len(payload["records"]), 1)
        self.assertEqual(len(payload["plants"]), 1)
        self.assertIn("first_sprout", payload["achievements"])
        self.ctx.data.clear_user(self.uid)
        self.assertEqual(self.ctx.data.summary(self.uid)["tasks"], 0)
        counts = self.ctx.data.import_user(self.uid, payload, replace=True)
        self.assertEqual(counts["tasks"], 1)
        self.assertEqual(counts["records"], 1)
        self.assertEqual(counts["plants"], 1)
        self.assertEqual(counts["goals"], 1)
        rec = self.ctx.pomodoro.list_records(self.uid)[0]
        self.assertEqual(rec["task_title"], "任务A")
        plant = self.ctx.garden.list_plants(self.uid)[0]
        self.assertEqual(plant["record_id"], rec["id"])
        self.assertEqual(plant["species"], "竹子")
        with self.assertRaises(ServiceError):
            self.ctx.data.import_user(self.uid, {"foo": 1})

    def test_full_export_import_all(self):
        self._seed()
        full = self.ctx.data.export_all()
        self.ctx.data.clear_all()
        self.assertEqual(self.ctx.data.summary()["users"], 0)
        res = self.ctx.data.import_all(full, replace=True)
        self.assertEqual(res["users"], 1)
        self.assertEqual(res["records"], 1)
        u = self.ctx.storage.get_user_by_username("u1")
        self.assertIsNotNone(u)
        self.assertEqual(len(self.ctx.pomodoro.list_records(u["id"])), 1)
        self.assertEqual(self.ctx.garden.list_plants(u["id"])[0]["species"], "竹子")
        self.assertTrue(self.ctx.storage.list_user_achievements(u["id"]))

    def test_backup_lifecycle(self):
        self._seed()
        b = self.ctx.backup.create_backup(owner=self.uid, name="期末备份", tag="手动")
        self.assertEqual(len(self.ctx.backup.list_backups(owner=self.uid)), 1)
        self.assertEqual(len(self.ctx.backup.list_backups(owner=self.uid, keyword="期末")), 1)
        self.assertEqual(len(self.ctx.backup.list_backups(owner=self.uid, tag="自动")), 0)
        self.ctx.backup.rename_backup(b["id"], "期末备份-改")
        self.assertEqual(self.ctx.backup.list_backups(owner=self.uid)[0]["name"], "期末备份-改")
        self.ctx.data.clear_user(self.uid)
        self.assertEqual(len(self.ctx.garden.list_plants(self.uid)), 0)
        self.ctx.backup.restore_backup(b["id"])
        self.assertEqual(len(self.ctx.garden.list_plants(self.uid)), 1)
        self.assertEqual(len(self.ctx.pomodoro.list_records(self.uid)), 1)
        self.ctx.backup.delete_backup(b["id"])
        self.assertEqual(len(self.ctx.backup.list_backups(owner=self.uid)), 0)

    def test_json_file_persists(self):
        self._seed()
        path = self.ctx.storage.path
        ctx2 = AppContext(JsonStorage(path))
        ctx2.storage.init_schema()
        self.assertEqual(len(ctx2.storage.list_tasks()), 1)
        self.assertEqual(ctx2.auth.login("u1", "123456")["id"], self.uid)

    def test_fallback_when_mysql_unavailable(self):
        storage, notice = create_storage(mode="auto",
                                         db_config={"host": "127.0.0.1", "port": 1, "user": "x", "password": "x",
                                                    "database": "x", "charset": "utf8mb4"},
                                         json_file=Path(self.tmp.name) / "fallback.json")
        self.assertEqual(storage.name, "JSON")
        self.assertIn("已自动降级", notice)


class TestMySQLStorage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cfg = dict(DB_CONFIG)
        cfg["database"] = "focus_garden_test"
        try:
            cls.storage = MySQLStorage(cfg)
        except Exception as exc:
            raise unittest.SkipTest(f"本地 MySQL 不可用：{exc}")
        cls.storage.init_schema()
        cls.storage.clear_all()
        cls.ctx = AppContext(cls.storage)
        ensure_defaults(cls.storage)

    @classmethod
    def tearDownClass(cls):
        try:
            cls.storage._exec("DROP DATABASE IF EXISTS focus_garden_test")
            cls.storage.close()
        except Exception:
            pass

    def test_mysql_full_flow(self):
        ctx = self.ctx
        u = ctx.auth.register("mysql_u", "123456", "MySQL测试")
        t = ctx.tasks.add_task(u["id"], "MySQL任务", "", "高", 2)
        res = ctx.pomodoro.complete_focus(u["id"], t["id"], 25, started_at=dt_str(0, 9), species="郁金香")
        self.assertEqual(res["plant"]["species"], "郁金香")
        self.assertEqual([a["code"] for a in res["unlocked"]], ["first_sprout"])
        rid = res["record"]["id"]
        self.assertEqual(ctx.pomodoro.list_records(u["id"], keyword="MySQL任务")[0]["id"], rid)
        self.assertEqual(ctx.pomodoro.list_records(u["id"], date_from=date.today().strftime("%Y-%m-%d"),
                                                  date_to=date.today().strftime("%Y-%m-%d"))[0]["id"], rid)
        self.assertEqual(ctx.tasks.list_tasks(u["id"], keyword="MySQL")[0]["pomodoro_done"], 1)
        self.assertEqual(ctx.garden.list_plants(u["id"], keyword="郁金香")[0]["record_id"], rid)
        g = ctx.goals.add_goal(u["id"], "周", 300, "周目标")
        self.assertEqual(ctx.stats.goal_progress(u["id"])[0]["id"], g["id"])
        ctx.pomodoro.update_record(u["id"], rid, note="已修改")
        self.assertEqual(ctx.pomodoro.get_record(u["id"], rid)["note"], "已修改")
        self.assertEqual(len(ctx.achievements.list_for_user(u["id"], state="已解锁")), 1)
        # 导出 → 清空 → 导入
        payload = ctx.data.export_user(u["id"])
        ctx.data.clear_user(u["id"])
        self.assertEqual(ctx.data.summary(u["id"])["records"], 0)
        ctx.data.import_user(u["id"], payload, replace=True)
        self.assertEqual(ctx.data.summary(u["id"])["records"], 1)
        self.assertEqual(ctx.data.summary(u["id"])["plants"], 1)
        # 删除植物 / 删除记录级联
        pid = ctx.garden.list_plants(u["id"])[0]["id"]
        ctx.garden.update_plant(u["id"], pid, stage="已枯萎")
        self.assertEqual(ctx.garden.get_plant(u["id"], pid)["stage"], "已枯萎")
        ctx.pomodoro.delete_record(u["id"], ctx.pomodoro.list_records(u["id"])[0]["id"])
        self.assertEqual(len(ctx.garden.list_plants(u["id"])), 0)
        ctx.tasks.delete_task(u["id"], ctx.tasks.list_tasks(u["id"])[0]["id"])
        self.assertEqual(ctx.tasks.list_tasks(u["id"]), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)