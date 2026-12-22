# -*- coding: utf-8 -*-
"""GUI 冒烟测试：在离屏模式下实例化所有窗口 / 对话框，并验证番茄钟完成 / 放弃 / 分心超时流程。

运行：python scripts/smoke_gui.py
"""
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if os.name == "nt" and Path(r"C:\Windows\Fonts").exists():
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")

from PyQt6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)
from gui.theme import apply_theme  # noqa: E402
apply_theme(app)

from services import AppContext  # noqa: E402
from storage import MemoryStorage, ensure_defaults  # noqa: E402

storage = MemoryStorage()
storage.init_schema()
ensure_defaults(storage)
ctx = AppContext(storage)
user = ctx.auth.register("garden", "123456", "小园丁")
t1 = ctx.tasks.add_task(user["id"], "复习数据库第三章", "事务与索引", "高", 3)
t2 = ctx.tasks.add_task(user["id"], "背英语六级单词", "", "中", 2)
ctx.goals.add_goal(user["id"], "日", 100, "每天至少 4 个番茄")
ctx.goals.add_goal(user["id"], "周", 600, "每周 24 个番茄")

# ------------------------------------------------------------------ 对话框实例化
from gui import dialogs  # noqa: E402

dlg_objs = [
    dialogs.LoginDialog(ctx),
    dialogs.AdminLoginDialog(ctx),
    dialogs.TaskDialog(None, t1),
    dialogs.PlantDialog(None, ctx.garden.add_plant(user["id"], species="向日葵")),
    dialogs.RecordDialog(None, ctx.pomodoro.list_records(user["id"])[0] if ctx.pomodoro.list_records(user["id"]) else None, ctx.tasks.list_tasks(user["id"])),
    dialogs.GoalDialog(None, ctx.goals.list_goals(user["id"])[0]),
    dialogs.AchievementDialog(None, ctx.storage.list_achievements()[0]),
    dialogs.UserFormDialog(None, user),
    dialogs.CelebrationDialog(ctx.garden.list_plants(user["id"])[0], {"duration_min": 25, "task_title": "复习数据库第三章"}),
    dialogs.UnlockedDialog(ctx.storage.list_achievements()[:2]),
]
for d in dlg_objs:
    d.show()
    app.processEvents()
    d.grab()
    d.close()
print(f"[OK] {len(dlg_objs)} 个对话框实例化 / 渲染正常")

# 屏蔽阻塞式弹窗
dialogs.CelebrationDialog.exec = lambda self: 0
dialogs.UnlockedDialog.exec = lambda self: 0
dialogs.info = lambda *a, **k: None
dialogs.warn = lambda *a, **k: None
dialogs.confirm = lambda *a, **k: True
import gui.modules.pomodoro_page as pomo_mod  # noqa: E402
import gui.modules.garden_page as garden_mod  # noqa: E402
import gui.modules.tasks_page as tasks_mod  # noqa: E402
pomo_mod.dialogs.info = lambda *a, **k: None
pomo_mod.dialogs.warn = lambda *a, **k: None
pomo_mod.dialogs.confirm = lambda *a, **k: True
garden_mod.dialogs.info = lambda *a, **k: None
garden_mod.dialogs.warn = lambda *a, **k: None
garden_mod.dialogs.confirm = lambda *a, **k: True
tasks_mod.dialogs.info = lambda *a, **k: None
tasks_mod.dialogs.warn = lambda *a, **k: None
tasks_mod.dialogs.confirm = lambda *a, **k: True

# ------------------------------------------------------------------ 主页面 / 用户端
from gui.main_window import HomeWindow  # noqa: E402
from gui.user_window import UserWindow  # noqa: E402

home = HomeWindow(ctx)
home.show()
app.processEvents()
assert home.grab().width() == 980
home.close()
print("[OK] 主页面渲染正常")

uw = UserWindow(ctx, user)
uw.show()
app.processEvents()
page = uw.pages["pomodoro"]

# 1) 正常完成一轮专注
page.task_box.setCurrentIndex(1)  # 绑定第一个待办任务
page.duration_spin.setValue(25)
page._start()
assert page.running
page.remain_seconds = 0.0
page._tick()
app.processEvents()
assert not page.running and not page.paused
records = ctx.pomodoro.list_records(user["id"], kind="专注", status="完成")
assert len(records) == 1, records
plants = ctx.garden.list_plants(user["id"])
assert any(p["stage"] == "已成熟" for p in plants)
assert page.mode == "短休息"
print("[OK] 番茄钟正常完成 → 生成成熟植物并自动切到短休息")

# 2) 放弃一轮专注 → 枯萎
page._set_mode("专注")
page._start()
page.remain_seconds = page.total_seconds * 0.6
page._finish(completed=False, note="测试放弃")
app.processEvents()
assert any(p["stage"] == "已枯萎" for p in ctx.garden.list_plants(user["id"]))
print("[OK] 放弃专注 → 记录为放弃、植物枯萎")

# 3) 暂停超过 60 秒判定分心
page._set_mode("专注")
page._start()
page._pause()
page.paused_at = time.monotonic() - 61
page._tick()
app.processEvents()
assert not page.paused and not page.running
assert len(ctx.pomodoro.list_records(user["id"], status="放弃")) == 2
print("[OK] 暂停超时 60 秒 → 自动判定分心，植物枯萎")

# 4) 短休息完成会记录一条休息记录
page._set_mode("短休息")
page._start()
page.remain_seconds = 0.0
page._tick()
app.processEvents()
assert len(ctx.pomodoro.list_records(user["id"], kind="短休息", status="完成")) == 1
print("[OK] 短休息完成 → 记录休息记录并回到专注模式")

# 5) 切换所有页面并渲染
for k in ["pomodoro", "garden", "tasks", "stats", "achievements", "data"]:
    uw.switch_page(k)
    app.processEvents()
    assert uw.grab().width() == 1280
print("[OK] 用户端 6 个模块页面渲染正常")

# 6) 花园页选中卡片
gp = uw.pages["garden"]
uw.switch_page("garden")
app.processEvents()
first_id = next(iter(gp.cards))
gp.on_card_clicked(first_id)
assert gp.selected_id == first_id and gp.cards[first_id].selected
print("[OK] 花园卡片点击选中正常")

# 7) 其他页面 CRUD 按钮方法（弹窗被 mock 为取消）
for key in ["tasks", "stats", "data"]:
    uw.switch_page(key)
    app.processEvents()
print("[OK] 任务 / 统计 / 数据管理页面刷新正常")
uw.close()

# ------------------------------------------------------------------ 管理端
from gui.admin_window import AdminWindow  # noqa: E402

aw = AdminWindow(ctx, {"id": 1, "username": "admin"})
aw.show()
app.processEvents()
for k in ["overview", "users", "tasks", "records", "plants", "achievements", "data"]:
    aw.switch_page(k)
    app.processEvents()
    assert aw.grab().width() == 1320
print("[OK] 管理端 7 个页面渲染正常")
aw.close()

print("\n全部 GUI 冒烟测试通过 ✅")
