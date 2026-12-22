# -*- coding: utf-8 -*-
"""对话框集合：登录注册、任务 / 植物 / 记录 / 目标 / 徽章编辑、成就解锁与专注完成弹窗。"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QComboBox, QDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit,
                             QMessageBox, QPushButton, QSpinBox, QTabWidget, QTextEdit, QVBoxLayout, QWidget)

from config import COLORS
from core.defaults import CONDITION_TYPES, SPECIES_LIST
from core.utils import now_str
from gui.widgets import PlantWidget
from services import ServiceError


# ====================================================================== 消息框
def info(parent, text, title="提示"):
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setIcon(QMessageBox.Icon.Information)
    box.setText(text)
    box.addButton("好的", QMessageBox.ButtonRole.AcceptRole)
    box.exec()


def warn(parent, text, title="提示"):
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setText(text)
    box.addButton("知道了", QMessageBox.ButtonRole.AcceptRole)
    box.exec()


def confirm(parent, text, title="请确认"):
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setIcon(QMessageBox.Icon.Question)
    box.setText(text)
    ok = box.addButton("确定", QMessageBox.ButtonRole.AcceptRole)
    box.addButton("取消", QMessageBox.ButtonRole.RejectRole)
    box.exec()
    return box.clickedButton() is ok


def error(parent, exc):
    if isinstance(exc, ServiceError):
        warn(parent, str(exc), "操作失败")
    else:
        warn(parent, f"{type(exc).__name__}: {exc}", "发生错误")


# ====================================================================== 登录 / 注册
class LoginDialog(QDialog):
    """用户登录 / 注册对话框：登录成功后 self.user 保存当前用户。"""

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.user = None
        self.setWindowTitle("用户登录 · 专注花园")
        self.setFixedWidth(430)
        self.setFixedHeight(500)

        root = QVBoxLayout(self)
        root.setContentsMargins(30, 24, 30, 24)
        root.setSpacing(10)

        title = QLabel("🌱 欢迎来到专注花园")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size:22px; font-weight:700; color:#2F7D5B;")
        sub = QLabel("专注一次，长一棵植物；分心放弃，它就会枯萎")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setObjectName("muted")
        root.addWidget(title)
        root.addWidget(sub)
        root.addSpacing(6)

        tabs = QTabWidget()
        tabs.setStyleSheet("""
            QTabWidget::pane { border:1px solid #DCE8DF; border-radius:12px; background:#FFFFFF; top:-1px; }
            QTabBar::tab { padding:8px 26px; border:none; background:transparent; color:#7A8C84; font-weight:600; }
            QTabBar::tab:selected { color:#2F7D5B; border-bottom:2px solid #4CAF7A; }
        """)
        tabs.addTab(self._build_login_tab(tabs), "登 录")
        tabs.addTab(self._build_register_tab(tabs), "注 册")
        self.tabs = tabs
        tabs.currentChanged.connect(self._fit_height)
        root.addWidget(tabs, 1)

        cancel = QPushButton("返回主页")
        cancel.setObjectName("ghost")
        cancel.clicked.connect(self.reject)
        root.addWidget(cancel)

    def _fit_height(self, *_):
        """按当前标签页内容自动调整高度，避免注册页字段被裁切。"""
        self.layout().activate()
        self.setFixedHeight(max(480, self.layout().sizeHint().height()))

    def showEvent(self, event):
        super().showEvent(event)
        self._fit_height()

    def _build_login_tab(self, tabs):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(24, 22, 24, 18)
        lay.setSpacing(10)
        lay.addWidget(QLabel("用户名"))
        self.login_user = QLineEdit()
        self.login_user.setPlaceholderText("请输入用户名")
        lay.addWidget(self.login_user)
        lay.addWidget(QLabel("密码"))
        self.login_pwd = QLineEdit()
        self.login_pwd.setPlaceholderText("请输入密码")
        self.login_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_pwd.returnPressed.connect(self._do_login)
        lay.addWidget(self.login_pwd)
        btn = QPushButton("登录进入花园")
        btn.clicked.connect(self._do_login)
        lay.addSpacing(4)
        lay.addWidget(btn)
        hint = QLabel("演示账号：garden / 123456")
        hint.setObjectName("muted")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(hint)
        lay.addStretch(1)
        return w

    def _build_register_tab(self, tabs):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(24, 18, 24, 16)
        lay.setSpacing(8)
        lay.addWidget(QLabel("用户名（2~20 个字符）"))
        self.reg_user = QLineEdit()
        self.reg_user.setPlaceholderText("例如：xiaoyuan")
        lay.addWidget(self.reg_user)
        lay.addWidget(QLabel("昵称（可选）"))
        self.reg_nick = QLineEdit()
        self.reg_nick.setPlaceholderText("例如：小园丁")
        lay.addWidget(self.reg_nick)
        lay.addWidget(QLabel("密码（至少 6 位）"))
        self.reg_pwd = QLineEdit()
        self.reg_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        lay.addWidget(self.reg_pwd)
        lay.addWidget(QLabel("确认密码"))
        self.reg_pwd2 = QLineEdit()
        self.reg_pwd2.setEchoMode(QLineEdit.EchoMode.Password)
        self.reg_pwd2.returnPressed.connect(self._do_register)
        lay.addWidget(self.reg_pwd2)
        btn = QPushButton("注册并进入花园")
        btn.clicked.connect(self._do_register)
        lay.addSpacing(4)
        lay.addWidget(btn)
        lay.addStretch(1)
        return w

    def _do_login(self):
        try:
            self.user = self.ctx.auth.login(self.login_user.text(), self.login_pwd.text())
            self.accept()
        except Exception as exc:
            error(self, exc)

    def _do_register(self):
        if self.reg_pwd.text() != self.reg_pwd2.text():
            warn(self, "两次输入的密码不一致")
            return
        try:
            self.ctx.auth.register(self.reg_user.text(), self.reg_pwd.text(), self.reg_nick.text())
            self.user = self.ctx.auth.login(self.reg_user.text().strip(), self.reg_pwd.text())
            info(self, f"注册成功，欢迎你，{self.user['nickname']}！")
            self.accept()
        except Exception as exc:
            error(self, exc)


class AdminLoginDialog(QDialog):
    """管理员登录对话框。"""

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.admin = None
        self.setWindowTitle("管理员登录 · 专注花园")
        self.setFixedWidth(400)
        self.setFixedHeight(380)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(32, 26, 32, 24)
        lay.setSpacing(10)
        title = QLabel("🛠 管理员登录")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size:22px; font-weight:700; color:#2F7D5B;")
        lay.addWidget(title)
        lay.addWidget(QLabel("管理员账号"))
        self.user_edit = QLineEdit("admin")
        lay.addWidget(self.user_edit)
        lay.addWidget(QLabel("密码"))
        self.pwd_edit = QLineEdit()
        self.pwd_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd_edit.setPlaceholderText("请输入管理员密码")
        self.pwd_edit.returnPressed.connect(self._do_login)
        lay.addWidget(self.pwd_edit)
        btn = QPushButton("进入管理后台")
        btn.clicked.connect(self._do_login)
        lay.addSpacing(4)
        lay.addWidget(btn)
        hint = QLabel("默认管理员：admin / admin123")
        hint.setObjectName("muted")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(hint)
        back = QPushButton("返回主页")
        back.setObjectName("ghost")
        back.clicked.connect(self.reject)
        lay.addWidget(back)

    def showEvent(self, event):
        super().showEvent(event)
        self.layout().activate()
        self.setFixedHeight(max(330, self.layout().sizeHint().height()))

    def _do_login(self):
        try:
            self.admin = self.ctx.auth.admin_login(self.user_edit.text(), self.pwd_edit.text())
            self.accept()
        except Exception as exc:
            error(self, exc)


# ====================================================================== 通用小对话框基类
class FormDialog(QDialog):
    def __init__(self, title, parent=None, width=430):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setFixedWidth(width)
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(26, 22, 26, 20)
        self.root.setSpacing(12)
        self.form = QFormLayout()
        self.form.setSpacing(10)
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self.root.addLayout(self.form)
        self.buttons = QHBoxLayout()
        self.buttons.addStretch(1)
        cancel = QPushButton("取消")
        cancel.setObjectName("ghost")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("保存")
        ok.clicked.connect(self.accept)
        self.buttons.addWidget(cancel)
        self.buttons.addWidget(ok)
        self.root.addLayout(self.buttons)


# ====================================================================== 任务对话框
class TaskDialog(FormDialog):
    def __init__(self, parent=None, task=None):
        super().__init__("编辑任务" if task else "新增任务", parent)
        self.task = task
        self.title_edit = QLineEdit(task["title"] if task else "")
        self.title_edit.setPlaceholderText("例如：复习数据库第三章")
        self.desc_edit = QTextEdit(task.get("description") or "" if task else "")
        self.desc_edit.setFixedHeight(66)
        self.desc_edit.setPlaceholderText("任务描述（可选）")
        self.priority_box = QComboBox()
        self.priority_box.addItems(["高", "中", "低"])
        self.est_spin = QSpinBox()
        self.est_spin.setRange(1, 50)
        self.est_spin.setSuffix(" 个番茄")
        self.status_box = QComboBox()
        self.status_box.addItems(["待办", "进行中", "已完成"])
        if task:
            self.priority_box.setCurrentText(task["priority"])
            self.est_spin.setValue(int(task["est_pomodoros"]))
            self.status_box.setCurrentText(task["status"])
        self.form.addRow("任务标题 *", self.title_edit)
        self.form.addRow("任务描述", self.desc_edit)
        self.form.addRow("优先级", self.priority_box)
        self.form.addRow("预计番茄", self.est_spin)
        if task:
            self.form.addRow("任务状态", self.status_box)

    def data(self):
        return {
            "title": self.title_edit.text(), "description": self.desc_edit.toPlainText(),
            "priority": self.priority_box.currentText(), "est_pomodoros": self.est_spin.value(),
            "status": self.status_box.currentText(),
        }


# ====================================================================== 植物对话框
class PlantDialog(FormDialog):
    def __init__(self, parent=None, plant=None):
        super().__init__("编辑植物" if plant else "种一棵新植物", parent)
        self.plant = plant
        self.name_edit = QLineEdit(plant["name"] if plant else "")
        self.name_edit.setPlaceholderText("留空则自动命名")
        self.species_box = QComboBox()
        self.species_box.addItems(SPECIES_LIST)
        self.stage_box = QComboBox()
        self.stage_box.addItems(["生长中", "已成熟", "已枯萎"])
        self.progress_spin = QSpinBox()
        self.progress_spin.setRange(0, 100)
        self.progress_spin.setSuffix(" %")
        self.progress_spin.setValue(100)
        self.note_edit = QLineEdit(plant.get("note") or "" if plant else "")
        self.note_edit.setPlaceholderText("写点关于这棵植物的小记（可选）")
        if plant:
            self.species_box.setCurrentText(plant["species"])
            self.stage_box.setCurrentText(plant["stage"])
            self.progress_spin.setValue(int(plant["progress"]))
        self.form.addRow("植物名称", self.name_edit)
        self.form.addRow("品种", self.species_box)
        self.form.addRow("状态", self.stage_box)
        self.form.addRow("生长进度", self.progress_spin)
        self.form.addRow("备注", self.note_edit)

    def data(self):
        return {
            "name": self.name_edit.text(), "species": self.species_box.currentText(),
            "stage": self.stage_box.currentText(), "progress": self.progress_spin.value(),
            "note": self.note_edit.text(),
        }


# ====================================================================== 记录对话框
class RecordDialog(FormDialog):
    def __init__(self, parent=None, record=None, tasks=None):
        super().__init__("编辑记录" if record else "手动补录记录", parent, width=460)
        self.record = record
        self.tasks = tasks or []
        self.task_box = QComboBox()
        self.task_box.addItem("自由专注（不绑定任务）", None)
        for t in self.tasks:
            self.task_box.addItem(f"#{t['id']} {t['title']}", t["id"])
        self.kind_box = QComboBox()
        self.kind_box.addItems(["专注", "短休息", "长休息"])
        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(1, 600)
        self.duration_spin.setSuffix(" 分钟")
        self.duration_spin.setValue(25)
        self.status_box = QComboBox()
        self.status_box.addItems(["完成", "放弃"])
        self.started_edit = QLineEdit(now_str()[:16])
        self.started_edit.setPlaceholderText("YYYY-MM-DD HH:MM")
        self.note_edit = QLineEdit()
        self.note_edit.setPlaceholderText("备注（可选）")
        if record:
            idx = self.task_box.findData(record.get("task_id"))
            self.task_box.setCurrentIndex(max(0, idx))
            self.kind_box.setCurrentText(record["kind"])
            self.duration_spin.setValue(int(record["duration_min"]))
            self.status_box.setCurrentText(record["status"])
            self.started_edit.setText((record.get("started_at") or "")[:16])
            self.note_edit.setText(record.get("note") or "")
        self.form.addRow("绑定任务", self.task_box)
        self.form.addRow("计时类型", self.kind_box)
        self.form.addRow("时长", self.duration_spin)
        self.form.addRow("状态", self.status_box)
        self.form.addRow("开始时间", self.started_edit)
        self.form.addRow("备注", self.note_edit)

    def data(self):
        started = self.started_edit.text().strip()
        if len(started) == 16:
            started += ":00"
        return {
            "task_id": self.task_box.currentData(), "kind": self.kind_box.currentText(),
            "duration_min": self.duration_spin.value(), "status": self.status_box.currentText(),
            "started_at": started, "note": self.note_edit.text(),
        }


# ====================================================================== 目标对话框
class GoalDialog(FormDialog):
    def __init__(self, parent=None, goal=None):
        super().__init__("编辑专注目标" if goal else "新增专注目标", parent)
        self.goal = goal
        self.period_box = QComboBox()
        self.period_box.addItems(["日", "周", "月"])
        self.target_spin = QSpinBox()
        self.target_spin.setRange(10, 1440)
        self.target_spin.setSingleStep(10)
        self.target_spin.setSuffix(" 分钟")
        self.target_spin.setValue(120)
        self.note_edit = QLineEdit(goal.get("note") or "" if goal else "")
        self.note_edit.setPlaceholderText("例如：每天至少专注 4 个番茄")
        if goal:
            self.period_box.setCurrentText(goal["period"])
            self.target_spin.setValue(int(goal["target_minutes"]))
        self.form.addRow("目标周期", self.period_box)
        self.form.addRow("目标时长", self.target_spin)
        self.form.addRow("备注", self.note_edit)

    def data(self):
        return {"period": self.period_box.currentText(), "target_minutes": self.target_spin.value(),
                "note": self.note_edit.text()}


# ====================================================================== 徽章对话框
class AchievementDialog(FormDialog):
    def __init__(self, parent=None, ach=None):
        super().__init__("编辑徽章" if ach else "新增徽章", parent, width=470)
        self.ach = ach
        self.code_edit = QLineEdit(ach["code"] if ach else "")
        self.code_edit.setPlaceholderText("小写字母 / 数字 / 下划线，如 study_50")
        self.name_edit = QLineEdit(ach["name"] if ach else "")
        self.icon_edit = QLineEdit(ach.get("icon") or "🏅" if ach else "🏅")
        self.icon_edit.setMaxLength(4)
        self.desc_edit = QLineEdit(ach.get("description") or "" if ach else "")
        self.cond_box = QComboBox()
        for key, label in CONDITION_TYPES.items():
            self.cond_box.addItem(f"{label}（{key}）", key)
        self.threshold_spin = QSpinBox()
        self.threshold_spin.setRange(1, 100000)
        self.threshold_spin.setValue(1)
        if ach:
            idx = self.cond_box.findData(ach["condition_type"])
            self.cond_box.setCurrentIndex(max(0, idx))
            self.threshold_spin.setValue(int(ach["threshold"]))
        self.form.addRow("徽章编码 *", self.code_edit)
        self.form.addRow("徽章名称 *", self.name_edit)
        self.form.addRow("图标", self.icon_edit)
        self.form.addRow("描述", self.desc_edit)
        self.form.addRow("解锁条件", self.cond_box)
        self.form.addRow("条件阈值", self.threshold_spin)

    def data(self):
        return {
            "code": self.code_edit.text(), "name": self.name_edit.text(), "icon": self.icon_edit.text() or "🏅",
            "description": self.desc_edit.text(), "condition_type": self.cond_box.currentData(),
            "threshold": self.threshold_spin.value(),
        }


# ====================================================================== 用户对话框（管理端）
class UserFormDialog(FormDialog):
    def __init__(self, parent=None, user=None):
        super().__init__("编辑用户" if user else "新增用户", parent)
        self.user = user
        self.user_edit = QLineEdit(user["username"] if user else "")
        self.nick_edit = QLineEdit(user.get("nickname") or "" if user else "")
        self.pwd_edit = QLineEdit()
        self.pwd_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd_edit.setPlaceholderText("编辑时留空表示不修改密码")
        self.form.addRow("用户名 *", self.user_edit)
        self.form.addRow("昵称", self.nick_edit)
        self.form.addRow("密码" if not user else "重置密码", self.pwd_edit)

    def data(self):
        return {"username": self.user_edit.text(), "nickname": self.nick_edit.text(),
                "password": self.pwd_edit.text()}


# ====================================================================== 弹窗：专注完成 / 成就解锁
class CelebrationDialog(QDialog):
    """专注完成后弹出：展示刚刚长成的植物。"""

    def __init__(self, plant, record, parent=None):
        super().__init__(parent)
        self.setWindowTitle("专注完成")
        self.setFixedSize(380, 480)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(6)
        title = QLabel("🎉 专注完成！")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size:24px; font-weight:700; color:#2F7D5B;")
        lay.addWidget(title)
        sub = QLabel(f"{record['duration_min']} 分钟 · 任务：{record.get('task_title') or '自由专注'}")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setObjectName("muted")
        lay.addWidget(sub)

        pic = PlantWidget(self, plant["species"], 1.0, plant["stage"])
        pic.setFixedHeight(230)
        lay.addWidget(pic)

        name = QLabel(f"你的花园里长出了一棵【{plant['name']}】")
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name.setStyleSheet("font-size:16px; font-weight:700;")
        lay.addWidget(name)
        tip = QLabel("每一份专注，都会在这里留下痕迹。")
        tip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tip.setObjectName("muted")
        lay.addWidget(tip)
        lay.addStretch(1)
        btn = QPushButton("收下这棵植物")
        btn.clicked.connect(self.accept)
        lay.addWidget(btn)


class UnlockedDialog(QDialog):
    """成就解锁弹窗：展示本次新解锁的徽章。"""

    def __init__(self, unlocked, parent=None):
        super().__init__(parent)
        self.setWindowTitle("解锁新成就")
        self.setFixedWidth(400)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(26, 22, 26, 20)
        lay.setSpacing(10)
        title = QLabel("🏅 解锁新成就！")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size:22px; font-weight:700; color:#2F7D5B;")
        lay.addWidget(title)
        for a in unlocked:
            card = QFrame()
            card.setObjectName("softCard")
            row = QHBoxLayout(card)
            row.setContentsMargins(14, 10, 14, 10)
            icon = QLabel(a["icon"])
            icon.setStyleSheet("font-size:34px; background:transparent;")
            row.addWidget(icon)
            col = QVBoxLayout()
            n = QLabel(a["name"])
            n.setStyleSheet("font-size:16px; font-weight:700; background:transparent; color:#2F7D5B;")
            d = QLabel(a["description"])
            d.setWordWrap(True)
            d.setStyleSheet("font-size:13px; background:transparent; color:#456055;")
            col.addWidget(n)
            col.addWidget(d)
            row.addLayout(col, 1)
            lay.addWidget(card)
        btn = QPushButton("太棒了")
        btn.clicked.connect(self.accept)
        lay.addWidget(btn)