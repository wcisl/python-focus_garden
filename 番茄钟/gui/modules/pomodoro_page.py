# -*- coding: utf-8 -*-
"""用户端 · 模块 1 番茄钟核心：25/5 计时、暂停、跳过、自定义时长 + 番茄记录管理。

计时由 QTimer 驱动；计时结束 / 放弃后调用 PomodoroService，
由业务层完成“记录 + 长植物 / 枯萎 + 成就检测”。
"""
import random
import time

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton,
                             QSpinBox, QVBoxLayout, QWidget)

from config import (COLORS, DEFAULT_FOCUS_MIN, DEFAULT_LONG_BREAK_MIN, DEFAULT_SHORT_BREAK_MIN,
                    DISTRACTION_LIMIT_SECONDS)
from core.defaults import SPECIES_LIST
from core.utils import fmt_minutes, now_str, to_dt
from gui import dialogs
from gui.widgets import (PlantWidget, StatCard, TimerRing, make_table, page_header, selected_id, table_item)
from services import ServiceError

MODE_MINUTES = {"专注": DEFAULT_FOCUS_MIN, "短休息": DEFAULT_SHORT_BREAK_MIN, "长休息": DEFAULT_LONG_BREAK_MIN}


class PomodoroPage(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, ctx, user, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.user = user
        self.setObjectName("pageRoot")

        # -------- 计时状态 --------
        self.mode = "专注"
        self.total_seconds = DEFAULT_FOCUS_MIN * 60
        self.remain_seconds = float(self.total_seconds)
        self.running = False
        self.paused = False
        self.last_mono = 0.0
        self.paused_at = 0.0
        self.started_at = None          # 本轮开始时间字符串
        self.session_task_id = None
        self.session_note = ""
        self.preview_species = random.choice(SPECIES_LIST)

        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self._tick)

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 20, 26, 18)
        root.setSpacing(12)
        root.addWidget(page_header("番茄钟", "25 分钟专注 + 5 分钟休息：专注一次长一棵植物，分心或放弃它就会枯萎"))

        # ============================================================ 上半部分：三张卡片
        top = QHBoxLayout()
        top.setSpacing(14)

        # ---------- 左：计时器 ----------
        left = QFrame()
        left.setObjectName("card")
        left.setFixedWidth(375)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(18, 14, 18, 14)
        ll.setSpacing(8)

        mode_row = QHBoxLayout()
        mode_row.setSpacing(6)
        self.mode_buttons = {}
        for name, text in (("专注", "🍅 专注 25"), ("短休息", "☕ 短休息 5"), ("长休息", "🌙 长休息 15")):
            b = QPushButton(text)
            b.setObjectName("modeBtn")
            b.setCheckable(True)
            b.setAutoExclusive(True)
            b.clicked.connect(lambda checked, n=name: self._on_mode_clicked(n))
            self.mode_buttons[name] = b
            mode_row.addWidget(b)
        self.mode_buttons["专注"].setChecked(True)
        ll.addLayout(mode_row)

        self.ring = TimerRing()
        ll.addWidget(self.ring, 1)

        custom_row = QHBoxLayout()
        custom_row.addStretch(1)
        custom_row.addWidget(QLabel("自定义时长："))
        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(1, 180)
        self.duration_spin.setSuffix(" 分钟")
        self.duration_spin.setValue(DEFAULT_FOCUS_MIN)
        self.duration_spin.valueChanged.connect(self._on_duration_changed)
        custom_row.addWidget(self.duration_spin)
        custom_row.addStretch(1)
        ll.addLayout(custom_row)

        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(8)
        self.btn_toggle = QPushButton("▶ 开始")
        self.btn_toggle.clicked.connect(self._on_toggle)
        self.btn_abandon = QPushButton("💧 放弃")
        self.btn_abandon.setObjectName("danger")
        self.btn_abandon.setEnabled(False)
        self.btn_abandon.clicked.connect(self._on_abandon)
        self.btn_skip = QPushButton("⏭ 跳过")
        self.btn_skip.setObjectName("secondary")
        self.btn_skip.setEnabled(False)
        self.btn_skip.clicked.connect(self._on_skip)
        ctrl_row.addWidget(self.btn_toggle, 2)
        ctrl_row.addWidget(self.btn_abandon, 1)
        ctrl_row.addWidget(self.btn_skip, 1)
        ll.addLayout(ctrl_row)
        top.addWidget(left)

        # ---------- 中：任务绑定 + 植物预览 ----------
        mid = QFrame()
        mid.setObjectName("card")
        ml = QVBoxLayout(mid)
        ml.setContentsMargins(18, 14, 18, 12)
        ml.setSpacing(8)
        mid_title = QLabel("本轮专注")
        mid_title.setObjectName("sectionTitle")
        ml.addWidget(mid_title)

        task_row = QHBoxLayout()
        task_row.addWidget(QLabel("绑定任务"))
        self.task_box = QComboBox()
        self.task_box.currentIndexChanged.connect(self._on_task_changed)
        task_row.addWidget(self.task_box, 1)
        ml.addLayout(task_row)

        note_row = QHBoxLayout()
        note_row.addWidget(QLabel("专注备注"))
        self.note_edit = QLineEdit()
        self.note_edit.setPlaceholderText("这一轮要做什么？（可选）")
        self.note_edit.setProperty("auto_filled", True)
        self.note_edit.textEdited.connect(lambda _: self.note_edit.setProperty("auto_filled", False))
        note_row.addWidget(self.note_edit, 1)
        ml.addLayout(note_row)

        self.preview = PlantWidget(self, species=self.preview_species, progress=0.12, stage="生长中")
        self.preview.setMinimumHeight(150)
        ml.addWidget(self.preview, 1)

        self.preview_label = QLabel("")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setStyleSheet("font-size:14px; font-weight:600; color:#2F7D5B;")
        ml.addWidget(self.preview_label)

        self.tip_label = QLabel(f"小提示：暂停超过 {DISTRACTION_LIMIT_SECONDS} 秒会被判定为分心，本轮植物会枯萎")
        self.tip_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.tip_label.setObjectName("muted")
        self.tip_label.setWordWrap(True)
        ml.addWidget(self.tip_label)
        top.addWidget(mid, 1)

        # ---------- 右：今日概览 ----------
        right = QFrame()
        right.setObjectName("card")
        right.setFixedWidth(225)
        rl = QVBoxLayout(right)
        rl.setContentsMargins(14, 14, 14, 14)
        rl.setSpacing(10)
        r_title = QLabel("今日概览")
        r_title.setObjectName("sectionTitle")
        rl.addWidget(r_title)
        self.card_today_min = StatCard("今日专注", "0 分钟", "")
        self.card_today_cnt = StatCard("今日番茄", "0 个", "")
        self.card_streak = StatCard("连续专注", "0 天", "")
        self.card_plants = StatCard("花园植物", "0 棵", "")
        for c in (self.card_today_min, self.card_today_cnt, self.card_streak, self.card_plants):
            c.layout().setContentsMargins(14, 10, 14, 10)
            c.value_label.setStyleSheet(f"font-size:22px; font-weight:700; color:{COLORS['primary_dark']};")
            rl.addWidget(c)
        rl.addStretch(1)
        top.addWidget(right)

        root.addLayout(top, 5)

        # ============================================================ 下半部分：番茄记录列表
        rec_card = QFrame()
        rec_card.setObjectName("card")
        rec_layout = QVBoxLayout(rec_card)
        rec_layout.setContentsMargins(16, 12, 16, 12)
        rec_layout.setSpacing(8)

        rec_head = QHBoxLayout()
        rec_title = QLabel("番茄记录")
        rec_title.setObjectName("sectionTitle")
        rec_head.addWidget(rec_title)
        rec_head.addSpacing(10)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索任务 / 备注")
        self.search_edit.setFixedWidth(200)
        self.search_edit.textChanged.connect(self.refresh_records)
        self.status_box = QComboBox()
        self.status_box.addItems(["全部状态", "完成", "放弃"])
        self.status_box.currentIndexChanged.connect(self.refresh_records)
        self.kind_box = QComboBox()
        self.kind_box.addItems(["全部类型", "专注", "短休息", "长休息"])
        self.kind_box.currentIndexChanged.connect(self.refresh_records)
        rec_head.addWidget(self.search_edit)
        rec_head.addWidget(self.status_box)
        rec_head.addWidget(self.kind_box)
        rec_head.addStretch(1)
        btn_add = QPushButton("＋ 补录")
        btn_add.setToolTip("手动补录一条番茄记录（例如忘记开计时器的线下专注）")
        btn_add.clicked.connect(self.on_add_record)
        btn_edit = QPushButton("编辑")
        btn_edit.setObjectName("secondary")
        btn_edit.clicked.connect(self.on_edit_record)
        btn_del = QPushButton("删除")
        btn_del.setObjectName("danger")
        btn_del.clicked.connect(self.on_delete_record)
        for b in (btn_add, btn_edit, btn_del):
            rec_head.addWidget(b)
        rec_layout.addLayout(rec_head)

        self.table = make_table(["ID", "开始时间", "类型", "时长(分)", "状态", "绑定任务", "备注"], stretch_last=True)
        self.table.setColumnWidth(0, 48)
        self.table.setColumnWidth(1, 142)
        self.table.setColumnWidth(2, 66)
        self.table.setColumnWidth(3, 74)
        self.table.setColumnWidth(4, 60)
        self.table.setColumnWidth(5, 170)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        self.table.doubleClicked.connect(lambda _: self.on_edit_record())
        rec_layout.addWidget(self.table)
        root.addWidget(rec_card, 4)

        self._update_controls()

    # ============================================================ 生命周期
    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        self._refresh_tasks()
        self.refresh_records()
        self._refresh_overview()
        self._update_ring()

    def _refresh_tasks(self):
        if self.running or self.paused:
            return
        current = self.task_box.currentData()
        pending = self.ctx.tasks.pending_tasks(self.user["id"])
        self.task_box.blockSignals(True)
        self.task_box.clear()
        self.task_box.addItem("🌿 自由专注（不绑定任务）", None)
        for t in pending:
            icon = {"高": "🔴", "中": "🟡", "低": "🟢"}.get(t["priority"], "")
            self.task_box.addItem(f"#{t['id']} {icon} {t['title']}（{t['pomodoro_done']}/{t['est_pomodoros']}）", t["id"])
        idx = self.task_box.findData(current)
        if idx >= 0:
            self.task_box.setCurrentIndex(idx)
        self.task_box.blockSignals(False)

    def _refresh_overview(self):
        s = self.ctx.stats.summary(self.user["id"])
        self.card_today_min.set_value(f"{s['today_minutes']} 分钟")
        self.card_today_cnt.set_value(f"{s['today_count']} 个")
        self.card_streak.set_value(f"{s['streak']} 天")
        self.card_plants.set_value(f"{s['total_plants']} 棵")

    def refresh_records(self):
        status = self.status_box.currentText()
        kind = self.kind_box.currentText()
        rows = self.ctx.pomodoro.list_records(
            self.user["id"], keyword=self.search_edit.text().strip() or None,
            status=None if status == "全部状态" else status,
            kind=None if kind == "全部类型" else kind,
        )
        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            self.table.setItem(i, 0, table_item(r["id"], r["id"], Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 1, table_item((r.get("started_at") or "")[:16]))
            self.table.setItem(i, 2, table_item(r["kind"]))
            self.table.setItem(i, 3, table_item(r["duration_min"], align=Qt.AlignmentFlag.AlignCenter))
            self.table.setItem(i, 4, table_item(r["status"]))
            self.table.setItem(i, 5, table_item(r.get("task_title") or "自由专注"))
            self.table.setItem(i, 6, table_item(r.get("note") or ""))

    # ============================================================ 模式 / 时长
    def _on_mode_clicked(self, name):
        if self.running or self.paused:
            # 计时中不允许切换模式，恢复按钮选中状态
            self.mode_buttons[self.mode].setChecked(True)
            dialogs.warn(self, "计时进行中，请先完成或放弃本轮再切换模式")
            return
        self._set_mode(name)

    def _set_mode(self, name):
        self.mode = name
        if name in self.mode_buttons:
            self.mode_buttons[name].setChecked(True)
        default = MODE_MINUTES[name]
        self.duration_spin.blockSignals(True)
        self.duration_spin.setValue(default)
        self.duration_spin.blockSignals(False)
        self.total_seconds = default * 60
        self.remain_seconds = float(self.total_seconds)
        self.preview_species = random.choice(SPECIES_LIST)
        self._update_controls()
        self._update_ring()

    def _on_duration_changed(self, value):
        if self.running or self.paused:
            return
        self.total_seconds = int(value) * 60
        self.remain_seconds = float(self.total_seconds)
        self._update_ring()

    # ============================================================ 计时控制
    def _on_toggle(self):
        if self.running:
            self._pause()
        elif self.paused:
            self._resume()
        else:
            self._start()

    def _start(self):
        self.total_seconds = max(1, self.duration_spin.value()) * 60
        self.remain_seconds = float(self.total_seconds)
        self.started_at = now_str()
        self.session_task_id = self.task_box.currentData()
        self.session_note = self.note_edit.text().strip()
        if self.mode == "专注":
            self.preview_species = random.choice(SPECIES_LIST)
        self.running = True
        self.paused = False
        self.last_mono = time.monotonic()
        self.timer.start()
        self._update_controls()
        self._update_ring()

    def _pause(self):
        if not self.running:
            return
        self.running = False
        self.paused = True
        self.paused_at = time.monotonic()
        self._update_controls()
        self._update_ring()

    def _resume(self):
        if not self.paused:
            return
        self.paused = False
        self.running = True
        self.last_mono = time.monotonic()
        self._update_controls()
        self._update_ring()

    def _tick(self):
        if self.paused:
            paused_for = time.monotonic() - self.paused_at
            if paused_for > DISTRACTION_LIMIT_SECONDS:
                # 暂停超时：判定为分心，本轮直接枯萎
                self._finish(completed=False, note=f"暂停超过 {DISTRACTION_LIMIT_SECONDS} 秒，判定为分心")
                return
            self._update_ring()
            return
        if not self.running:
            return
        now = time.monotonic()
        self.remain_seconds = max(0.0, self.remain_seconds - (now - self.last_mono))
        self.last_mono = now
        if self.remain_seconds <= 0:
            self._finish(completed=True)
            return
        self._update_ring()

    def _on_abandon(self):
        if not (self.running or self.paused):
            return
        if not dialogs.confirm(self, "确定放弃本轮吗？\n放弃后这棵植物会枯萎，本轮也不会计入专注时长。"):
            return
        self._finish(completed=False, note="中途放弃")

    def _on_skip(self):
        if self.mode == "专注":
            return
        self.timer.stop()
        self.running = False
        self.paused = False
        self._set_mode("专注")
        self._update_controls()

    def _finish(self, completed, note=""):
        self.timer.stop()
        was_mode = self.mode
        was_running_or_paused = self.running or self.paused
        self.running = False
        self.paused = False
        duration_min = max(1, int(round(self.total_seconds / 60)))
        started = self.started_at or now_str()
        plant, record, unlocked = None, None, []

        try:
            if was_mode == "专注":
                if completed:
                    res = self.ctx.pomodoro.complete_focus(
                        self.user["id"], self.session_task_id, duration_min, started_at=started,
                        ended_at=now_str(), note=self.session_note, species=self.preview_species)
                else:
                    elapsed_min = max(0.0, (self.total_seconds - self.remain_seconds) / 60.0)
                    res = self.ctx.pomodoro.abandon_focus(
                        self.user["id"], self.session_task_id, duration_min, elapsed_min=elapsed_min,
                        started_at=started, note=note or "中途放弃", species=self.preview_species)
                plant, record, unlocked = res["plant"], res["record"], res["unlocked"]
            else:
                if completed and was_running_or_paused:
                    self.ctx.pomodoro.add_record(
                        self.user["id"], None, kind=was_mode, duration_min=duration_min, status="完成",
                        started_at=started, ended_at=now_str(), note="休息一下")
                record = None
        except Exception as exc:
            dialogs.error(self, exc)

        # 恢复空闲状态
        self.remain_seconds = float(self.total_seconds)
        self.refresh()
        self.data_changed.emit()

        if was_mode == "专注":
            if completed and plant and record:
                self.preview.set_plant(self.preview_species, 1.0, "已成熟")
                self.preview_label.setText(f"🌳 {plant['name']} 长大成熟啦！")
                dialogs.CelebrationDialog(plant, record, self).exec()
                if unlocked:
                    dialogs.UnlockedDialog(unlocked, self).exec()
                self._set_mode("短休息")
            elif plant:
                self.preview.set_plant(self.preview_species, max(0.05, plant["progress"] / 100.0), "已枯萎")
                self.preview_label.setText(f"🥀 {plant['name']} 枯萎了（完成度 {plant['progress']}%）")
                self._refresh_overview()
                dialogs.info(self, f"💧 本轮专注中断，{plant['name']}枯萎了。\n休息一下，再来一轮吧！")
                self._set_mode("专注")
        else:
            if completed and was_running_or_paused:
                self._set_mode("专注")
                dialogs.info(self, "☕ 休息结束，准备开始下一轮专注吧！")
        self._update_controls()

    # ============================================================ 界面刷新
    def _on_task_changed(self, index):
        """选择任务时自动带出“这一轮要做什么”的备注提示。"""
        if self.running or self.paused:
            return
        task_id = self.task_box.itemData(index)
        if self.note_edit.property("auto_filled"):
            title = ""
            if task_id:
                for t in self.ctx.tasks.pending_tasks(self.user["id"]):
                    if t["id"] == task_id:
                        title = t["title"]
                        break
            self.note_edit.setText(title)

    def _update_controls(self):
        idle = not self.running and not self.paused
        if self.running:
            self.btn_toggle.setText("⏸ 暂停")
        elif self.paused:
            self.btn_toggle.setText("▶ 继续")
        else:
            self.btn_toggle.setText("▶ 开始专注" if self.mode == "专注" else "▶ 开始休息")
        self.btn_abandon.setEnabled(not idle)
        self.btn_skip.setEnabled((not idle) and self.mode != "专注")
        if self.mode == "专注" and not idle:
            self.btn_skip.setToolTip("专注中不能跳过，只能选择放弃")
        else:
            self.btn_skip.setToolTip("跳过本轮休息，直接回到专注模式")
        self.duration_spin.setEnabled(idle)
        self.task_box.setEnabled(idle)
        self.note_edit.setEnabled(idle)
        for b in self.mode_buttons.values():
            b.setEnabled(idle)

    def _update_ring(self):
        if self.running:
            state = "专注中" if self.mode == "专注" else "休息中"
        elif self.paused:
            left = max(0, int(DISTRACTION_LIMIT_SECONDS - (time.monotonic() - self.paused_at)))
            state = f"已暂停 · {left} 秒内继续"
        else:
            state = "准备开始"
        self.ring.set_values(self.total_seconds, self.remain_seconds, self.mode, state)

        if self.mode == "专注":
            if self.running or self.paused:
                progress = 1 - self.remain_seconds / max(1, self.total_seconds)
                self.preview.set_plant(self.preview_species, progress, "生长中")
                self.preview_label.setText(f"🌱 {self.preview_species} 生长中 {int(progress * 100)}%")
            elif not self.preview.stage == "已枯萎":
                self.preview.set_plant(self.preview_species, 0.12, "生长中")
                self.preview_label.setText("开始专注后，这里会长出一棵新植物")
        else:
            self.preview.set_plant(self.preview_species, 1.0, "已成熟")
            self.preview_label.setText("🌿 休息时间：看看窗外的绿色吧")

    # ============================================================ 记录 CRUD
    def _all_tasks(self):
        return self.ctx.tasks.list_tasks(self.user["id"])

    def on_add_record(self):
        dlg = dialogs.RecordDialog(self, tasks=self._all_tasks())
        if dlg.exec():
            try:
                d = dlg.data()
                if not to_dt(d["started_at"]):
                    raise ServiceError("开始时间格式应为 YYYY-MM-DD HH:MM")
                res = self.ctx.pomodoro.add_record(
                    self.user["id"], task_id=d["task_id"], kind=d["kind"], duration_min=d["duration_min"],
                    status=d["status"], started_at=d["started_at"], note=d["note"])
                self.refresh()
                self.data_changed.emit()
                if res["unlocked"]:
                    dialogs.UnlockedDialog(res["unlocked"], self).exec()
                else:
                    dialogs.info(self, f"✅ 已补录记录 #{res['record']['id']}")
            except Exception as exc:
                dialogs.error(self, exc)

    def on_edit_record(self):
        record_id = selected_id(self.table)
        if not record_id:
            dialogs.warn(self, "请先在下方表格中选中一条记录")
            return
        try:
            record = self.ctx.pomodoro.get_record(self.user["id"], record_id)
        except Exception as exc:
            dialogs.error(self, exc)
            return
        dlg = dialogs.RecordDialog(self, record, self._all_tasks())
        if dlg.exec():
            try:
                d = dlg.data()
                self.ctx.pomodoro.update_record(
                    self.user["id"], record_id, task_id=d["task_id"], kind=d["kind"],
                    duration_min=d["duration_min"], status=d["status"], note=d["note"],
                    started_at=d["started_at"] if to_dt(d["started_at"]) else None)
                unlocked = self.ctx.achievements.check_and_unlock(self.user["id"])
                self.refresh()
                self.data_changed.emit()
                if unlocked:
                    dialogs.UnlockedDialog(unlocked, self).exec()
            except Exception as exc:
                dialogs.error(self, exc)

    def on_delete_record(self):
        record_id = selected_id(self.table)
        if not record_id:
            dialogs.warn(self, "请先在下方表格中选中一条记录")
            return
        if not dialogs.confirm(self, f"确定删除记录 #{record_id} 吗？\n如果是专注记录，对应的植物也会一并删除。"):
            return
        try:
            self.ctx.pomodoro.delete_record(self.user["id"], record_id)
            self.refresh()
            self.data_changed.emit()
        except Exception as exc:
            dialogs.error(self, exc)