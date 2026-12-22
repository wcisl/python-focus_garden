# -*- coding: utf-8 -*-
"""用户端 · 模块 2 专注花园：QPainter 植物卡片墙 + 新增 / 编辑 / 删除 + 搜索筛选。"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
                             QVBoxLayout, QWidget)

from core.defaults import SPECIES_LIST
from gui import dialogs
from gui.widgets import FlowLayout, PlantCard, clear_layout, page_header


class GardenPage(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, ctx, user, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.user = user
        self.cards = {}
        self.selected_id = None
        self.setObjectName("pageRoot")
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 20)
        root.setSpacing(12)

        root.addWidget(page_header("专注花园", "专注完成长出一棵植物，中途放弃就会枯萎——这里记录着你的每一次专注"))

        bar_card = QFrame()
        bar_card.setObjectName("card")
        bar = QHBoxLayout(bar_card)
        bar.setContentsMargins(14, 10, 14, 10)
        bar.setSpacing(8)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索植物名称 / 品种 / 备注")
        self.search_edit.setFixedWidth(240)
        self.search_edit.textChanged.connect(self.refresh)
        self.stage_box = QComboBox()
        self.stage_box.addItems(["全部状态", "已成熟", "生长中", "已枯萎"])
        self.stage_box.currentIndexChanged.connect(self.refresh)
        self.species_box = QComboBox()
        self.species_box.addItems(["全部品种"] + SPECIES_LIST)
        self.species_box.currentIndexChanged.connect(self.refresh)
        bar.addWidget(self.search_edit)
        bar.addWidget(self.stage_box)
        bar.addWidget(self.species_box)
        bar.addStretch(1)
        btn_add = QPushButton("＋ 种一棵植物")
        btn_add.clicked.connect(self.on_add)
        btn_edit = QPushButton("编辑")
        btn_edit.setObjectName("secondary")
        btn_edit.clicked.connect(self.on_edit)
        btn_del = QPushButton("删除")
        btn_del.setObjectName("danger")
        btn_del.clicked.connect(self.on_delete)
        for b in (btn_add, btn_edit, btn_del):
            bar.addWidget(b)
        root.addWidget(bar_card)

        self.summary_label = QLabel("")
        self.summary_label.setObjectName("muted")
        root.addWidget(self.summary_label)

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
        stage = self.stage_box.currentText()
        species = self.species_box.currentText()
        plants = self.ctx.garden.list_plants(
            self.user["id"], keyword=self.search_edit.text().strip() or None,
            stage=None if stage == "全部状态" else stage,
            species=None if species == "全部品种" else species,
        )
        clear_layout(self.flow)
        self.cards = {}
        if not plants:
            empty = QLabel("🌱 花园里还没有符合条件的植物\n完成一次专注，或点击右上角“种一棵植物”开始吧")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color:#7A8C84; font-size:15px; padding:60px 0;")
            empty.setMinimumWidth(600)
            self.flow.addWidget(empty)
        for p in plants:
            card = PlantCard(p)
            card.clicked.connect(self.on_card_clicked)
            self.cards[p["id"]] = card
            self.flow.addWidget(card)
            if p["id"] == self.selected_id:
                card.set_selected(True)
        if self.selected_id not in self.cards:
            self.selected_id = None
        st = self.ctx.garden.stats(self.user["id"])
        self.summary_label.setText(
            f"🌳 花园共有 {st['total']} 棵植物：已成熟 {st['mature']} · 生长中 {st['growing']} · 已枯萎 {st['withered']}"
            f"　　当前筛选显示 {len(plants)} 棵（单击选中，双击编辑）"
        )

    def on_card_clicked(self, plant_id):
        if self.selected_id in self.cards:
            self.cards[self.selected_id].set_selected(False)
        self.selected_id = plant_id
        if plant_id in self.cards:
            self.cards[plant_id].set_selected(True)

    def on_add(self):
        dlg = dialogs.PlantDialog(self)
        if dlg.exec():
            try:
                d = dlg.data()
                p = self.ctx.garden.add_plant(self.user["id"], **d)
                self.refresh()
                self.data_changed.emit()
                dialogs.info(self, f"🌱 已种下【{p['name']}】（{p['species']} · {p['stage']}）")
            except Exception as exc:
                dialogs.error(self, exc)

    def on_edit(self):
        if not self.selected_id:
            dialogs.warn(self, "请先单击选中一棵植物")
            return
        try:
            plant = self.ctx.garden.get_plant(self.user["id"], self.selected_id)
        except Exception as exc:
            dialogs.error(self, exc)
            return
        dlg = dialogs.PlantDialog(self, plant)
        if dlg.exec():
            try:
                self.ctx.garden.update_plant(self.user["id"], self.selected_id, **dlg.data())
                self.refresh()
                self.data_changed.emit()
            except Exception as exc:
                dialogs.error(self, exc)

    def on_delete(self):
        if not self.selected_id:
            dialogs.warn(self, "请先单击选中一棵植物")
            return
        if not dialogs.confirm(self, f"确定从花园中删除植物 #{self.selected_id} 吗？"):
            return
        try:
            self.ctx.garden.delete_plant(self.user["id"], self.selected_id)
            self.selected_id = None
            self.refresh()
            self.data_changed.emit()
        except Exception as exc:
            dialogs.error(self, exc)