# -*- coding: utf-8 -*-
"""管理端主窗口：左侧导航 + 顶部栏 + 7 个管理页面。"""
from datetime import date

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton, QStackedWidget,
                             QVBoxLayout, QWidget)

from gui.admin_pages import (AchievementsAdminPage, AdminDataPage, OverviewPage, PlantsAdminPage,
                             RecordsAdminPage, TasksAdminPage, UsersAdminPage)

ADMIN_NAV = [
    ("overview", "📈", "系统总览", "系统总览 · 全库运行情况"),
    ("users", "👥", "用户管理", "用户管理 · 注册用户维护"),
    ("tasks", "📋", "任务管理", "任务管理 · 全部用户的待办任务"),
    ("records", "🍅", "番茄记录", "番茄记录管理 · 全部用户的专注记录"),
    ("plants", "🌿", "花园植物", "花园植物管理 · 全部用户的植物"),
    ("achievements", "🏅", "成就管理", "成就管理 · 徽章定义维护"),
    ("data", "💾", "数据管理", "数据管理 · 全库备份与导入导出"),
]


class AdminWindow(QMainWindow):
    back_requested = pyqtSignal()

    def __init__(self, ctx, admin, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.admin = admin
        self.setWindowTitle(f"专注花园番茄钟 · 管理后台（{admin['username']}）")
        self.resize(1320, 850)
        self.setMinimumSize(1200, 760)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(205)
        sl = QVBoxLayout(sidebar)
        sl.setContentsMargins(16, 22, 16, 16)
        sl.setSpacing(6)
        title = QLabel("🛠 管理后台")
        title.setObjectName("sidebarTitle")
        sub = QLabel("Focus Garden · Admin")
        sub.setObjectName("sidebarSub")
        sl.addWidget(title)
        sl.addWidget(sub)
        sl.addSpacing(20)

        self.nav_buttons = {}
        for key, icon, text, _ in ADMIN_NAV:
            btn = QPushButton(f"{icon}  {text}")
            btn.setObjectName("navBtn")
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.clicked.connect(lambda checked, k=key: self.switch_page(k))
            self.nav_buttons[key] = btn
            sl.addWidget(btn)
        sl.addStretch(1)

        badge = QLabel(f"● 存储：{ctx.storage.name}" + ("（已降级）" if ctx.notice else ""))
        badge.setStyleSheet("background: rgba(255,255,255,0.10); color:#BFE3D2; border-radius:8px; padding:6px 8px; font-size:12px;")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if ctx.notice:
            badge.setToolTip(ctx.notice)
        sl.addWidget(badge)
        sl.addSpacing(8)
        who = QLabel(f"🔑 管理员：{admin['username']}")
        who.setObjectName("sidebarUser")
        sl.addWidget(who)
        btn_back = QPushButton("返回主页")
        btn_back.setObjectName("sideBtn")
        btn_back.clicked.connect(self.back_requested.emit)
        sl.addWidget(btn_back)
        root.addWidget(sidebar)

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
        admin_chip = QLabel("🛠 管理员模式")
        admin_chip.setObjectName("chip")
        admin_chip.setFixedHeight(28)
        admin_chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tl.addWidget(admin_chip)
        weekdays = "一二三四五六日"
        today = date.today()
        dl = QLabel(f"{today.strftime('%Y-%m-%d')} 周{weekdays[today.weekday()]}")
        dl.setObjectName("muted")
        tl.addSpacing(12)
        tl.addWidget(dl)
        rl.addWidget(topbar)

        self.stack = QStackedWidget()
        self.pages = {
            "overview": OverviewPage(ctx),
            "users": UsersAdminPage(ctx),
            "tasks": TasksAdminPage(ctx),
            "records": RecordsAdminPage(ctx),
            "plants": PlantsAdminPage(ctx),
            "achievements": AchievementsAdminPage(ctx),
            "data": AdminDataPage(ctx),
        }
        for key, _, _, _ in ADMIN_NAV:
            self.stack.addWidget(self.pages[key])
        rl.addWidget(self.stack, 1)
        root.addWidget(right, 1)

        self.nav_buttons["overview"].setChecked(True)
        self.switch_page("overview")

    def closeEvent(self, event):
        if not getattr(self, "_closing_by_controller", False):
            self._closing_by_controller = True
            self.back_requested.emit()
        super().closeEvent(event)

    def switch_page(self, key):
        page = self.pages[key]
        self.stack.setCurrentWidget(page)
        self.nav_buttons[key].setChecked(True)
        for k, _, _, subtitle in ADMIN_NAV:
            if k == key:
                self.page_title.setText(subtitle)
                break
        if hasattr(page, "refresh"):
            page.refresh()