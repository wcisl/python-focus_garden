# -*- coding: utf-8 -*-
"""GUI 启动入口：创建 QApplication → 初始化存储（自动降级）→ 显示主页面。"""
import sys


class AppController:
    """负责主页、用户窗口、管理窗口之间的切换。"""

    def __init__(self, ctx):
        self.ctx = ctx
        self.home = None
        self.user_window = None
        self.admin_window = None

    def start(self):
        self.show_home()

    def show_home(self):
        from gui.main_window import HomeWindow
        if self.home is None:
            self.home = HomeWindow(self.ctx)
            self.home.user_clicked.connect(self.open_user)
            self.home.admin_clicked.connect(self.open_admin)
        self.home.show()
        self.home.raise_()
        self.home.activateWindow()

    def open_user(self):
        from gui.dialogs import LoginDialog
        from gui.user_window import UserWindow
        dlg = LoginDialog(self.ctx, self.home)
        if dlg.exec() and dlg.user:
            self.home.hide()
            self.user_window = UserWindow(self.ctx, dlg.user)
            self.user_window.back_requested.connect(self.on_window_back)
            self.user_window.show()

    def open_admin(self):
        from gui.admin_window import AdminWindow
        from gui.dialogs import AdminLoginDialog
        dlg = AdminLoginDialog(self.ctx, self.home)
        if dlg.exec() and dlg.admin:
            self.home.hide()
            self.admin_window = AdminWindow(self.ctx, dlg.admin)
            self.admin_window.back_requested.connect(self.on_window_back)
            self.admin_window.show()

    def on_window_back(self):
        w = self.sender()
        if w is not None:
            w._closing_by_controller = True
            w.close()
        self.user_window = None
        self.admin_window = None
        self.show_home()


def run_gui():
    from PyQt6.QtWidgets import QApplication
    from gui.theme import apply_theme
    from services import AppContext
    from storage import create_storage

    app = QApplication(sys.argv)
    app.setApplicationName("专注花园番茄钟")
    apply_theme(app)

    storage, notice = create_storage()
    ctx = AppContext(storage, notice)
    controller = AppController(ctx)
    controller.start()
    code = app.exec()
    storage.close()
    return code