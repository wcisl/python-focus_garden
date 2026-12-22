# -*- coding: utf-8 -*-
"""用户端 · 模块 3 任务绑定：待办任务列表 + 新增 / 编辑 / 完成 / 删除 + 搜索筛选。"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout,
                             QWidget)

from gui import dialogs
from gui.widgets import make_table, page_header, selected_id, table_item


class TasksPage(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, ctx, user, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.user = user
        self.setObjectName("pageRoot")
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 20)
        root.setSpacing(12)

        root.addWidget(page_header("任务绑定", "把番茄钟绑定到待办任务，记录每个任务已经投入了几个番茄"))

        # 工具栏
        bar_card = QFrame()
        bar_card.setObjectName("card")
        bar = QHBoxLayout(bar_card)
        bar.setContentsMargins(14, 10, 14, 10)
        bar.setSpacing(8)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索任务标题 / 描述")
        self.search_edit.setFixedWidth(230)
        self.search_edit.textChanged.connect(self.refresh)
        self.status_box = QComboBox()
        self.status_box.addItems(["全部状态", "待办", "进行中", "已完成"])
        self.status_box.currentIndexChanged.connect(self.refresh)
        self.priority_box = QComboBox()
        self.priority_box.addItems(["全部优先级", "高", "中", "低"])
        self.priority_box.currentIndexChanged.connect(self.refresh)
        bar.addWidget(self.search_edit)
        bar.addWidget(self.status_box)
        bar.addWidget(self.priority_box)
        bar.addStretch(1)
        btn_add = QPushButton("＋ 新增任务")
        btn_add.clicked.connect(self.on_add)
        btn_edit = QPushButton("编辑")
        btn_edit.setObjectName("secondary")
        btn_edit.clicked.connect(self.on_edit)
        btn_done = QPushButton("完成 / 取消完成")
        btn_done.setObjectName("warn")
        btn_done.clicked.connect(self.on_toggle)
        btn_del = QPushButton("删除")
        btn_del.setObjectName("danger")
        btn_del.clicked.connect(self.on_delete)
        for b in (btn_add, btn_edit, btn_done, btn_del):
            bar.addWidget(b)
        root.addWidget(bar_card)

        # 表格
        self.table = make_table(["ID", "任务标题", "优先级", "状态", "预计番茄", "已用番茄", "创建时间", "完成时间"],
                                stretch_last=False)
        self.table.setColumnWidth(0, 52)
        self.table.setColumnWidth(2, 78)
        self.table.setColumnWidth(3, 84)
        self.table.setColumnWidth(4, 78)
        self.table.setColumnWidth(5, 78)
        self.table.setColumnWidth(6, 148)
        self.table.setColumnWidth(7, 148)
        from PyQt6.QtWidgets import QHeaderView
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.doubleClicked.connect(lambda _: self.on_edit())
        root.addWidget(self.table, 1)

        self.footer = QLabel("")
        self.footer.setObjectName("muted")
        root.addWidget(self.footer)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        status = self.status_box.currentText()
        priority = self.priority_box.currentText()
        tasks = self.ctx.tasks.list_tasks(
            self.user["id"], keyword=self.search_edit.text().strip() or None,
            status=None if status == "全部状态" else status,
            priority=None if priority == "全部优先级" else priority,
        )
        self.table.setRowCount(len(tasks))
        icons = {"高": "🔴 高", "中": "🟡 中", "低": "🟢 低"}
        for row, t in enumerate(tasks):
            self.table.setItem(row, 0, table_item(t["id"], t["id"], Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(row, 1, table_item(t["title"]))
            self.table.setItem(row, 2, table_item(icons.get(t["priority"], t["priority"])))
            self.table.setItem(row, 3, table_item(t["status"]))
            self.table.setItem(row, 4, table_item(t["est_pomodoros"], align=Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(row, 5, table_item(t["pomodoro_done"], align=Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(row, 6, table_item((t.get("created_at") or "")[:16]))
            self.table.setItem(row, 7, table_item((t.get("completed_at") or "")[:16] or "—"))
        all_tasks = self.ctx.tasks.list_tasks(self.user["id"])
        todo = sum(1 for t in all_tasks if t["status"] != "已完成")
        done = sum(1 for t in all_tasks if t["status"] == "已完成")
        self.footer.setText(f"共 {len(all_tasks)} 项任务 · 未完成 {todo} 项 · 已完成 {done} 项　　当前筛选显示 {len(tasks)} 条")

    def on_add(self):
        dlg = dialogs.TaskDialog(self)
        if dlg.exec():
            try:
                d = dlg.data()
                t = self.ctx.tasks.add_task(self.user["id"], d["title"], d["description"], d["priority"], d["est_pomodoros"])
                self.refresh()
                self.data_changed.emit()
                dialogs.info(self, f"已添加任务 #{t['id']}：{t['title']}")
            except Exception as exc:
                dialogs.error(self, exc)

    def on_edit(self):
        task_id = selected_id(self.table)
        if not task_id:
            dialogs.warn(self, "请先选中一行任务")
            return
        try:
            task = self.ctx.tasks.get_task(self.user["id"], task_id)
        except Exception as exc:
            dialogs.error(self, exc)
            return
        dlg = dialogs.TaskDialog(self, task)
        if dlg.exec():
            try:
                d = dlg.data()
                self.ctx.tasks.update_task(self.user["id"], task_id, **d)
                self.refresh()
                self.data_changed.emit()
            except Exception as exc:
                dialogs.error(self, exc)

    def on_toggle(self):
        task_id = selected_id(self.table)
        if not task_id:
            dialogs.warn(self, "请先选中一行任务")
            return
        try:
            t = self.ctx.tasks.toggle_done(self.user["id"], task_id)
            unlocked = self.ctx.achievements.check_and_unlock(self.user["id"])
            self.refresh()
            self.data_changed.emit()
            if unlocked:
                dialogs.UnlockedDialog(unlocked, self).exec()
        except Exception as exc:
            dialogs.error(self, exc)

    def on_delete(self):
        task_id = selected_id(self.table)
        if not task_id:
            dialogs.warn(self, "请先选中一行任务")
            return
        if not dialogs.confirm(self, f"确定删除任务 #{task_id} 吗？\n关联的番茄记录会保留，但不再绑定该任务。"):
            return
        try:
            self.ctx.tasks.delete_task(self.user["id"], task_id)
            self.refresh()
            self.data_changed.emit()
        except Exception as exc:
            dialogs.error(self, exc)