# -*- coding: utf-8 -*-
"""生成实训报告用的全部界面截图与数据库展示图（离屏渲染，不弹出窗口）。

前置：已执行 python scripts/seed_demo.py 生成演示数据。
输出：docs/images/*.png
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if os.name == "nt" and Path(r"C:\Windows\Fonts").exists():
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import (QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QTableWidget,
                             QTableWidgetItem, QVBoxLayout, QWidget)  # noqa: E402

app = QApplication(sys.argv)
from gui.theme import apply_theme  # noqa: E402
apply_theme(app)

from services import AppContext  # noqa: E402
from storage import create_storage  # noqa: E402

OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)

storage, notice = create_storage()
assert storage.name == "MySQL", f"截图前请确保 MySQL 可用（当前 {storage.name}: {notice}）"
ctx = AppContext(storage, notice)
user = ctx.auth.login("garden", "123456")
admin = {"id": 1, "username": "admin"}


def wait(ms=80):
    for _ in range(3):
        app.processEvents()
    QTest.qWait(ms)
    app.processEvents()


def grab(widget, name, w=None, h=None):
    if w and h:
        widget.resize(w, h)
    widget.show()
    wait()
    pm = widget.grab()
    path = OUT / name
    pm.save(str(path))
    print(f"  saved {name}  {pm.width()}x{pm.height()}")
    return path


print("1) 主页面 / 登录注册")
from gui.main_window import HomeWindow  # noqa: E402
home = HomeWindow(ctx)
grab(home, "fig_home.png")
home.close()

from gui import dialogs  # noqa: E402
dlg = dialogs.LoginDialog(ctx)
grab(dlg, "fig_login.png")
dlg.tabs.setCurrentIndex(1)
grab(dlg, "fig_register.png")
dlg.close()

adlg = dialogs.AdminLoginDialog(ctx)
grab(adlg, "fig_admin_login.png")
adlg.close()

print("2) 用户端 6 个模块")
from gui.user_window import UserWindow  # noqa: E402
uw = UserWindow(ctx, user)
uw.resize(1280, 840)
uw.show()
wait()

uw.switch_page("pomodoro")
wait()
grab(uw, "fig_pomodoro.png")

# 计时进行中的状态（模拟已过 9 分 30 秒）
page = uw.pages["pomodoro"]
page._start()
page.remain_seconds = 15 * 60 + 30
page.last_mono = __import__("time").monotonic()
page._update_ring()
wait()
grab(uw, "fig_pomodoro_running.png")
page.timer.stop()
page.running = False
page.paused = False
page.remain_seconds = float(page.total_seconds)
page.started_at = None
page._update_controls()
page._set_mode("专注")
wait()

for key, fname in [("garden", "fig_garden.png"), ("tasks", "fig_tasks.png"), ("stats", "fig_stats.png"),
                   ("achievements", "fig_achievements.png"), ("data", "fig_data.png")]:
    uw.switch_page(key)
    wait(150)
    grab(uw, fname)

print("3) 弹窗")
plants = ctx.garden.list_plants(user["id"], species="向日葵", stage="已成熟")
plant = plants[0]
rec = {"duration_min": 25, "task_title": "完成 Python 实训报告"}
cel = dialogs.CelebrationDialog(plant, rec)
grab(cel, "fig_celebration.png")
cel.close()

all_ach = {a["name"]: a for a in ctx.achievements.list_for_user(user["id"])}
unlocked_sample = [dict(all_ach["七日之约"], unlocked_at="2026-12-21 16:05:00"),
                   dict(all_ach["番茄收割机"], unlocked_at="2026-12-18 16:10:00")]
unl = dialogs.UnlockedDialog(unlocked_sample)
grab(unl, "fig_unlocked.png")
unl.close()

tdlg = dialogs.TaskDialog(None, ctx.tasks.list_tasks(user["id"])[0])
grab(tdlg, "fig_task_dialog.png")
tdlg.close()

uw._closing_by_controller = True
uw.close()

print("4) 管理端 7 个页面")
from gui.admin_window import AdminWindow  # noqa: E402
aw = AdminWindow(ctx, admin)
aw.resize(1320, 850)
aw.show()
wait()
for key, fname in [("overview", "fig_admin_overview.png"), ("users", "fig_admin_users.png"),
                   ("tasks", "fig_admin_tasks.png"), ("records", "fig_admin_records.png"),
                   ("plants", "fig_admin_plants.png"), ("achievements", "fig_admin_achievements.png"),
                   ("data", "fig_admin_data.png")]:
    aw.switch_page(key)
    wait(120)
    grab(aw, fname)

# 管理端新增/编辑徽章对话框
ach_dlg = dialogs.AchievementDialog(aw, ctx.storage.list_achievements()[1])
grab(ach_dlg, "fig_achievement_dialog.png")
ach_dlg.close()
aw._closing_by_controller = True
aw.close()

print("5) 数据库表展示")


class DatabaseShowcase(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("focus_garden 数据库")
        self.resize(1240, 660)
        self.setStyleSheet("background:#F4F8F0;")
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)

        head = QHBoxLayout()
        title = QLabel("🗄 focus_garden 数据库（MySQL 8.0）")
        title.setStyleSheet("font-size:22px; font-weight:700; color:#2F7D5B;")
        sub = QLabel("utf8mb4 · InnoDB · 8 张表 · 外键级联")
        sub.setStyleSheet("font-size:13px; color:#7A8C84;")
        head.addWidget(title)
        head.addSpacing(12)
        head.addWidget(sub)
        head.addStretch(1)
        root.addLayout(head)

        body = QHBoxLayout()
        body.setSpacing(14)

        # 左：表清单
        left_card = QFrame()
        left_card.setStyleSheet("QFrame { background:#FFFFFF; border:1px solid #DCE8DF; border-radius:14px; }")
        ll = QVBoxLayout(left_card)
        ll.setContentsMargins(16, 14, 16, 14)
        ll.setSpacing(6)
        lt = QLabel("表清单与记录数")
        lt.setStyleSheet("font-size:15px; font-weight:700; border:none;")
        ll.addWidget(lt)
        tables = ["users", "admins", "tasks", "pomodoro_records", "plants", "achievements",
                  "user_achievements", "goals"]
        comments = {"users": "用户", "admins": "管理员", "tasks": "待办任务", "pomodoro_records": "番茄记录",
                    "plants": "花园植物", "achievements": "成就徽章", "user_achievements": "用户成就", "goals": "专注目标"}
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(7)
        for c, h in enumerate(["表名", "说明", "记录数"]):
            lab = QLabel(h)
            lab.setStyleSheet("font-size:12px; color:#7A8C84; font-weight:700; border:none;")
            grid.addWidget(lab, 0, c)
        for i, t in enumerate(tables, start=1):
            cnt = ctx.storage._query(f"SELECT COUNT(*) AS c FROM `{t}`")[0]["c"]
            for c, val in enumerate([t, comments[t], str(cnt)]):
                lab = QLabel(val)
                lab.setStyleSheet("font-size:13px; border:none; color:#243B33;" +
                                  (" font-family:Consolas, monospace;" if c != 1 else ""))
                grid.addWidget(lab, i, c)
        ll.addLayout(grid)
        ll.addStretch(1)
        left_card.setFixedWidth(330)
        body.addWidget(left_card)

        # 右：pomodoro_records 样本
        right_card = QFrame()
        right_card.setStyleSheet("QFrame { background:#FFFFFF; border:1px solid #DCE8DF; border-radius:14px; }")
        rl = QVBoxLayout(right_card)
        rl.setContentsMargins(16, 14, 16, 14)
        rl.setSpacing(8)
        rt = QLabel("pomodoro_records 表数据（最新 8 条）")
        rt.setStyleSheet("font-size:15px; font-weight:700; border:none;")
        rl.addWidget(rt)
        rows = ctx.storage._query(
            "SELECT id, user_id, task_id, kind, duration_min, status, started_at, note "
            "FROM pomodoro_records ORDER BY id DESC LIMIT 8")
        cols = ["id", "user_id", "task_id", "kind", "duration_min", "status", "started_at", "note"]
        tw = QTableWidget(len(rows), len(cols))
        tw.setHorizontalHeaderLabels(["id", "user", "task", "kind", "分钟", "状态", "started_at", "note"])
        tw.verticalHeader().setVisible(False)
        tw.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tw.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        tw.setStyleSheet("QTableWidget { border:1px solid #E6EFE8; border-radius:8px; gridline-color:#EDF3EE; font-size:12px; }"
                         "QHeaderView::section { background:#EEF6F0; color:#2F7D5B; border:none; padding:6px; font-weight:700; }")
        for i, row in enumerate(rows):
            vals = [row["id"], row["user_id"], row["task_id"], row["kind"], row["duration_min"], row["status"],
                    str(row["started_at"])[5:16], str(row["note"])[:14]]
            for j, v in enumerate(vals):
                tw.setItem(i, j, QTableWidgetItem("—" if v is None else str(v)))
            tw.setRowHeight(i, 36)
        for j, w in enumerate([44, 46, 46, 64, 48, 48, 108, 200]):
            tw.setColumnWidth(j, w)
        rl.addWidget(tw, 1)

        sample_sql = QLabel("SELECT id, user_id, task_id, kind, duration_min, status, started_at, note\n"
                            "FROM pomodoro_records ORDER BY id DESC LIMIT 8;")
        sample_sql.setStyleSheet("font-family:Consolas, monospace; font-size:12px; color:#456055; "
                                 "background:#EEF6F0; border:none; border-radius:8px; padding:8px;")
        rl.addWidget(sample_sql)
        body.addWidget(right_card, 1)
        root.addLayout(body, 1)


grab(DatabaseShowcase(), "fig_database.png")

print("6) CLI 控制台展示")
proc = subprocess.run([sys.executable, str(ROOT / "main.py"), "--cli", "stats"],
                      capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(ROOT))
cli_text = proc.stdout.strip()


class CliShowcase(QWidget):
    def __init__(self, text):
        super().__init__()
        self.setWindowTitle("命令提示符")
        self.resize(980, 640)
        self.setStyleSheet("background:#1E2A24;")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        bar = QLabel("  C:\\focus_garden>  python main.py --cli stats")
        bar.setStyleSheet("background:#2B3A33; color:#CFE8DC; font-family:Consolas, monospace; "
                          "font-size:14px; padding:10px 16px;")
        lay.addWidget(bar)
        body = QLabel(text)
        body.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        body.setStyleSheet("background:#1E2A24; color:#D9EFE3; font-family:Consolas, 'Noto Sans SC', monospace; "
                           "font-size:14px; padding:16px 20px;")
        lay.addWidget(body, 1)
        foot = QLabel("  C:\\focus_garden> _")
        foot.setStyleSheet("background:#1E2A24; color:#8FD3B0; font-family:Consolas, monospace; "
                           "font-size:14px; padding:6px 16px 14px 16px;")
        lay.addWidget(foot)


grab(CliShowcase(cli_text), "fig_cli.png")

print("\n全部截图已保存到：", OUT)
storage.close()