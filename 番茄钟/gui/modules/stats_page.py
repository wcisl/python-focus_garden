# -*- coding: utf-8 -*-
"""用户端 · 模块 4 统计面板：日 / 周 / 月专注时长、连续天数、近 7 天柱状图、热力图、目标管理 CRUD。"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QProgressBar,
                             QPushButton, QScrollArea, QVBoxLayout, QWidget)

from core.utils import fmt_minutes
from gui import dialogs
from gui.widgets import (BarChartWidget, HeatmapWidget, StatCard, make_table, page_header, selected_id,
                         table_item)


class StatsPage(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, ctx, user, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.user = user
        self.setObjectName("pageRoot")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(scroll)

        container = QWidget()
        container.setObjectName("pageRoot")
        root = QVBoxLayout(container)
        root.setContentsMargins(26, 22, 26, 22)
        root.setSpacing(14)
        scroll.setWidget(container)

        root.addWidget(page_header("统计面板", "日 / 周 / 月专注时长、连续打卡天数、近 7 天趋势、热力图与专注目标"))

        # -------- 统计卡片 --------
        cards_row = QHBoxLayout()
        cards_row.setSpacing(12)
        self.card_today = StatCard("今日专注", "0 分钟", "0 个番茄")
        self.card_week = StatCard("本周专注", "0 分钟", "0 个番茄")
        self.card_month = StatCard("本月专注", "0 分钟", "0 个番茄")
        self.card_streak = StatCard("连续专注", "0 天", "最长 0 天")
        self.card_plant = StatCard("花园植物", "0 棵", "成熟 0 · 枯萎 0")
        for c in (self.card_today, self.card_week, self.card_month, self.card_streak, self.card_plant):
            c.value_label.setStyleSheet("font-size:24px; font-weight:700; color:#2F7D5B;")
            cards_row.addWidget(c)
        root.addLayout(cards_row)

        # -------- 图表 --------
        charts_row = QHBoxLayout()
        charts_row.setSpacing(14)

        bar_card = QFrame()
        bar_card.setObjectName("card")
        bl = QVBoxLayout(bar_card)
        bl.setContentsMargins(16, 12, 16, 10)
        bl.setSpacing(4)
        bt = QLabel("近 7 天专注时长（分钟）")
        bt.setObjectName("sectionTitle")
        bl.addWidget(bt)
        self.bar_chart = BarChartWidget()
        bl.addWidget(self.bar_chart, 1)
        charts_row.addWidget(bar_card, 1)

        heat_card = QFrame()
        heat_card.setObjectName("card")
        hl = QVBoxLayout(heat_card)
        hl.setContentsMargins(16, 12, 16, 10)
        hl.setSpacing(4)
        ht = QLabel("专注热力图（近 16 周）")
        ht.setObjectName("sectionTitle")
        hl.addWidget(ht)
        self.heatmap = HeatmapWidget()
        hl.addWidget(self.heatmap)
        hl.addStretch(1)
        charts_row.addWidget(heat_card, 1)
        root.addLayout(charts_row)

        # -------- 目标管理 --------
        goal_card = QFrame()
        goal_card.setObjectName("card")
        gl = QVBoxLayout(goal_card)
        gl.setContentsMargins(16, 12, 16, 14)
        gl.setSpacing(8)

        g_head = QHBoxLayout()
        g_title = QLabel("我的专注目标")
        g_title.setObjectName("sectionTitle")
        g_head.addWidget(g_title)
        g_head.addSpacing(10)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索目标备注")
        self.search_edit.setFixedWidth(200)
        self.search_edit.textChanged.connect(self.refresh_goals)
        self.period_box = QComboBox()
        self.period_box.addItems(["全部周期", "日", "周", "月"])
        self.period_box.currentIndexChanged.connect(self.refresh_goals)
        g_head.addWidget(self.search_edit)
        g_head.addWidget(self.period_box)
        g_head.addStretch(1)
        btn_add = QPushButton("＋ 新增目标")
        btn_add.clicked.connect(self.on_add_goal)
        btn_edit = QPushButton("编辑")
        btn_edit.setObjectName("secondary")
        btn_edit.clicked.connect(self.on_edit_goal)
        btn_del = QPushButton("删除")
        btn_del.setObjectName("danger")
        btn_del.clicked.connect(self.on_delete_goal)
        for b in (btn_add, btn_edit, btn_del):
            g_head.addWidget(b)
        gl.addLayout(g_head)

        self.goal_table = make_table(["ID", "周期", "目标时长", "当前完成", "完成率", "还差", "备注", "创建时间"], stretch_last=False)
        self.goal_table.setColumnWidth(0, 48)
        self.goal_table.setColumnWidth(1, 56)
        self.goal_table.setColumnWidth(2, 92)
        self.goal_table.setColumnWidth(3, 92)
        self.goal_table.setColumnWidth(4, 140)
        self.goal_table.setColumnWidth(5, 112)
        self.goal_table.setColumnWidth(7, 140)
        self.goal_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        self.goal_table.setMinimumHeight(190)
        self.goal_table.setMaximumHeight(260)
        self.goal_table.doubleClicked.connect(lambda _: self.on_edit_goal())
        gl.addWidget(self.goal_table)
        self.goal_tip = QLabel("")
        self.goal_tip.setObjectName("muted")
        gl.addWidget(self.goal_tip)
        root.addWidget(goal_card)
        root.addStretch(1)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        s = self.ctx.stats.summary(self.user["id"])
        self.card_today.set_value(f"{s['today_minutes']} 分钟", f"{s['today_count']} 个番茄")
        self.card_week.set_value(f"{s['week_minutes']} 分钟", f"{s['week_count']} 个番茄")
        self.card_month.set_value(f"{s['month_minutes']} 分钟", f"{s['month_count']} 个番茄")
        self.card_streak.set_value(f"{s['streak']} 天", f"最长 {s['best_streak']} 天 · 打卡 {s['active_days']} 天")
        self.card_plant.set_value(f"{s['total_plants']} 棵", f"成熟 {s['mature_plants']} · 枯萎 {s['withered_plants']}")
        self.bar_chart.set_data(self.ctx.stats.daily_bars(self.user["id"], 7))
        self.heatmap.set_data(self.ctx.stats.heatmap(self.user["id"], 16))
        self.refresh_goals()

    def refresh_goals(self):
        period = self.period_box.currentText()
        keyword = self.search_edit.text().strip() or None
        goals = [g for g in self.ctx.stats.goal_progress(self.user["id"])
                 if (period == "全部周期" or g["period"] == period)
                 and (not keyword or keyword.lower() in (g.get("note") or "").lower())]
        self.goal_table.setRowCount(len(goals))
        for row, g in enumerate(goals):
            self.goal_table.setItem(row, 0, table_item(g["id"], g["id"], Qt.AlignmentFlag.AlignCenter))
            self.goal_table.setItem(row, 1, table_item(g["period"], align=Qt.AlignmentFlag.AlignCenter))
            self.goal_table.setItem(row, 2, table_item(fmt_minutes(g["target_minutes"])))
            self.goal_table.setItem(row, 3, table_item(fmt_minutes(g["current_minutes"])))
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(int(g["percent"]))
            bar.setFormat(f"{g['percent']}%")
            bar.setTextVisible(True)
            bar.setFixedHeight(18)
            bar.setStyleSheet(
                "QProgressBar { background:#E7F0EA; border:none; border-radius:8px; font-size:11px; color:#2F7D5B; }"
                f"QProgressBar::chunk {{ background:{'#4CAF7A' if g['percent'] < 100 else '#F6B44C'}; border-radius:8px; }}")
            self.goal_table.setCellWidget(row, 4, bar)
            self.goal_table.setItem(row, 5, table_item("已达成 🎉" if g["remaining_minutes"] == 0 else fmt_minutes(g["remaining_minutes"])))
            self.goal_table.setItem(row, 6, table_item(g.get("note") or ""))
            self.goal_table.setItem(row, 7, table_item((g.get("created_at") or "")[:16]))
        self.goal_tip.setText(f"共 {len(goals)} 条目标　·　“日”按今天统计，“周”按本周一至今天统计，“月”按本月 1 号至今天统计")

    # ------------------------------------------------------------ 目标 CRUD
    def on_add_goal(self):
        dlg = dialogs.GoalDialog(self)
        if dlg.exec():
            try:
                d = dlg.data()
                self.ctx.goals.add_goal(self.user["id"], d["period"], d["target_minutes"], d["note"])
                self.refresh_goals()
                self.data_changed.emit()
            except Exception as exc:
                dialogs.error(self, exc)

    def on_edit_goal(self):
        goal_id = selected_id(self.goal_table)
        if not goal_id:
            dialogs.warn(self, "请先选中一条目标")
            return
        goals = {g["id"]: g for g in self.ctx.goals.list_goals(self.user["id"])}
        if goal_id not in goals:
            dialogs.warn(self, "目标不存在，请刷新后重试")
            return
        dlg = dialogs.GoalDialog(self, goals[goal_id])
        if dlg.exec():
            try:
                self.ctx.goals.update_goal(self.user["id"], goal_id, **dlg.data())
                self.refresh_goals()
                self.data_changed.emit()
            except Exception as exc:
                dialogs.error(self, exc)

    def on_delete_goal(self):
        goal_id = selected_id(self.goal_table)
        if not goal_id:
            dialogs.warn(self, "请先选中一条目标")
            return
        if not dialogs.confirm(self, f"确定删除目标 #{goal_id} 吗？"):
            return
        try:
            self.ctx.goals.delete_goal(self.user["id"], goal_id)
            self.refresh_goals()
            self.data_changed.emit()
        except Exception as exc:
            dialogs.error(self, exc)