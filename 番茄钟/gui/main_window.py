# -*- coding: utf-8 -*-
"""主页面：用户 / 管理员 / 退出 三个入口 + 手绘花园背景。"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QMainWindow, QPushButton, QVBoxLayout, QWidget

from gui.widgets import HomeBanner


class HomeWindow(QMainWindow):
    user_clicked = pyqtSignal()
    admin_clicked = pyqtSignal()

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.setWindowTitle("专注花园番茄钟 · Focus Garden")
        self.setFixedSize(980, 680)

        central = QWidget()
        central.setObjectName("pageRoot")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        banner = HomeBanner()
        banner.setFixedHeight(320)
        root.addWidget(banner)

        body = QVBoxLayout()
        body.setContentsMargins(40, 6, 40, 22)
        body.setSpacing(10)

        title = QLabel("专注花园番茄钟")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size:32px; font-weight:800; color:#243B33; letter-spacing:2px;")
        body.addWidget(title)

        sub = QLabel("Focus Garden · 专注一次，长一棵植物；分心放弃，它就会枯萎")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet("font-size:15px; color:#6C8078;")
        body.addWidget(sub)
        body.addSpacing(12)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(20)
        btn_row.addStretch(1)
        btn_user = QPushButton("👤  我是用户")
        btn_user.setObjectName("homeBtn")
        btn_user.setFixedSize(210, 58)
        btn_user.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_user.clicked.connect(self.user_clicked.emit)
        btn_admin = QPushButton("🛠  我是管理员")
        btn_admin.setObjectName("homeBtn")
        btn_admin.setFixedSize(210, 58)
        btn_admin.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_admin.clicked.connect(self.admin_clicked.emit)
        btn_row.addWidget(btn_user)
        btn_row.addWidget(btn_admin)
        btn_row.addStretch(1)
        body.addLayout(btn_row)

        btn_quit_row = QHBoxLayout()
        btn_quit_row.addStretch(1)
        btn_quit = QPushButton("退出")
        btn_quit.setObjectName("homeQuit")
        btn_quit.setFixedSize(440, 44)
        btn_quit.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_quit.clicked.connect(self.close)
        btn_quit_row.addWidget(btn_quit)
        btn_quit_row.addStretch(1)
        body.addLayout(btn_quit_row)

        # 底部存储状态 + 演示账号提示
        footer = QHBoxLayout()
        storage_text = f"● 当前存储：{ctx.storage.name}"
        if ctx.notice:
            storage_text += "（已自动降级）"
        storage_label = QLabel(storage_text)
        storage_label.setStyleSheet("font-size:12px; color:#7A8C84;")
        if ctx.notice:
            storage_label.setToolTip(ctx.notice)
        footer.addWidget(storage_label)
        footer.addStretch(1)
        hint = QLabel("演示账号：garden / 123456　·　管理员：admin / admin123　·　CLI：python main.py --cli start 25")
        hint.setStyleSheet("font-size:12px; color:#7A8C84;")
        footer.addWidget(hint)
        body.addSpacing(4)
        body.addLayout(footer)

        root.addLayout(body, 1)