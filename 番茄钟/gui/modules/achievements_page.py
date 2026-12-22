# -*- coding: utf-8 -*-
"""用户端 · 模块 5 成就系统：徽章墙（搜索 / 状态筛选）+ 解锁弹窗 + 手动重新检测。"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QProgressBar, QPushButton,
                             QScrollArea, QVBoxLayout, QWidget)

from gui import dialogs
from gui.widgets import BadgeCard, FlowLayout, clear_layout, page_header


class AchievementsPage(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, ctx, user, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.user = user
        self.setObjectName("pageRoot")
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 20)
        root.setSpacing(12)

        root.addWidget(page_header("成就系统", "完成专注、连续打卡、早起的每一次坚持，都会被徽章记录下来"))

        # 概览卡片
        summary_card = QFrame()
        summary_card.setObjectName("card")
        sl = QHBoxLayout(summary_card)
        sl.setContentsMargins(18, 12, 18, 12)
        sl.setSpacing(16)
        self.summary_label = QLabel("已解锁 0 / 0 枚徽章")
        self.summary_label.setStyleSheet("font-size:16px; font-weight:700; color:#2F7D5B;")
        sl.addWidget(self.summary_label)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setFixedHeight(16)
        self.progress.setFixedWidth(260)
        self.progress.setFormat("%p%")
        sl.addWidget(self.progress)
        sl.addStretch(1)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索徽章名称 / 描述")
        self.search_edit.setFixedWidth(210)
        self.search_edit.textChanged.connect(self.refresh_cards)
        self.state_box = QComboBox()
        self.state_box.addItems(["全部徽章", "已解锁", "未解锁"])
        self.state_box.currentIndexChanged.connect(self.refresh_cards)
        btn_check = QPushButton("🔍 重新检测成就")
        btn_check.clicked.connect(self.on_check)
        sl.addWidget(self.search_edit)
        sl.addWidget(self.state_box)
        sl.addWidget(btn_check)
        root.addWidget(summary_card)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.container = QWidget()
        self.container.setObjectName("transparent")
        self.flow = FlowLayout(self.container, margin=4, h_spacing=14, v_spacing=14)
        self.scroll.setWidget(self.container)
        root.addWidget(self.scroll, 1)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        st = self.ctx.achievements.user_stats(self.user["id"])
        self.summary_label.setText(f"🏅 已解锁 {st['unlocked']} / {st['total']} 枚徽章")
        self.progress.setValue(int(st["unlocked"] * 100 / max(1, st["total"])))
        self.refresh_cards()

    def refresh_cards(self):
        state = self.state_box.currentText()
        rows = self.ctx.achievements.list_for_user(
            self.user["id"], keyword=self.search_edit.text().strip() or None,
            state=None if state == "全部徽章" else state)
        clear_layout(self.flow)
        if not rows:
            empty = QLabel("没有符合条件的徽章")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color:#7A8C84; font-size:15px; padding:60px 0;")
            empty.setMinimumWidth(600)
            self.flow.addWidget(empty)
        for ach in rows:
            self.flow.addWidget(BadgeCard(ach))

    def on_check(self):
        try:
            newly = self.ctx.achievements.check_and_unlock(self.user["id"])
            self.refresh()
            self.data_changed.emit()
            if newly:
                dialogs.UnlockedDialog(newly, self).exec()
            else:
                dialogs.info(self, "已重新检测全部徽章，暂时没有新解锁的成就。\n继续专注，下一枚徽章就在前面！")
        except Exception as exc:
            dialogs.error(self, exc)