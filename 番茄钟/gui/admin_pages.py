# -*- coding: utf-8 -*-
"""管理端页面集合：系统总览 + 用户 / 任务 / 番茄记录 / 花园植物 / 成就 / 数据管理。

每个管理页面都是“列表视图 + 新增 / 编辑 / 删除 + 搜索筛选”的 CRUD 结构。
"""
from collections import Counter

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
                             QLineEdit, QPushButton, QVBoxLayout, QWidget)

from config import EXPORT_DIR, ensure_dirs
from core.defaults import SPECIES_LIST
from core.utils import fmt_minutes, now_str, to_dt
from gui import dialogs
from gui.widgets import (PlantWidget, StatCard, make_table, page_header, selected_id, table_item)
from services import ServiceError


# ====================================================================== 基类
class AdminListPage(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, ctx, title, subtitle, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.setObjectName("pageRoot")
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(26, 22, 26, 20)
        self.root.setSpacing(12)
        self.root.addWidget(page_header(title, subtitle))
        self.toolbar_card = QFrame()
        self.toolbar_card.setObjectName("card")
        self.toolbar = QHBoxLayout(self.toolbar_card)
        self.toolbar.setContentsMargins(14, 10, 14, 10)
        self.toolbar.setSpacing(8)
        self.root.addWidget(self.toolbar_card)
        self.footer = QLabel("")
        self.footer.setObjectName("muted")
        self.root.addWidget(self.footer)

    def add_toolbar(self, widget):
        self.toolbar.addWidget(widget)

    def add_toolbar_stretch(self):
        self.toolbar.addStretch(1)

    def add_toolbar_button(self, text, slot, obj_name=None):
        b = QPushButton(text)
        if obj_name:
            b.setObjectName(obj_name)
        b.clicked.connect(slot)
        self.toolbar.addWidget(b)
        return b


# ====================================================================== 系统总览
class OverviewPage(QWidget):
    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.setObjectName("pageRoot")
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 20)
        root.setSpacing(12)
        root.addWidget(page_header("系统总览", "全库用户、任务、番茄记录与花园植物的整体运行情况"))

        cards = QHBoxLayout()
        cards.setSpacing(12)
        self.card_users = StatCard("注册用户", "0")
        self.card_tasks = StatCard("待办任务", "0")
        self.card_records = StatCard("番茄记录", "0")
        self.card_plants = StatCard("花园植物", "0")
        self.card_ach = StatCard("成就徽章", "0")
        for c in (self.card_users, self.card_tasks, self.card_records, self.card_plants, self.card_ach):
            c.value_label.setStyleSheet("font-size:26px; font-weight:700; color:#2F7D5B;")
            cards.addWidget(c)
        root.addLayout(cards)

        row = QHBoxLayout()
        row.setSpacing(14)

        recent_card = QFrame()
        recent_card.setObjectName("card")
        rl = QVBoxLayout(recent_card)
        rl.setContentsMargins(16, 12, 16, 12)
        rl.setSpacing(8)
        rt = QLabel("最近 8 条番茄记录")
        rt.setObjectName("sectionTitle")
        rl.addWidget(rt)
        self.table = make_table(["ID", "用户", "开始时间", "类型", "时长(分)", "状态", "绑定任务"])
        self.table.setColumnWidth(0, 48)
        self.table.setColumnWidth(1, 88)
        self.table.setColumnWidth(2, 140)
        self.table.setColumnWidth(3, 64)
        self.table.setColumnWidth(4, 76)
        self.table.setColumnWidth(5, 60)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        rl.addWidget(self.table, 1)
        row.addWidget(recent_card, 3)

        info_card = QFrame()
        info_card.setObjectName("card")
        il = QVBoxLayout(info_card)
        il.setContentsMargins(18, 14, 18, 14)
        il.setSpacing(8)
        it = QLabel("存储与数据库")
        it.setObjectName("sectionTitle")
        il.addWidget(it)
        self.info_labels = {}
        for key in ("存储方式", "数据库", "连接状态", "专注总时长", "全库任务", "全库记录"):
            row_l = QHBoxLayout()
            k = QLabel(key)
            k.setObjectName("muted")
            v = QLabel("-")
            v.setStyleSheet("font-weight:600;")
            v.setWordWrap(True)
            row_l.addWidget(k)
            row_l.addStretch(1)
            row_l.addWidget(v)
            il.addLayout(row_l)
            self.info_labels[key] = v
        il.addStretch(1)
        tip = QLabel("💡 管理端可维护所有用户的数据；默认管理员账号为 admin / admin123。")
        tip.setObjectName("muted")
        tip.setWordWrap(True)
        il.addWidget(tip)
        row.addWidget(info_card, 2)
        root.addLayout(row, 1)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        s = self.ctx.data.summary()
        users = self.ctx.storage.list_users()
        umap = {u["id"]: u["username"] for u in users}
        records = self.ctx.storage.list_records()
        focus_total = sum(int(r["duration_min"]) for r in records if r["kind"] == "专注" and r["status"] == "完成")
        self.card_users.set_value(s["users"])
        self.card_tasks.set_value(s["tasks"])
        self.card_records.set_value(s["records"])
        self.card_plants.set_value(s["plants"])
        self.card_ach.set_value(s["achievements"])
        self.info_labels["存储方式"].setText(s["storage"])
        self.info_labels["数据库"].setText(s["db_name"] or "data/focus_garden.json")
        self.info_labels["连接状态"].setText(self.ctx.notice or "正常")
        self.info_labels["专注总时长"].setText(fmt_minutes(focus_total))
        self.info_labels["全库任务"].setText(str(s["tasks"]))
        self.info_labels["全库记录"].setText(str(s["records"]))

        recent = records[:8]
        self.table.setRowCount(len(recent))
        for i, r in enumerate(recent):
            self.table.setItem(i, 0, table_item(r["id"], r["id"], Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 1, table_item(umap.get(r["user_id"], "-")))
            self.table.setItem(i, 2, table_item((r.get("started_at") or "")[:16]))
            self.table.setItem(i, 3, table_item(r["kind"]))
            self.table.setItem(i, 4, table_item(r["duration_min"], align=Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 5, table_item(r["status"]))
            self.table.setItem(i, 6, table_item(r.get("task_title") or "自由专注"))


# ====================================================================== 用户管理
class UsersAdminPage(AdminListPage):
    def __init__(self, ctx, parent=None):
        super().__init__(ctx, "用户管理", "查看、搜索、新增、编辑和删除注册用户", parent)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索用户名 / 昵称")
        self.search_edit.setFixedWidth(230)
        self.search_edit.textChanged.connect(self.refresh)
        self.add_toolbar(self.search_edit)
        self.add_toolbar_stretch()
        self.add_toolbar_button("＋ 新增用户", self.on_add)
        self.add_toolbar_button("编辑", self.on_edit, "secondary")
        self.add_toolbar_button("删除", self.on_delete, "danger")

        self.table = make_table(["ID", "用户名", "昵称", "注册时间", "任务数", "完成番茄数", "花园植物数"])
        self.table.setColumnWidth(0, 52)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.doubleClicked.connect(lambda _: self.on_edit())
        self.root.insertWidget(self.root.count() - 1, self.table, 1)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        rows = self.ctx.auth.list_users(self.search_edit.text().strip() or None)
        self.table.setRowCount(len(rows))
        for i, u in enumerate(rows):
            self.table.setItem(i, 0, table_item(u["id"], u["id"], Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 1, table_item(u["username"]))
            self.table.setItem(i, 2, table_item(u["nickname"]))
            self.table.setItem(i, 3, table_item((u.get("created_at") or "")[:16]))
            self.table.setItem(i, 4, table_item(u["task_count"], align=Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 5, table_item(u["record_count"], align=Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 6, table_item(u["plant_count"], align=Qt.AlignmentFlag.AlignCenter))
        self.footer.setText(f"共 {len(rows)} 个用户（双击行可编辑）")

    def on_add(self):
        dlg = dialogs.UserFormDialog(self)
        if dlg.exec():
            try:
                d = dlg.data()
                self.ctx.auth.admin_add_user(d["username"], d["password"], d["nickname"])
                self.refresh()
                self.data_changed.emit()
                dialogs.info(self, f"已新增用户：{d['username']}")
            except Exception as exc:
                dialogs.error(self, exc)

    def on_edit(self):
        uid = selected_id(self.table)
        if not uid:
            dialogs.warn(self, "请先选中一个用户")
            return
        user = self.ctx.auth.get_user(uid)
        if not user:
            dialogs.warn(self, "用户不存在")
            return
        dlg = dialogs.UserFormDialog(self, user)
        if dlg.exec():
            try:
                d = dlg.data()
                self.ctx.auth.admin_update_user(uid, nickname=d["nickname"], new_password=d["password"] or None,
                                                username=d["username"])
                self.refresh()
                self.data_changed.emit()
                dialogs.info(self, "用户信息已更新")
            except Exception as exc:
                dialogs.error(self, exc)

    def on_delete(self):
        uid = selected_id(self.table)
        if not uid:
            dialogs.warn(self, "请先选中一个用户")
            return
        if not dialogs.confirm(self, f"确定删除用户 #{uid} 吗？\n该用户的全部任务、记录、植物、目标和徽章都会一并删除！"):
            return
        try:
            self.ctx.auth.admin_delete_user(uid)
            self.refresh()
            self.data_changed.emit()
            dialogs.info(self, f"已删除用户 #{uid}")
        except Exception as exc:
            dialogs.error(self, exc)


# ====================================================================== 任务管理
class AdminTaskDialog(dialogs.TaskDialog):
    def __init__(self, parent, users, task=None):
        super().__init__(parent, task)
        self.user_box = QComboBox()
        for u in users:
            self.user_box.addItem(f"#{u['id']} {u['username']}（{u['nickname']}）", u["id"])
        if task:
            idx = self.user_box.findData(task["user_id"])
            self.user_box.setCurrentIndex(max(0, idx))
            self.user_box.setEnabled(False)
        self.form.insertRow(0, "所属用户", self.user_box)

    def data(self):
        d = super().data()
        d["user_id"] = self.user_box.currentData()
        return d


class TasksAdminPage(AdminListPage):
    def __init__(self, ctx, parent=None):
        super().__init__(ctx, "任务管理", "管理所有用户的待办任务，支持按关键词、状态、优先级筛选", parent)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索任务标题 / 描述")
        self.search_edit.setFixedWidth(210)
        self.search_edit.textChanged.connect(self.refresh)
        self.status_box = QComboBox()
        self.status_box.addItems(["全部状态", "待办", "进行中", "已完成"])
        self.status_box.currentIndexChanged.connect(self.refresh)
        self.priority_box = QComboBox()
        self.priority_box.addItems(["全部优先级", "高", "中", "低"])
        self.priority_box.currentIndexChanged.connect(self.refresh)
        for w in (self.search_edit, self.status_box, self.priority_box):
            self.add_toolbar(w)
        self.add_toolbar_stretch()
        self.add_toolbar_button("＋ 新增任务", self.on_add)
        self.add_toolbar_button("编辑", self.on_edit, "secondary")
        self.add_toolbar_button("删除", self.on_delete, "danger")

        self.table = make_table(["ID", "用户", "任务标题", "优先级", "状态", "预计番茄", "已用番茄", "创建时间"])
        self.table.setColumnWidth(0, 48)
        self.table.setColumnWidth(1, 86)
        self.table.setColumnWidth(3, 70)
        self.table.setColumnWidth(4, 78)
        self.table.setColumnWidth(5, 78)
        self.table.setColumnWidth(6, 78)
        self.table.setColumnWidth(7, 140)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.doubleClicked.connect(lambda _: self.on_edit())
        self.root.insertWidget(self.root.count() - 1, self.table, 1)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        users = self.ctx.storage.list_users()
        umap = {u["id"]: u["username"] for u in users}
        counts = Counter(r["task_id"] for r in self.ctx.storage.list_records(kind="专注", status="完成") if r.get("task_id"))
        status, priority = self.status_box.currentText(), self.priority_box.currentText()
        rows = self.ctx.storage.list_tasks(keyword=self.search_edit.text().strip() or None,
                                           status=None if status == "全部状态" else status,
                                           priority=None if priority == "全部优先级" else priority)
        self.table.setRowCount(len(rows))
        for i, t in enumerate(rows):
            self.table.setItem(i, 0, table_item(t["id"], t["id"], Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 1, table_item(umap.get(t["user_id"], "-")))
            self.table.setItem(i, 2, table_item(t["title"]))
            self.table.setItem(i, 3, table_item(t["priority"]))
            self.table.setItem(i, 4, table_item(t["status"]))
            self.table.setItem(i, 5, table_item(t["est_pomodoros"], align=Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 6, table_item(counts.get(t["id"], 0), align=Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 7, table_item((t.get("created_at") or "")[:16]))
        self.footer.setText(f"共 {len(rows)} 条任务（双击行可编辑）")

    def on_add(self):
        users = self.ctx.storage.list_users()
        if not users:
            dialogs.warn(self, "还没有注册用户，请先到“用户管理”新增一个用户")
            return
        dlg = AdminTaskDialog(self, users)
        if dlg.exec():
            try:
                d = dlg.data()
                self.ctx.tasks.add_task(d["user_id"], d["title"], d["description"], d["priority"], d["est_pomodoros"])
                self.refresh()
                self.data_changed.emit()
            except Exception as exc:
                dialogs.error(self, exc)

    def on_edit(self):
        tid = selected_id(self.table)
        if not tid:
            dialogs.warn(self, "请先选中一条任务")
            return
        task = self.ctx.storage.get_task(tid)
        if not task:
            dialogs.warn(self, "任务不存在")
            return
        dlg = AdminTaskDialog(self, self.ctx.storage.list_users(), task)
        if dlg.exec():
            try:
                d = dlg.data()
                self.ctx.tasks.update_task(task["user_id"], tid, title=d["title"], description=d["description"],
                                           priority=d["priority"], est_pomodoros=d["est_pomodoros"],
                                           status=d["status"])
                self.refresh()
                self.data_changed.emit()
            except Exception as exc:
                dialogs.error(self, exc)

    def on_delete(self):
        tid = selected_id(self.table)
        if not tid:
            dialogs.warn(self, "请先选中一条任务")
            return
        task = self.ctx.storage.get_task(tid)
        if not task:
            return
        if not dialogs.confirm(self, f"确定删除任务 #{tid}「{task['title']}」吗？\n其关联的番茄记录会保留，但不再绑定该任务。"):
            return
        try:
            self.ctx.tasks.delete_task(task["user_id"], tid)
            self.refresh()
            self.data_changed.emit()
        except Exception as exc:
            dialogs.error(self, exc)


# ====================================================================== 番茄记录管理
class AdminRecordDialog(dialogs.RecordDialog):
    def __init__(self, parent, users, tasks_by_user, record=None):
        self.users = users
        self.tasks_by_user = tasks_by_user
        uid = record["user_id"] if record else (users[0]["id"] if users else None)
        super().__init__(parent, record, tasks_by_user.get(uid, []))
        self.user_box = QComboBox()
        for u in users:
            self.user_box.addItem(f"#{u['id']} {u['username']}（{u['nickname']}）", u["id"])
        idx = self.user_box.findData(uid)
        self.user_box.setCurrentIndex(max(0, idx))
        if record:
            self.user_box.setEnabled(False)
        self.user_box.currentIndexChanged.connect(self._reload_tasks)
        self.form.insertRow(0, "所属用户", self.user_box)

    def _reload_tasks(self):
        uid = self.user_box.currentData()
        self.task_box.clear()
        self.task_box.addItem("自由专注（不绑定任务）", None)
        for t in self.tasks_by_user.get(uid, []):
            self.task_box.addItem(f"#{t['id']} {t['title']}", t["id"])

    def data(self):
        d = super().data()
        d["user_id"] = self.user_box.currentData()
        return d


class RecordsAdminPage(AdminListPage):
    def __init__(self, ctx, parent=None):
        super().__init__(ctx, "番茄记录管理", "管理所有用户的专注 / 休息记录，可补录、修改或删除", parent)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索任务 / 备注")
        self.search_edit.setFixedWidth(200)
        self.search_edit.textChanged.connect(self.refresh)
        self.status_box = QComboBox()
        self.status_box.addItems(["全部状态", "完成", "放弃"])
        self.status_box.currentIndexChanged.connect(self.refresh)
        self.kind_box = QComboBox()
        self.kind_box.addItems(["全部类型", "专注", "短休息", "长休息"])
        self.kind_box.currentIndexChanged.connect(self.refresh)
        for w in (self.search_edit, self.status_box, self.kind_box):
            self.add_toolbar(w)
        self.add_toolbar_stretch()
        self.add_toolbar_button("＋ 新增记录", self.on_add)
        self.add_toolbar_button("编辑", self.on_edit, "secondary")
        self.add_toolbar_button("删除", self.on_delete, "danger")

        self.table = make_table(["ID", "用户", "开始时间", "类型", "时长(分)", "状态", "绑定任务", "备注"])
        self.table.setColumnWidth(0, 48)
        self.table.setColumnWidth(1, 82)
        self.table.setColumnWidth(2, 140)
        self.table.setColumnWidth(3, 62)
        self.table.setColumnWidth(4, 72)
        self.table.setColumnWidth(5, 56)
        self.table.setColumnWidth(6, 150)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeMode.Stretch)
        self.table.doubleClicked.connect(lambda _: self.on_edit())
        self.root.insertWidget(self.root.count() - 1, self.table, 1)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def _users_and_tasks(self):
        users = self.ctx.storage.list_users()
        tasks_by_user = {u["id"]: self.ctx.storage.list_tasks(user_id=u["id"]) for u in users}
        return users, tasks_by_user

    def refresh(self):
        users = self.ctx.storage.list_users()
        umap = {u["id"]: u["username"] for u in users}
        status, kind = self.status_box.currentText(), self.kind_box.currentText()
        rows = self.ctx.storage.list_records(keyword=self.search_edit.text().strip() or None,
                                             status=None if status == "全部状态" else status,
                                             kind=None if kind == "全部类型" else kind)
        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            self.table.setItem(i, 0, table_item(r["id"], r["id"], Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 1, table_item(umap.get(r["user_id"], "-")))
            self.table.setItem(i, 2, table_item((r.get("started_at") or "")[:16]))
            self.table.setItem(i, 3, table_item(r["kind"]))
            self.table.setItem(i, 4, table_item(r["duration_min"], align=Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 5, table_item(r["status"]))
            self.table.setItem(i, 6, table_item(r.get("task_title") or "自由专注"))
            self.table.setItem(i, 7, table_item(r.get("note") or ""))
        self.footer.setText(f"共 {len(rows)} 条番茄记录（双击行可编辑）")

    def on_add(self):
        users, tasks_by_user = self._users_and_tasks()
        if not users:
            dialogs.warn(self, "还没有注册用户，请先到“用户管理”新增一个用户")
            return
        dlg = AdminRecordDialog(self, users, tasks_by_user)
        if dlg.exec():
            try:
                d = dlg.data()
                if not to_dt(d["started_at"]):
                    raise ServiceError("开始时间格式应为 YYYY-MM-DD HH:MM")
                self.ctx.pomodoro.add_record(d["user_id"], task_id=d["task_id"], kind=d["kind"],
                                             duration_min=d["duration_min"], status=d["status"],
                                             started_at=d["started_at"], note=d["note"])
                self.refresh()
                self.data_changed.emit()
            except Exception as exc:
                dialogs.error(self, exc)

    def on_edit(self):
        rid = selected_id(self.table)
        if not rid:
            dialogs.warn(self, "请先选中一条记录")
            return
        record = self.ctx.storage.get_record(rid)
        if not record:
            dialogs.warn(self, "记录不存在")
            return
        users, tasks_by_user = self._users_and_tasks()
        dlg = AdminRecordDialog(self, users, tasks_by_user, record)
        if dlg.exec():
            try:
                d = dlg.data()
                self.ctx.pomodoro.update_record(record["user_id"], rid, task_id=d["task_id"], kind=d["kind"],
                                                duration_min=d["duration_min"], status=d["status"],
                                                note=d["note"],
                                                started_at=d["started_at"] if to_dt(d["started_at"]) else None)
                self.refresh()
                self.data_changed.emit()
            except Exception as exc:
                dialogs.error(self, exc)

    def on_delete(self):
        rid = selected_id(self.table)
        if not rid:
            dialogs.warn(self, "请先选中一条记录")
            return
        record = self.ctx.storage.get_record(rid)
        if not record:
            return
        if not dialogs.confirm(self, f"确定删除记录 #{rid} 吗？\n如果是专注记录，对应用户的植物也会一并删除。"):
            return
        try:
            self.ctx.pomodoro.delete_record(record["user_id"], rid)
            self.refresh()
            self.data_changed.emit()
        except Exception as exc:
            dialogs.error(self, exc)


# ====================================================================== 花园植物管理
class AdminPlantDialog(dialogs.PlantDialog):
    def __init__(self, parent, users, plant=None):
        super().__init__(parent, plant)
        self.user_box = QComboBox()
        for u in users:
            self.user_box.addItem(f"#{u['id']} {u['username']}（{u['nickname']}）", u["id"])
        if plant:
            idx = self.user_box.findData(plant["user_id"])
            self.user_box.setCurrentIndex(max(0, idx))
            self.user_box.setEnabled(False)
        self.form.insertRow(0, "所属用户", self.user_box)

    def data(self):
        d = super().data()
        d["user_id"] = self.user_box.currentData()
        return d


class PlantsAdminPage(AdminListPage):
    def __init__(self, ctx, parent=None):
        super().__init__(ctx, "花园植物管理", "查看并维护所有用户花园里的植物", parent)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索植物名称 / 备注")
        self.search_edit.setFixedWidth(200)
        self.search_edit.textChanged.connect(self.refresh)
        self.stage_box = QComboBox()
        self.stage_box.addItems(["全部状态", "已成熟", "生长中", "已枯萎"])
        self.stage_box.currentIndexChanged.connect(self.refresh)
        self.species_box = QComboBox()
        self.species_box.addItems(["全部品种"] + SPECIES_LIST)
        self.species_box.currentIndexChanged.connect(self.refresh)
        for w in (self.search_edit, self.stage_box, self.species_box):
            self.add_toolbar(w)
        self.add_toolbar_stretch()
        self.add_toolbar_button("＋ 新增植物", self.on_add)
        self.add_toolbar_button("编辑", self.on_edit, "secondary")
        self.add_toolbar_button("删除", self.on_delete, "danger")

        self.table = make_table(["ID", "用户", "植物名称", "品种", "状态", "生长进度", "种植时间", "备注"])
        self.table.setColumnWidth(0, 48)
        self.table.setColumnWidth(1, 82)
        self.table.setColumnWidth(3, 68)
        self.table.setColumnWidth(4, 70)
        self.table.setColumnWidth(5, 76)
        self.table.setColumnWidth(6, 140)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeMode.Stretch)
        self.table.doubleClicked.connect(lambda _: self.on_edit())
        self.root.insertWidget(self.root.count() - 1, self.table, 1)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        users = self.ctx.storage.list_users()
        umap = {u["id"]: u["username"] for u in users}
        stage, species = self.stage_box.currentText(), self.species_box.currentText()
        rows = self.ctx.storage.list_plants(keyword=self.search_edit.text().strip() or None,
                                            stage=None if stage == "全部状态" else stage,
                                            species=None if species == "全部品种" else species)
        self.table.setRowCount(len(rows))
        for i, p in enumerate(rows):
            self.table.setItem(i, 0, table_item(p["id"], p["id"], Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 1, table_item(umap.get(p["user_id"], "-")))
            self.table.setItem(i, 2, table_item(p["name"]))
            self.table.setItem(i, 3, table_item(p["species"]))
            self.table.setItem(i, 4, table_item(p["stage"]))
            self.table.setItem(i, 5, table_item(f"{p['progress']}%", align=Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 6, table_item((p.get("planted_at") or "")[:16]))
            self.table.setItem(i, 7, table_item(p.get("note") or ""))
        self.footer.setText(f"共 {len(rows)} 棵植物（双击行可编辑）")

    def on_add(self):
        users = self.ctx.storage.list_users()
        if not users:
            dialogs.warn(self, "还没有注册用户，请先到“用户管理”新增一个用户")
            return
        dlg = AdminPlantDialog(self, users)
        if dlg.exec():
            try:
                d = dlg.data()
                uid = d.pop("user_id")
                self.ctx.garden.add_plant(uid, **d)
                self.refresh()
                self.data_changed.emit()
            except Exception as exc:
                dialogs.error(self, exc)

    def on_edit(self):
        pid = selected_id(self.table)
        if not pid:
            dialogs.warn(self, "请先选中一棵植物")
            return
        plant = self.ctx.storage.get_plant(pid)
        if not plant:
            dialogs.warn(self, "植物不存在")
            return
        dlg = AdminPlantDialog(self, self.ctx.storage.list_users(), plant)
        if dlg.exec():
            try:
                d = dlg.data()
                d.pop("user_id", None)
                self.ctx.garden.update_plant(plant["user_id"], pid, **d)
                self.refresh()
                self.data_changed.emit()
            except Exception as exc:
                dialogs.error(self, exc)

    def on_delete(self):
        pid = selected_id(self.table)
        if not pid:
            dialogs.warn(self, "请先选中一棵植物")
            return
        plant = self.ctx.storage.get_plant(pid)
        if not plant:
            return
        if not dialogs.confirm(self, f"确定删除植物 #{pid}「{plant['name']}」吗？"):
            return
        try:
            self.ctx.garden.delete_plant(plant["user_id"], pid)
            self.refresh()
            self.data_changed.emit()
        except Exception as exc:
            dialogs.error(self, exc)


# ====================================================================== 成就管理
class AchievementsAdminPage(AdminListPage):
    def __init__(self, ctx, parent=None):
        super().__init__(ctx, "成就管理", "维护徽章定义：编码、图标、解锁条件类型与阈值", parent)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索徽章编码 / 名称 / 描述")
        self.search_edit.setFixedWidth(240)
        self.search_edit.textChanged.connect(self.refresh)
        self.add_toolbar(self.search_edit)
        self.add_toolbar_stretch()
        self.add_toolbar_button("＋ 新增徽章", self.on_add)
        self.add_toolbar_button("编辑", self.on_edit, "secondary")
        self.add_toolbar_button("删除", self.on_delete, "danger")

        self.table = make_table(["ID", "编码", "图标", "名称", "解锁条件", "阈值", "解锁人数", "描述"])
        self.table.setColumnWidth(0, 48)
        self.table.setColumnWidth(1, 130)
        self.table.setColumnWidth(2, 54)
        self.table.setColumnWidth(3, 110)
        self.table.setColumnWidth(4, 150)
        self.table.setColumnWidth(5, 62)
        self.table.setColumnWidth(6, 80)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeMode.Stretch)
        self.table.doubleClicked.connect(lambda _: self.on_edit())
        self.root.insertWidget(self.root.count() - 1, self.table, 1)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        rows = self.ctx.achievements.list_all(self.search_edit.text().strip() or None)
        self.table.setRowCount(len(rows))
        for i, a in enumerate(rows):
            self.table.setItem(i, 0, table_item(a["id"], a["id"], Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 1, table_item(a["code"]))
            self.table.setItem(i, 2, table_item(a.get("icon") or ""))
            self.table.setItem(i, 3, table_item(a["name"]))
            self.table.setItem(i, 4, table_item(a.get("condition_label") or a["condition_type"]))
            self.table.setItem(i, 5, table_item(a["threshold"], align=Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 6, table_item(a.get("unlocked_users", 0), align=Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 7, table_item(a.get("description") or ""))
        self.footer.setText(f"共 {len(rows)} 枚徽章（双击行可编辑；新增徽章后，用户已有记录会在下次检测时自动判定解锁）")

    def on_add(self):
        dlg = dialogs.AchievementDialog(self)
        if dlg.exec():
            try:
                self.ctx.achievements.add_achievement(**dlg.data())
                self.refresh()
                self.data_changed.emit()
            except Exception as exc:
                dialogs.error(self, exc)

    def on_edit(self):
        aid = selected_id(self.table)
        if not aid:
            dialogs.warn(self, "请先选中一枚徽章")
            return
        ach = self.ctx.storage.get_achievement(aid)
        if not ach:
            dialogs.warn(self, "徽章不存在")
            return
        dlg = dialogs.AchievementDialog(self, ach)
        if dlg.exec():
            try:
                self.ctx.achievements.update_achievement(aid, **dlg.data())
                self.refresh()
                self.data_changed.emit()
            except Exception as exc:
                dialogs.error(self, exc)

    def on_delete(self):
        aid = selected_id(self.table)
        if not aid:
            dialogs.warn(self, "请先选中一枚徽章")
            return
        ach = self.ctx.storage.get_achievement(aid)
        if not ach:
            return
        if not dialogs.confirm(self, f"确定删除徽章 #{aid}「{ach['name']}」吗？\n所有用户已解锁的这枚徽章记录也会被删除。"):
            return
        try:
            self.ctx.achievements.delete_achievement(aid)
            self.refresh()
            self.data_changed.emit()
        except Exception as exc:
            dialogs.error(self, exc)


# ====================================================================== 管理端数据管理
class AdminDataPage(AdminListPage):
    def __init__(self, ctx, parent=None):
        super().__init__(ctx, "数据管理", "全库备份与恢复、全库导出 / 导入、清空全库业务数据", parent)

        self.info_card = QFrame()
        self.info_card.setObjectName("softCard")
        il = QHBoxLayout(self.info_card)
        il.setContentsMargins(16, 10, 16, 10)
        self.info_label = QLabel("")
        self.info_label.setStyleSheet("background:transparent; color:#2F5D4A; font-weight:600;")
        il.addWidget(self.info_label)
        il.addStretch(1)
        self.root.insertWidget(2, self.info_card)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索备份名称 / 内容")
        self.search_edit.setFixedWidth(210)
        self.search_edit.textChanged.connect(self.refresh_backups)
        self.tag_box = QComboBox()
        self.tag_box.addItems(["全部类型", "手动", "自动"])
        self.tag_box.currentIndexChanged.connect(self.refresh_backups)
        self.add_toolbar(self.search_edit)
        self.add_toolbar(self.tag_box)
        self.add_toolbar_stretch()
        self.add_toolbar_button("＋ 新建全库备份", self.on_create)
        self.add_toolbar_button("重命名", self.on_rename, "secondary")
        self.add_toolbar_button("恢复", self.on_restore, "warn")
        self.add_toolbar_button("删除", self.on_delete, "danger")

        self.table = make_table(["ID", "备份名称", "类型", "大小", "内容摘要", "创建时间"])
        self.table.setColumnWidth(0, 50)
        self.table.setColumnWidth(2, 64)
        self.table.setColumnWidth(3, 72)
        self.table.setColumnWidth(5, 142)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.root.insertWidget(self.root.count() - 1, self.table, 1)

        io_card = QFrame()
        io_card.setObjectName("card")
        iol = QHBoxLayout(io_card)
        iol.setContentsMargins(14, 10, 14, 10)
        iol.setSpacing(8)
        label = QLabel("全库操作：")
        label.setObjectName("muted")
        iol.addWidget(label)
        b1 = QPushButton("📤 导出全库（JSON）")
        b1.clicked.connect(self.on_export)
        b2 = QPushButton("📥 导入全库（覆盖）")
        b2.setObjectName("ghost")
        b2.clicked.connect(self.on_import)
        b3 = QPushButton("🧹 清空全库业务数据")
        b3.setObjectName("danger")
        b3.clicked.connect(self.on_clear_all)
        for b in (b1, b2, b3):
            iol.addWidget(b)
        iol.addStretch(1)
        self.root.addWidget(io_card)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        s = self.ctx.data.summary()
        self.info_label.setText(
            f"存储：{s['storage']}　·　用户 {s['users']}　·　任务 {s['tasks']}　·　记录 {s['records']}　·　"
            f"植物 {s['plants']}　·　徽章 {s['achievements']}　·　目标 {s['goals']}"
            + (f"　·　{self.ctx.notice}" if self.ctx.notice else ""))
        self.refresh_backups()

    def refresh_backups(self):
        tag = self.tag_box.currentText()
        rows = self.ctx.backup.list_backups(owner=0, keyword=self.search_edit.text().strip() or None,
                                            tag=None if tag == "全部类型" else tag)
        self.table.setRowCount(len(rows))
        for i, b in enumerate(rows):
            self.table.setItem(i, 0, table_item(b["id"], b["id"], Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 1, table_item(b["name"]))
            self.table.setItem(i, 2, table_item(b["tag"]))
            self.table.setItem(i, 3, table_item(f"{b.get('size_kb', 0)} KB"))
            self.table.setItem(i, 4, table_item(b.get("summary") or ""))
            self.table.setItem(i, 5, table_item((b.get("created_at") or "")[:16]))
        self.footer.setText(f"共 {len(rows)} 个全库备份（这里只显示管理员创建的全库备份）")

    def on_create(self):
        name, ok = QInputDialog.getText(self, "新建全库备份", "给这次备份起个名字（留空则自动命名）：")
        if not ok:
            return
        try:
            b = self.ctx.backup.create_backup(owner=0, name=name.strip(), tag="手动")
            self.refresh_backups()
            dialogs.info(self, f"💾 全库备份 #{b['id']} 创建成功：{b['name']}\n{b['summary']}")
        except Exception as exc:
            dialogs.error(self, exc)

    def on_rename(self):
        bid = selected_id(self.table)
        if not bid:
            dialogs.warn(self, "请先选中一条备份")
            return
        current = next((b["name"] for b in self.ctx.backup.list_backups(owner=0) if b["id"] == bid), "")
        name, ok = QInputDialog.getText(self, "重命名备份", "新的备份名称：", text=current)
        if not ok:
            return
        try:
            self.ctx.backup.rename_backup(bid, name)
            self.refresh_backups()
        except Exception as exc:
            dialogs.error(self, exc)

    def on_restore(self):
        bid = selected_id(self.table)
        if not bid:
            dialogs.warn(self, "请先选中一条备份")
            return
        if not dialogs.confirm(self, f"确定用全库备份 #{bid} 恢复吗？\n这会清空当前全库的用户、任务、记录、植物、目标与解锁记录，再写入备份内容！"):
            return
        try:
            res = self.ctx.backup.restore_backup(bid)
            self.refresh()
            self.data_changed.emit()
            dialogs.info(self, f"♻️ 全库恢复完成：{res}")
        except Exception as exc:
            dialogs.error(self, exc)

    def on_delete(self):
        bid = selected_id(self.table)
        if not bid:
            dialogs.warn(self, "请先选中一条备份")
            return
        if not dialogs.confirm(self, f"确定删除全库备份 #{bid} 吗？删除后无法找回。"):
            return
        try:
            self.ctx.backup.delete_backup(bid)
            self.refresh_backups()
        except Exception as exc:
            dialogs.error(self, exc)

    def on_export(self):
        ensure_dirs()
        default = str(EXPORT_DIR / f"focus_garden_full_{now_str()[:10]}.json")
        path, _ = QFileDialog.getSaveFileName(self, "导出全库数据", default, "JSON 文件 (*.json)")
        if not path:
            return
        try:
            self.ctx.data.export_to_file(path, user_id=None)
            dialogs.info(self, f"📤 全库数据已导出到：\n{path}")
        except Exception as exc:
            dialogs.error(self, exc)

    def on_import(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择全库 JSON 备份文件", str(EXPORT_DIR), "JSON 文件 (*.json)")
        if not path:
            return
        if not dialogs.confirm(self, "导入全库会先清空当前全库业务数据（用户、任务、记录、植物、目标、徽章解锁），确定继续吗？"):
            return
        try:
            res = self.ctx.data.import_from_file(path, user_id=None, replace=True)
            self.refresh()
            self.data_changed.emit()
            dialogs.info(self, f"📥 全库导入完成：{res}")
        except Exception as exc:
            dialogs.error(self, exc)

    def on_clear_all(self):
        if not dialogs.confirm(self, "【高危操作】确定清空全库业务数据吗？\n所有用户、任务、记录、植物、目标与徽章解锁都会被清空（管理员账号和徽章定义保留）。"):
            return
        text, ok = QInputDialog.getText(self, "再次确认", "请输入“清空”两个字以确认此操作：")
        if not ok:
            return
        if text.strip() != "清空":
            dialogs.warn(self, "输入不正确，已取消清空")
            return
        try:
            self.ctx.data.clear_all()
            self.refresh()
            self.data_changed.emit()
            dialogs.info(self, "🧹 已清空全库业务数据。")
        except Exception as exc:
            dialogs.error(self, exc)