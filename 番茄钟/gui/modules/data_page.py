# -*- coding: utf-8 -*-
"""用户端 · 模块 6 数据管理：存储状态、备份列表 CRUD（新建 / 重命名 / 恢复 / 删除）、导入导出、清空。"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QFileDialog, QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
                             QPushButton, QVBoxLayout, QWidget)

from config import EXPORT_DIR, ensure_dirs
from gui import dialogs
from gui.widgets import make_table, page_header, selected_id, table_item


class DataPage(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, ctx, user, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.user = user
        self.setObjectName("pageRoot")
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 20)
        root.setSpacing(12)

        root.addWidget(page_header("数据管理", "查看当前存储方式，备份 / 恢复你的花园数据，也可以导入导出 JSON 或 CSV"))

        # -------- 存储信息 --------
        info_card = QFrame()
        info_card.setObjectName("card")
        il = QHBoxLayout(info_card)
        il.setContentsMargins(18, 14, 18, 14)
        il.setSpacing(18)
        left = QVBoxLayout()
        self.storage_label = QLabel("")
        self.storage_label.setStyleSheet("font-size:18px; font-weight:700; color:#2F7D5B;")
        self.notice_label = QLabel("")
        self.notice_label.setWordWrap(True)
        self.notice_label.setObjectName("muted")
        left.addWidget(self.storage_label)
        left.addWidget(self.notice_label)
        il.addLayout(left, 1)
        self.counts_label = QLabel("")
        self.counts_label.setStyleSheet("font-size:14px; color:#456055;")
        self.counts_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        il.addWidget(self.counts_label)
        root.addWidget(info_card)

        # -------- 备份管理 --------
        backup_card = QFrame()
        backup_card.setObjectName("card")
        bl = QVBoxLayout(backup_card)
        bl.setContentsMargins(16, 12, 16, 14)
        bl.setSpacing(8)
        b_head = QHBoxLayout()
        b_title = QLabel("我的备份")
        b_title.setObjectName("sectionTitle")
        b_head.addWidget(b_title)
        b_head.addSpacing(10)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索备份名称 / 内容")
        self.search_edit.setFixedWidth(210)
        self.search_edit.textChanged.connect(self.refresh_backups)
        self.tag_box = QComboBox()
        self.tag_box.addItems(["全部类型", "手动", "自动"])
        self.tag_box.currentIndexChanged.connect(self.refresh_backups)
        b_head.addWidget(self.search_edit)
        b_head.addWidget(self.tag_box)
        b_head.addStretch(1)
        btn_new = QPushButton("＋ 新建备份")
        btn_new.clicked.connect(self.on_create)
        btn_rename = QPushButton("重命名")
        btn_rename.setObjectName("secondary")
        btn_rename.clicked.connect(self.on_rename)
        btn_restore = QPushButton("恢复")
        btn_restore.setObjectName("warn")
        btn_restore.clicked.connect(self.on_restore)
        btn_del = QPushButton("删除")
        btn_del.setObjectName("danger")
        btn_del.clicked.connect(self.on_delete)
        for b in (btn_new, btn_rename, btn_restore, btn_del):
            b_head.addWidget(b)
        bl.addLayout(b_head)

        self.table = make_table(["ID", "备份名称", "类型", "大小", "内容摘要", "创建时间"])
        self.table.setColumnWidth(0, 50)
        self.table.setColumnWidth(2, 64)
        self.table.setColumnWidth(3, 70)
        self.table.setColumnWidth(5, 142)
        from PyQt6.QtWidgets import QHeaderView
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table.setMinimumHeight(200)
        bl.addWidget(self.table)
        root.addWidget(backup_card, 1)

        # -------- 导入导出 --------
        io_card = QFrame()
        io_card.setObjectName("card")
        ol = QVBoxLayout(io_card)
        ol.setContentsMargins(16, 12, 16, 14)
        ol.setSpacing(8)
        io_title = QLabel("导入 / 导出 / 清空")
        io_title.setObjectName("sectionTitle")
        ol.addWidget(io_title)
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        b1 = QPushButton("📤 导出个人数据（JSON）")
        b1.clicked.connect(self.on_export_json)
        b2 = QPushButton("📊 导出记录（CSV）")
        b2.setObjectName("secondary")
        b2.clicked.connect(self.on_export_csv)
        b3 = QPushButton("📥 导入（合并）")
        b3.setObjectName("ghost")
        b3.clicked.connect(lambda: self.on_import(replace=False))
        b4 = QPushButton("📥 导入（覆盖）")
        b4.setObjectName("ghost")
        b4.clicked.connect(lambda: self.on_import(replace=True))
        b5 = QPushButton("🧹 清空我的数据")
        b5.setObjectName("danger")
        b5.clicked.connect(self.on_clear)
        for b in (b1, b2, b3, b4, b5):
            btn_row.addWidget(b)
        btn_row.addStretch(1)
        ol.addLayout(btn_row)
        hint = QLabel("说明：导出文件为 UTF-8 编码的 JSON / CSV；“覆盖导入”会先清空你当前的任务、记录、植物、目标与已解锁徽章再写入。"
                      "当 MySQL 连接失败时，数据自动保存在 data/focus_garden.json。")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        ol.addWidget(hint)
        root.addWidget(io_card)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        s = self.ctx.data.summary(self.user["id"])
        self.storage_label.setText(f"当前存储：{s['storage']}")
        notice = self.ctx.notice or ("MySQL 连接正常，数据实时写入数据库 focus_garden" if s["storage"] == "MySQL"
                                     else "当前使用本地文件 / 内存存储")
        self.notice_label.setText(notice)
        self.counts_label.setText(
            f"我的数据：任务 {s['tasks']} · 记录 {s['records']} · 植物 {s['plants']} · 目标 {s['goals']} · 已解锁徽章 {s['achievements']}")
        self.refresh_backups()

    def refresh_backups(self):
        tag = self.tag_box.currentText()
        rows = self.ctx.backup.list_backups(
            owner=self.user["id"], keyword=self.search_edit.text().strip() or None,
            tag=None if tag == "全部类型" else tag)
        self.table.setRowCount(len(rows))
        for i, b in enumerate(rows):
            self.table.setItem(i, 0, table_item(b["id"], b["id"], Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 1, table_item(b["name"]))
            self.table.setItem(i, 2, table_item(b["tag"]))
            self.table.setItem(i, 3, table_item(f"{b.get('size_kb', 0)} KB"))
            self.table.setItem(i, 4, table_item(b.get("summary") or ""))
            self.table.setItem(i, 5, table_item((b.get("created_at") or "")[:16]))

    # ------------------------------------------------------------ 备份操作
    def on_create(self):
        name, ok = QInputDialog.getText(self, "新建备份", "给这次备份起个名字（留空则自动命名）：")
        if not ok:
            return
        try:
            b = self.ctx.backup.create_backup(owner=self.user["id"], name=name.strip(), tag="手动")
            self.refresh_backups()
            dialogs.info(self, f"💾 备份 #{b['id']} 创建成功：{b['name']}\n{b['summary']}")
        except Exception as exc:
            dialogs.error(self, exc)

    def on_rename(self):
        bid = selected_id(self.table)
        if not bid:
            dialogs.warn(self, "请先选中一条备份")
            return
        current = next((b["name"] for b in self.ctx.backup.list_backups(owner=self.user["id"]) if b["id"] == bid), "")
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
        if not dialogs.confirm(self, f"确定用备份 #{bid} 恢复吗？\n这会先清空你当前的任务、记录、植物、目标与徽章，再写入备份内容。"):
            return
        try:
            res = self.ctx.backup.restore_backup(bid)
            self.refresh()
            self.data_changed.emit()
            dialogs.info(self, f"♻️ 恢复完成：任务 {res.get('tasks', 0)} · 记录 {res.get('records', 0)} · "
                               f"植物 {res.get('plants', 0)} · 目标 {res.get('goals', 0)}")
        except Exception as exc:
            dialogs.error(self, exc)

    def on_delete(self):
        bid = selected_id(self.table)
        if not bid:
            dialogs.warn(self, "请先选中一条备份")
            return
        if not dialogs.confirm(self, f"确定删除备份 #{bid} 吗？删除后无法找回。"):
            return
        try:
            self.ctx.backup.delete_backup(bid)
            self.refresh_backups()
        except Exception as exc:
            dialogs.error(self, exc)

    # ------------------------------------------------------------ 导入导出
    def on_export_json(self):
        ensure_dirs()
        default = str(EXPORT_DIR / f"{self.user['username']}_focus_garden.json")
        path, _ = QFileDialog.getSaveFileName(self, "导出个人数据", default, "JSON 文件 (*.json)")
        if not path:
            return
        try:
            self.ctx.data.export_to_file(path, user_id=self.user["id"])
            dialogs.info(self, f"📤 已导出到：\n{path}")
        except Exception as exc:
            dialogs.error(self, exc)

    def on_export_csv(self):
        ensure_dirs()
        default = str(EXPORT_DIR / f"{self.user['username']}_pomodoro_records.csv")
        path, _ = QFileDialog.getSaveFileName(self, "导出番茄记录 CSV", default, "CSV 文件 (*.csv)")
        if not path:
            return
        try:
            n = self.ctx.data.export_records_csv(path, self.user["id"])
            dialogs.info(self, f"📊 已导出 {n} 条记录到：\n{path}")
        except Exception as exc:
            dialogs.error(self, exc)

    def on_import(self, replace=False):
        path, _ = QFileDialog.getOpenFileName(self, "选择要导入的 JSON 文件", str(EXPORT_DIR), "JSON 文件 (*.json)")
        if not path:
            return
        if replace and not dialogs.confirm(self, "“覆盖导入”会先清空你当前的全部个人数据，确定继续吗？"):
            return
        try:
            res = self.ctx.data.import_from_file(path, user_id=self.user["id"], replace=replace)
            self.refresh()
            self.data_changed.emit()
            dialogs.info(self, f"📥 导入完成：任务 {res['tasks']} · 记录 {res['records']} · 植物 {res['plants']} · "
                               f"目标 {res['goals']} · 徽章 {res['achievements']}")
        except Exception as exc:
            dialogs.error(self, exc)

    def on_clear(self):
        if not dialogs.confirm(self, "确定清空你的全部任务、记录、植物、目标与已解锁徽章吗？\n（账号会保留，操作不可恢复，建议先新建备份）"):
            return
        try:
            self.ctx.data.clear_user(self.user["id"])
            self.refresh()
            self.data_changed.emit()
            dialogs.info(self, "🧹 已清空你的全部个人数据，账号仍然保留。")
        except Exception as exc:
            dialogs.error(self, exc)