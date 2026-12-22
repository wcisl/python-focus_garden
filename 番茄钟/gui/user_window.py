# -*- coding: utf-8 -*-
"""用户端主窗口：左侧导航 + 顶部栏 + 6 个功能模块页面（QStackedWidget 切换）。"""
from datetime import date

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton, QStackedWidget,
                             QVBoxLayout, QWidget)

from gui.modules.achievements_page import AchievementsPage
from gui.modules.data_page import DataPage
from gui.modules.garden_page import GardenPage
from gui.modules.pomodoro_page import PomodoroPage
from gui.modules.stats_page import StatsPage
from gui.modules.tasks_page import TasksPage

NAV_ITEMS = [
    ("pomodoro", "🍅", "番茄钟", "番茄钟核心 · 25/5 计时与专注记录"),
    ("garden", "🌿", "专注花园", "每次专注长一棵植物，放弃就枯萎"),
    ("tasks", "📋", "任务绑定", "待办任务与番茄绑定"),
    ("stats", "📊", "统计面板", "日 / 周 / 月统计、热力图与目标"),
    ("achievements", "🏅", "成就系统", "徽章墙与解锁进度"),
    ("data", "💾", "数据管理", "备份、导入导出与存储状态"),
]


class UserWindow(QMainWindow):
    back_requested = pyqtSignal()

    def __init__(self, ctx, user, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.user = user
        self.setWindowTitle(f"专注花园番茄钟 · {user['nickname']}")
        self.resize(1280, 840)
        self.setMinimumSize(1180, 760)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ============================================================ 左侧导航
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(205)
        sl = QVBoxLayout(sidebar)
        sl.setContentsMargins(16, 22, 16, 16)
        sl.setSpacing(6)

        title = QLabel("🌱 专注花园")
        title.setObjectName("sidebarTitle")
        sub = QLabel("Focus Garden · 番茄钟")
        sub.setObjectName("sidebarSub")
        sl.addWidget(title)
        sl.addWidget(sub)
        sl.addSpacing(20)

        self.nav_buttons = {}
        for key, icon, text, _ in NAV_ITEMS:
            btn = QPushButton(f"{icon}  {text}")
            btn.setObjectName("navBtn")
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.clicked.connect(lambda checked, k=key: self.switch_page(k))
            self.nav_buttons[key] = btn
            sl.addWidget(btn)

        sl.addStretch(1)

        # 存储状态
        storage_text = f"● 存储：{ctx.storage.name}"
        self.storage_badge = QLabel(storage_text + ("（已降级）" if ctx.notice else ""))
        self.storage_badge.setStyleSheet(
            "background: rgba(255,255,255,0.10); color:#BFE3D2; border-radius:8px; padding:6px 8px; font-size:12px;")
        self.storage_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sl.addWidget(self.storage_badge)
        sl.addSpacing(8)

        # 用户信息
        nick = QLabel(f"👤 {user['nickname']}")
        nick.setObjectName("sidebarUser")
        uname = QLabel(f"@{user['username']}")
        uname.setObjectName("sidebarSub")
        sl.addWidget(nick)
        sl.addWidget(uname)
        btn_relogin = QPushButton("切换账号")
        btn_relogin.setObjectName("sideBtn")
        btn_relogin.clicked.connect(self.back_requested.emit)
        btn_logout = QPushButton("退出登录")
        btn_logout.setObjectName("sideBtn")
        btn_logout.clicked.connect(self.back_requested.emit)
        sl.addWidget(btn_relogin)
        sl.addWidget(btn_logout)
        root.addWidget(sidebar)

        # ============================================================ 右侧内容
        right = QWidget()
        right.setObjectName("pageRoot")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)

        topbar = QFrame()
        topbar.setObjectName("topbar")
        topbar.setFixedHeight(56)
        tl = QHBoxLayout(topbar)
        tl.setContentsMargins(26, 0, 24, 0)
        self.page_title = QLabel("")
        self.page_title.setStyleSheet("font-size:16px; font-weight:700; color:#243B33;")
        tl.addWidget(self.page_title)
        tl.addStretch(1)

        if ctx.notice:
            chip = QLabel("⚠ " + ctx.notice[:46] + ("…" if len(ctx.notice) > 46 else ""))
            chip.setObjectName("chipWarn")
            chip.setToolTip(ctx.notice)
        else:
            chip = QLabel("🌿 欢迎回来，" + user["nickname"])
            chip.setObjectName("chip")
        chip.setFixedHeight(28)
        chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tl.addWidget(chip)

        weekdays = "一二三四五六日"
        today = date.today()
        date_label = QLabel(f"{today.strftime('%Y-%m-%d')} 周{weekdays[today.weekday()]}")
        date_label.setObjectName("muted")
        tl.addSpacing(12)
        tl.addWidget(date_label)
        rl.addWidget(topbar)

        self.stack = QStackedWidget()
        self.pages = {
            "pomodoro": PomodoroPage(ctx, user),
            "garden": GardenPage(ctx, user),
            "tasks": TasksPage(ctx, user),
            "stats": StatsPage(ctx, user),
            "achievements": AchievementsPage(ctx, user),
            "data": DataPage(ctx, user),
        }
        for key, _, _, _ in NAV_ITEMS:
            self.stack.addWidget(self.pages[key])
        rl.addWidget(self.stack, 1)
        root.addWidget(right, 1)

        self.current_key = "pomodoro"
        self.nav_buttons["pomodoro"].setChecked(True)
        self.switch_page("pomodoro")

    def closeEvent(self, event):
        # 点击窗口右上角关闭时，同样回到主页面
        if not getattr(self, "_closing_by_controller", False):
            self._closing_by_controller = True
            self.back_requested.emit()
        super().closeEvent(event)

    def switch_page(self, key):
        self.current_key = key
        page = self.pages[key]
        self.stack.setCurrentWidget(page)
        self.nav_buttons[key].setChecked(True)
        for k, _, _, subtitle in NAV_ITEMS:
            if k == key:
                self.page_title.setText(subtitle)
                break
        if hasattr(page, "refresh"):
            page.refresh()