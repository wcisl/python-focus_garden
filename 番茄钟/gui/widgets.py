# -*- coding: utf-8 -*-
"""自定义控件：QPainter 绘制的计时环、简笔植物、热力图、柱状图，以及卡片 / 流式布局。"""
import math

from PyQt6.QtCore import QPoint, QPointF, QRect, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import (QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen)
from PyQt6.QtWidgets import (QAbstractItemView, QFrame, QHBoxLayout, QHeaderView, QLabel, QLayout,
                             QSizePolicy, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from config import COLORS
from gui.theme import ui_font_family

# 各种植物的主色调（简笔画用）
SPECIES_COLOR = {
    "向日葵": "#F6B93B", "仙人掌": "#5FAE6E", "多肉": "#7FC8A0",
    "玫瑰": "#E8616C", "竹子": "#6BB36F", "郁金香": "#F29BB4",
}


def stage_style(stage):
    """植物状态 → (背景色, 文字色, 图标)。"""
    return {
        "已成熟": ("#E3F3E8", "#2F7D5B", "🌳"),
        "生长中": ("#FFF3DA", "#A66A00", "🌱"),
        "已枯萎": ("#F6E5E1", "#A85244", "🥀"),
    }.get(stage, ("#EEF2EF", "#7A8C84", "🌿"))


def status_style(status):
    return {
        "已完成": ("#E3F3E8", "#2F7D5B"),
        "进行中": ("#FFF3DA", "#A66A00"),
        "待办": ("#EDF2F7", "#5B6B7A"),
        "完成": ("#E3F3E8", "#2F7D5B"),
        "放弃": ("#F6E5E1", "#A85244"),
    }.get(status, ("#EEF2EF", "#7A8C84"))


def pill(text, colors):
    """生成一个小圆角标签。"""
    lab = QLabel(text)
    bg, fg = colors
    lab.setStyleSheet(f"background:{bg}; color:{fg}; border-radius:9px; padding:2px 9px; font-size:12px; font-weight:600;")
    lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return lab


# ====================================================================== 流式布局
class FlowLayout(QLayout):
    """自动换行的流式布局，用于花园卡片 / 徽章墙。"""

    def __init__(self, parent=None, margin=0, h_spacing=14, v_spacing=14):
        super().__init__(parent)
        self._items = []
        self._h = h_spacing
        self._v = v_spacing
        self.setContentsMargins(margin, margin, margin, margin)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        return size + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _do_layout(self, rect, test_only):
        m = self.contentsMargins()
        x = rect.x() + m.left()
        y = rect.y() + m.top()
        right = rect.right() - m.right()
        line_h = 0
        for item in self._items:
            hint = item.sizeHint()
            next_x = x + hint.width() + self._h
            if next_x - self._h > right + 1 and line_h > 0:
                x = rect.x() + m.left()
                y += line_h + self._v
                next_x = x + hint.width() + self._h
                line_h = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x = next_x
            line_h = max(line_h, hint.height())
        return y + line_h + m.bottom() - rect.y()


def clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.setParent(None)
            w.deleteLater()
        elif item.layout() is not None:
            clear_layout(item.layout())


# ====================================================================== 计时环
class TimerRing(QWidget):
    """圆环倒计时：外圈是进度弧，中间是 mm:ss 和状态文字。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.total_seconds = 25 * 60
        self.remain_seconds = 25 * 60
        self.mode = "专注"
        self.state_text = "准备开始"
        self.setMinimumSize(250, 250)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_values(self, total, remain, mode, state_text):
        self.total_seconds = max(1, total)
        self.remain_seconds = max(0, remain)
        self.mode = mode
        self.state_text = state_text
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height())
        margin = 16
        rect = QRectF((self.width() - side) / 2 + margin, (self.height() - side) / 2 + margin,
                      side - margin * 2, side - margin * 2)
        thickness = max(12, side * 0.06)

        # 底环
        pen = QPen(QColor("#E3EFE7"), thickness)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawArc(rect, 0, 360 * 16)

        # 进度弧
        ratio = 1.0 if self.total_seconds <= 0 else self.remain_seconds / self.total_seconds
        color = COLORS["primary"] if self.mode == "专注" else COLORS["accent"]
        pen = QPen(QColor(color), thickness)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawArc(rect, 90 * 16, -int(360 * 16 * ratio))

        # 内圈白色底
        inner = rect.adjusted(thickness * 1.3, thickness * 1.3, -thickness * 1.3, -thickness * 1.3)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(inner)

        # 中间时间
        remain = int(round(self.remain_seconds))
        mm, ss = divmod(max(0, remain), 60)
        p.setPen(QColor(COLORS["text"]))
        f = QFont(ui_font_family())
        f.setPixelSize(max(28, int(side * 0.165)))
        f.setBold(True)
        p.setFont(f)
        p.drawText(inner.adjusted(0, -side * 0.05, 0, -side * 0.05), Qt.AlignmentFlag.AlignCenter, f"{mm:02d}:{ss:02d}")

        # 状态
        f2 = QFont(ui_font_family())
        f2.setPixelSize(max(12, int(side * 0.052)))
        p.setFont(f2)
        p.setPen(QColor(COLORS["primary_dark"] if self.mode == "专注" else "#A66A00"))
        p.drawText(inner.adjusted(0, side * 0.11, 0, side * 0.11), Qt.AlignmentFlag.AlignCenter, self.state_text)

        # 模式
        f3 = QFont(ui_font_family())
        f3.setPixelSize(max(11, int(side * 0.045)))
        p.setFont(f3)
        p.setPen(QColor(COLORS["muted"]))
        p.drawText(inner.adjusted(0, side * 0.18, 0, side * 0.18), Qt.AlignmentFlag.AlignCenter,
                   f"{self.mode} · {self.total_seconds // 60} 分钟")
        p.end()


# ====================================================================== 简笔植物
class PlantWidget(QWidget):
    """用 QPainter 画出的简笔植物：支持 6 个品种、生长进度与枯萎状态。"""

    def __init__(self, parent=None, species="多肉", progress=1.0, stage="已成熟", show_pot=True):
        super().__init__(parent)
        self.species = species
        self.progress = max(0.0, min(1.0, float(progress)))
        self.stage = stage
        self.show_pot = show_pot
        self.setMinimumSize(100, 100)

    def set_plant(self, species=None, progress=None, stage=None):
        if species is not None:
            self.species = species
        if progress is not None:
            self.progress = max(0.0, min(1.0, float(progress)))
        if stage is not None:
            self.stage = stage
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        height = min(h * 0.92, w * 1.08)
        cx = w / 2
        base_y = (h + height * 0.9) / 2
        PlantWidget.draw_plant(p, cx, base_y, height, self.species, self.progress, self.stage, self.show_pot)
        p.end()

    # ------------------------------------------------------------------ 静态绘制
    @staticmethod
    def draw_plant(p: QPainter, cx, base_y, height, species, progress, stage, show_pot=True):
        """在 (cx, base_y) 处画一株高约 height 的植物，base_y 为花盆底部。"""
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        pot_h = height * 0.25 if show_pot else 0
        pot_w = height * 0.55
        soil_y = base_y - pot_h - height * 0.01

        if show_pot:
            # 花盆底部阴影
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(36, 77, 64, 28))
            p.drawEllipse(QRectF(cx - pot_w * 0.52, base_y - height * 0.035, pot_w * 1.04, height * 0.07))
            # 花盆主体（梯形）
            path = QPainterPath()
            top_y = base_y - pot_h
            path.moveTo(cx - pot_w / 2, top_y)
            path.lineTo(cx + pot_w / 2, top_y)
            path.lineTo(cx + pot_w * 0.36, base_y)
            path.lineTo(cx - pot_w * 0.36, base_y)
            path.closeSubpath()
            grad = QLinearGradient(cx - pot_w / 2, 0, cx + pot_w / 2, 0)
            grad.setColorAt(0, QColor("#E3A47C"))
            grad.setColorAt(0.5, QColor("#D58E63"))
            grad.setColorAt(1, QColor("#BF7650"))
            p.setBrush(QBrush(grad))
            p.drawPath(path)
            # 花盆口沿
            p.setBrush(QColor("#C97C55"))
            p.drawRoundedRect(QRectF(cx - pot_w * 0.55, top_y - pot_h * 0.14, pot_w * 1.1, pot_h * 0.24),
                              pot_h * 0.08, pot_h * 0.08)
            # 泥土
            p.setBrush(QColor("#6B4B3A"))
            p.drawEllipse(QRectF(cx - pot_w * 0.47, top_y - pot_h * 0.08, pot_w * 0.94, pot_h * 0.2))

        p.setBrush(Qt.BrushStyle.NoBrush)
        scale = height / 200.0
        g = max(0.0, min(1.0, progress))

        if stage == "已枯萎":
            PlantWidget._draw_withered(p, cx, soil_y, height, species, g)
            p.restore()
            return

        plant_h = height * 0.68 * max(0.12, g)
        if g < 0.12:
            plant_h = height * 0.06  # 刚种下的嫩芽

        if species == "向日葵":
            PlantWidget._draw_sunflower(p, cx, soil_y, plant_h, g, scale)
        elif species == "仙人掌":
            PlantWidget._draw_cactus(p, cx, soil_y, plant_h, g, scale)
        elif species == "多肉":
            PlantWidget._draw_succulent(p, cx, soil_y, plant_h, g, scale)
        elif species == "玫瑰":
            PlantWidget._draw_rose(p, cx, soil_y, plant_h, g, scale)
        elif species == "竹子":
            PlantWidget._draw_bamboo(p, cx, soil_y, plant_h, g, scale)
        else:
            PlantWidget._draw_tulip(p, cx, soil_y, plant_h, g, scale)
        p.restore()

    @staticmethod
    def _stem(p, x, y0, y1, color, width):
        pen = QPen(QColor(color), width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawLine(QPointF(x, y0), QPointF(x, y1))

    @staticmethod
    def _leaf(p, x, y, length, width, angle, color):
        p.save()
        p.translate(x, y)
        p.rotate(angle)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color))
        p.drawEllipse(QRectF(0, -width / 2, length, width))
        p.restore()

    @staticmethod
    def _draw_sunflower(p, cx, soil_y, plant_h, g, s):
        top_y = soil_y - plant_h
        PlantWidget._stem(p, cx, soil_y, top_y, "#4E9A5F", max(3.0, 6.5 * s * min(1, g + 0.2)))
        # 叶子
        if g > 0.3:
            ly = soil_y - plant_h * 0.42
            lw = 20 * s * min(1.0, (g - 0.2) * 2)
            PlantWidget._leaf(p, cx, ly, lw * 1.7, lw * 0.85, 200, "#5AAE6B")
            PlantWidget._leaf(p, cx, ly + plant_h * 0.1, lw * 1.7, lw * 0.85, -20, "#69BC78")
        # 花盘
        if g > 0.45:
            head = 20 * s * min(1.0, (g - 0.35) / 0.5)
            p.setPen(Qt.PenStyle.NoPen)
            for i in range(12):
                p.save()
                p.translate(cx, top_y)
                p.rotate(i * 30)
                p.setBrush(QColor("#FFC83D"))
                p.drawEllipse(QRectF(-head * 0.24, -head * 1.55, head * 0.48, head * 1.02))
                p.restore()
            p.setBrush(QColor("#7B4B2A"))
            p.drawEllipse(QPointF(cx, top_y), head * 0.78, head * 0.78)
            p.setBrush(QColor("#9A6238"))
            p.drawEllipse(QPointF(cx, top_y), head * 0.48, head * 0.48)
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#7DBE7A"))
            p.drawEllipse(QPointF(cx, top_y), 5 * s, 8 * s)

    @staticmethod
    def _draw_cactus(p, cx, soil_y, plant_h, g, s):
        body_w = max(10 * s, 32 * s * min(1.0, g * 1.5))
        body_h = plant_h * 0.92
        p.setPen(QPen(QColor("#3F8F55"), max(1.5, 2.2 * s)))
        p.setBrush(QColor("#5FAE6E"))
        p.drawRoundedRect(QRectF(cx - body_w / 2, soil_y - body_h, body_w, body_h + 2), body_w / 2, body_w / 2)
        # 棱线和刺
        p.setPen(QPen(QColor("#3F8F55"), max(1.0, 1.3 * s)))
        for k in (-0.22, 0.0, 0.22):
            p.drawLine(QPointF(cx + body_w * k, soil_y - body_h * 0.88), QPointF(cx + body_w * k, soil_y - 4))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#E9F6E7"))
        rows = max(2, int(g * 5))
        for r in range(rows):
            yy = soil_y - body_h * (0.2 + 0.16 * r)
            p.drawEllipse(QPointF(cx - body_w * 0.2, yy), 1.5 * s, 1.5 * s)
            p.drawEllipse(QPointF(cx + body_w * 0.2, yy), 1.5 * s, 1.5 * s)
        # 手臂
        if g > 0.5:
            arm_w, arm_h = body_w * 0.5, body_h * 0.42
            p.setPen(QPen(QColor("#3F8F55"), max(1.5, 2.0 * s)))
            p.setBrush(QColor("#69BA79"))
            yy = soil_y - body_h * 0.58
            p.drawRoundedRect(QRectF(cx - body_w / 2 - arm_w - 2 * s, yy - arm_h, arm_w, arm_h), arm_w / 2, arm_w / 2)
            p.drawRoundedRect(QRectF(cx + body_w / 2 + 2 * s, yy + body_h * 0.12 - arm_h, arm_w, arm_h),
                              arm_w / 2, arm_w / 2)
        # 顶部小花
        if g > 0.85:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#F58BA6"))
            p.drawEllipse(QPointF(cx, soil_y - body_h), 7 * s, 6 * s)
            p.setBrush(QColor("#FFE08A"))
            p.drawEllipse(QPointF(cx, soil_y - body_h), 2.4 * s, 2.4 * s)

    @staticmethod
    def _draw_succulent(p, cx, soil_y, plant_h, g, s):
        radius = plant_h * 0.46
        cy = soil_y - radius * 0.42
        p.setPen(Qt.PenStyle.NoPen)
        rings = [(8, 1.0, "#6DBB93"), (6, 0.72, "#86CDA6"), (4, 0.46, "#A5DDBD")]
        for count, k, color in rings:
            for i in range(count):
                ang = 360 / count * i + (20 if count == 6 else 0)
                p.save()
                p.translate(cx, cy)
                p.rotate(ang)
                p.setBrush(QColor(color))
                p.drawEllipse(QRectF(radius * 0.12, -radius * k * 0.34, radius * k * 0.95, radius * k * 0.68))
                p.restore()
        p.setBrush(QColor("#C4EBD3"))
        p.drawEllipse(QPointF(cx, cy), radius * 0.16, radius * 0.16)

    @staticmethod
    def _draw_rose(p, cx, soil_y, plant_h, g, s):
        top_y = soil_y - plant_h
        PlantWidget._stem(p, cx, soil_y, top_y, "#3F8B4E", max(3.0, 5.5 * s * min(1, g + 0.2)))
        if g > 0.3:
            ly = soil_y - plant_h * 0.42
            lw = 18 * s * min(1.0, (g - 0.2) * 2)
            PlantWidget._leaf(p, cx, ly, lw * 1.6, lw * 0.8, 205, "#4A9B5C")
            PlantWidget._leaf(p, cx, ly - plant_h * 0.12, lw * 1.6, lw * 0.8, -25, "#5CB06D")
        if g > 0.45:
            r = 15 * s * min(1.0, (g - 0.35) / 0.5)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#D94F5C"))
            p.drawEllipse(QPointF(cx, top_y), r * 1.15, r * 1.05)
            p.setBrush(QColor("#E8616C"))
            for i in range(5):
                ang = math.radians(i * 72)
                p.drawEllipse(QPointF(cx + math.cos(ang) * r * 0.5, top_y + math.sin(ang) * r * 0.45),
                              r * 0.72, r * 0.72)
            p.setBrush(QColor("#F58C95"))
            p.drawEllipse(QPointF(cx, top_y), r * 0.62, r * 0.62)
            pen = QPen(QColor("#C9434F"), max(1.2, 1.8 * s))
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawArc(QRectF(cx - r * 0.34, top_y - r * 0.34, r * 0.68, r * 0.68), 30 * 16, 280 * 16)

    @staticmethod
    def _draw_bamboo(p, cx, soil_y, plant_h, g, s):
        stems = [(-0.14, 0.82), (0.0, 1.0), (0.14, 0.72)]
        for dx, k in stems:
            x = cx + dx * plant_h
            hh = plant_h * k
            w = max(5 * s, 11 * s * min(1.0, g * 1.6))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#6BB36F"))
            p.drawRoundedRect(QRectF(x - w / 2, soil_y - hh, w, hh + 2), w * 0.3, w * 0.3)
            # 竹节
            p.setPen(QPen(QColor("#3F7F48"), max(1.2, 1.8 * s)))
            n = max(1, int(hh / (32 * s)))
            for j in range(1, n):
                yy = soil_y - hh * j / n
                p.drawLine(QPointF(x - w / 2, yy), QPointF(x + w / 2, yy))
            # 竹叶
            if g > 0.55:
                Leaf_len = 30 * s * min(1.0, (g - 0.4) * 2.2)
                for sign in (-1, 1):
                    PlantWidget._leaf(p, x, soil_y - hh, Leaf_len, 7 * s, -35 * sign, "#58A862")
                    PlantWidget._leaf(p, x, soil_y - hh + 4 * s, Leaf_len * 0.85, 6 * s, 25 * sign, "#74BE7C")

    @staticmethod
    def _draw_tulip(p, cx, soil_y, plant_h, g, s):
        top_y = soil_y - plant_h
        PlantWidget._stem(p, cx, soil_y, top_y, "#4E9A5F", max(3.0, 5.5 * s * min(1, g + 0.2)))
        # 长叶
        if g > 0.25:
            lh = plant_h * 0.55
            PlantWidget._leaf(p, cx - 2 * s, soil_y, lh, 11 * s, -108, "#58AB69")
            PlantWidget._leaf(p, cx + 2 * s, soil_y, lh, 11 * s, -72, "#69BC78")
        if g > 0.5:
            r = 14 * s * min(1.0, (g - 0.4) / 0.5)
            p.setPen(Qt.PenStyle.NoPen)
            # 两侧花瓣
            for sign in (-1, 1):
                p.save()
                p.translate(cx, top_y + r * 0.3)
                p.rotate(18 * sign)
                p.setBrush(QColor("#E86B8E"))
                p.drawEllipse(QRectF(-r * 0.55, -r * 1.35, r * 1.1, r * 1.7))
                p.restore()
            # 中间花瓣
            p.setBrush(QColor("#F58BA6"))
            p.drawEllipse(QRectF(cx - r * 0.62, top_y - r * 1.25, r * 1.24, r * 1.7))
            p.setBrush(QColor("#FFB3C7"))
            p.drawEllipse(QRectF(cx - r * 0.28, top_y - r * 0.95, r * 0.56, r * 1.0))

    @staticmethod
    def _draw_withered(p, cx, soil_y, height, species, g):
        """枯萎状态：茎杆耷拉、叶片发黄下垂、花朵垂头。"""
        s = height / 200.0
        stem_h = height * (0.22 + 0.28 * g)
        path = QPainterPath()
        path.moveTo(cx, soil_y)
        path.quadTo(cx + stem_h * 0.15, soil_y - stem_h * 0.7, cx + stem_h * 0.55, soil_y - stem_h * 0.45)
        pen = QPen(QColor("#9C8B6E"), max(3.0, 5.0 * s))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)

        # 下垂的枯叶
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#B3A47F"))
        p.save()
        p.translate(cx + stem_h * 0.12, soil_y - stem_h * 0.5)
        p.rotate(110)
        p.drawEllipse(QRectF(0, -4 * s, 30 * s, 12 * s))
        p.restore()
        p.save()
        p.translate(cx + stem_h * 0.2, soil_y - stem_h * 0.66)
        p.rotate(65)
        p.setBrush(QColor("#A6976F"))
        p.drawEllipse(QRectF(0, -4 * s, 26 * s, 10 * s))
        p.restore()

        # 垂下的花头
        hx, hy = cx + stem_h * 0.55, soil_y - stem_h * 0.45
        p.setBrush(QColor("#C9A59B") if species != "向日葵" else QColor("#C7A86A"))
        p.drawEllipse(QPointF(hx + 4 * s, hy + 10 * s), 14 * s, 12 * s)
        p.setBrush(QColor("#B58D80"))
        p.drawEllipse(QPointF(hx + 8 * s, hy + 17 * s), 9 * s, 9 * s)

        # 掉落的花瓣 / 落叶
        p.setBrush(QColor("#CDBFA4"))
        for dx, dy, r in ((-0.28, -0.02, 5), (0.24, 0.0, 4), (-0.1, -0.05, 3)):
            p.drawEllipse(QPointF(cx + dx * height, soil_y + dy * height), r * s, r * s * 0.6)


# ====================================================================== 首页背景
class HomeBanner(QWidget):
    """首页的“小花园”手绘背景：天空渐变、太阳、远山、草地和一排植物。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(330)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0, QColor("#DCEFE0"))
        grad.setColorAt(0.55, QColor("#EEF7EC"))
        grad.setColorAt(1, QColor("#F7FBF3"))
        p.fillRect(self.rect(), QBrush(grad))

        # 太阳
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 214, 130, 70))
        p.drawEllipse(QPointF(w - 110, 78), 62, 62)
        p.setBrush(QColor("#FFD27A"))
        p.drawEllipse(QPointF(w - 110, 78), 36, 36)

        # 云朵
        p.setBrush(QColor(255, 255, 255, 170))
        for cxx, cyy, sc in ((w * 0.18, 62, 1.0), (w * 0.52, 48, 0.75), (w * 0.74, 96, 0.6)):
            p.drawEllipse(QPointF(cxx, cyy), 46 * sc, 18 * sc)
            p.drawEllipse(QPointF(cxx + 30 * sc, cyy - 10 * sc), 32 * sc, 20 * sc)
            p.drawEllipse(QPointF(cxx - 28 * sc, cyy - 4 * sc), 28 * sc, 16 * sc)

        # 远山
        p.setBrush(QColor("#CBE6D2"))
        p.drawEllipse(QRectF(-w * 0.2, h * 0.52, w * 0.85, h * 0.7))
        p.setBrush(QColor("#BDDDC7"))
        p.drawEllipse(QRectF(w * 0.32, h * 0.56, w * 0.95, h * 0.72))

        # 草地
        ground_y = h * 0.90
        p.setBrush(QColor("#B9DFC5"))
        p.drawEllipse(QRectF(-w * 0.1, h * 0.70, w * 1.2, h * 0.55))
        p.setBrush(QColor("#A7D5B5"))
        p.drawEllipse(QRectF(-w * 0.05, h * 0.80, w * 1.1, h * 0.42))

        # 草地上的小植物
        plants = [("向日葵", 0.78), ("多肉", 0.90), ("仙人掌", 0.65), ("玫瑰", 0.40), ("郁金香", 0.25)]
        for species, ratio in plants:
            cx = w * ratio
            height = h * (0.33 if species in ("向日葵", "玫瑰") else 0.26)
            PlantWidget.draw_plant(p, cx, ground_y, height, species, 1.0, "已成熟", True)

        # 小草
        p.setPen(QPen(QColor("#6FB585"), 2))
        for i in range(26):
            x = (i * 97) % w
            y = ground_y - 4 + (i % 3) * 4
            p.drawLine(QPointF(x, y), QPointF(x - 4, y - 9))
            p.drawLine(QPointF(x, y), QPointF(x + 3, y - 10))
        p.end()


# ====================================================================== 热力图
class HeatmapWidget(QWidget):
    """仿 GitHub 贡献图的专注热力图：每列一周，每格一天，颜色越深专注越久。"""

    COLORS = ["#EDF2EE", "#CBE8D6", "#93D3AC", "#5BBB86", "#2F7D5B"]
    CELL = 15
    GAP = 4
    LEFT = 34
    TOP = 24

    def __init__(self, parent=None):
        super().__init__(parent)
        self.data = {"weeks": 16, "cells": []}
        self._hits = []
        self.setMouseTracking(True)

    def set_data(self, data):
        self.data = data or {"weeks": 16, "cells": []}
        weeks = len(self.data.get("cells", []))
        self.setMinimumSize(self.LEFT + max(1, weeks) * (self.CELL + self.GAP) + 16,
                            self.TOP + 7 * (self.CELL + self.GAP) + 30)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._hits = []
        weeks = self.data.get("cells", [])
        if not weeks:
            p.setPen(QColor(COLORS["muted"]))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "暂无专注数据")
            p.end()
            return

        step = self.CELL + self.GAP
        font = QFont(ui_font_family())
        font.setPixelSize(11)
        p.setFont(font)

        # 星期标签（一、三、五、日）
        p.setPen(QColor(COLORS["muted"]))
        for row, label in ((0, "一"), (2, "三"), (4, "五"), (6, "日")):
            y = self.TOP + row * step
            p.drawText(QRectF(0, y, self.LEFT - 6, self.CELL), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, label)

        # 月份标签
        last_month = None
        for col, week in enumerate(weeks):
            first = week[0]["date"]
            month = int(first[5:7])
            if month != last_month:
                x = self.LEFT + col * step
                p.setPen(QColor(COLORS["muted"]))
                p.drawText(QRectF(x, 0, 46, self.TOP - 4), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{month}月")
                last_month = month

        # 格子
        for col, week in enumerate(weeks):
            for row, cell in enumerate(week):
                x = self.LEFT + col * step
                y = self.TOP + row * step
                color = QColor("#F7FAF7") if cell.get("is_future") else QColor(self.COLORS[cell.get("level", 0)])
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(color)
                p.drawRoundedRect(QRectF(x, y, self.CELL, self.CELL), 3, 3)
                self._hits.append((QRectF(x, y, self.CELL, self.CELL), cell))

        # 图例
        legend_y = self.TOP + 7 * step + 10
        p.setPen(QColor(COLORS["muted"]))
        lx = self.LEFT
        p.drawText(QRectF(lx, legend_y - 2, 30, 16), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "少")
        lx += 24
        for i, c in enumerate(self.COLORS):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(c))
            p.drawRoundedRect(QRectF(lx + i * (self.CELL - 1), legend_y, 13, 13), 3, 3)
        p.setPen(QColor(COLORS["muted"]))
        p.drawText(QRectF(lx + 5 * (self.CELL - 1) + 6, legend_y - 2, 30, 16),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "多")
        p.end()

    def mouseMoveEvent(self, event):
        pos = event.position()
        tip = ""
        for rect, cell in self._hits:
            if rect.contains(pos):
                tip = f"{cell['date']}　专注 {cell['minutes']} 分钟（{cell['count']} 个番茄）"
                break
        self.setToolTip(tip)
        super().mouseMoveEvent(event)


# ====================================================================== 柱状图
class BarChartWidget(QWidget):
    """近 7 天专注分钟数柱状图。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bars = []
        self.setMinimumHeight(230)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_data(self, bars):
        self.bars = bars or []
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        left, right, top, bottom = 42, 16, 22, 40
        chart_w = max(10, w - left - right)
        chart_h = max(10, h - top - bottom)

        # 网格线
        font = QFont(ui_font_family())
        font.setPixelSize(11)
        p.setFont(font)
        max_val = max([b["minutes"] for b in self.bars] + [60])
        nice_max = int(math.ceil(max_val / 30.0) * 30)
        for i in range(5):
            val = nice_max * i / 4
            y = top + chart_h - chart_h * i / 4
            p.setPen(QPen(QColor("#E6EFE8"), 1, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(left, y), QPointF(left + chart_w, y))
            p.setPen(QColor(COLORS["muted"]))
            p.drawText(QRectF(0, y - 8, left - 8, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       f"{int(val)}")

        if not self.bars:
            p.setPen(QColor(COLORS["muted"]))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "暂无打卡数据")
            p.end()
            return

        n = len(self.bars)
        slot = chart_w / n
        bar_w = min(42, slot * 0.5)
        for i, b in enumerate(self.bars):
            cx = left + slot * i + slot / 2
            bh = chart_h * b["minutes"] / nice_max if nice_max else 0
            x = cx - bar_w / 2
            y = top + chart_h - bh
            if b["minutes"] > 0:
                grad = QLinearGradient(0, y, 0, top + chart_h)
                grad.setColorAt(0, QColor("#68C897"))
                grad.setColorAt(1, QColor("#4CAF7A"))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(grad))
                p.drawRoundedRect(QRectF(x, y, bar_w, max(4, bh)), 6, 6)
                p.setPen(QColor(COLORS["primary_dark"]))
                p.drawText(QRectF(cx - 30, y - 18, 60, 16), Qt.AlignmentFlag.AlignCenter, f"{b['minutes']}")
            else:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor("#EAF2EC"))
                p.drawRoundedRect(QRectF(x, top + chart_h - 3, bar_w, 3), 2, 2)
            p.setPen(QColor(COLORS["text"]))
            p.drawText(QRectF(cx - slot / 2, top + chart_h + 6, slot, 16), Qt.AlignmentFlag.AlignCenter, b["label"])
            p.setPen(QColor(COLORS["muted"]))
            p.drawText(QRectF(cx - slot / 2, top + chart_h + 21, slot, 16), Qt.AlignmentFlag.AlignCenter,
                       f"周{b['weekday']}")
        p.end()


# ====================================================================== 通用卡片
class StatCard(QFrame):
    """统计数字卡片：大数字 + 说明文字。"""

    def __init__(self, label, value="0", sub="", accent=None, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(4)
        self.value_label = QLabel(value)
        self.value_label.setObjectName("statValue")
        if accent:
            self.value_label.setStyleSheet(f"color:{accent};")
        self.title_label = QLabel(label)
        self.title_label.setObjectName("statLabel")
        self.sub_label = QLabel(sub)
        self.sub_label.setObjectName("muted")
        layout.addWidget(self.value_label)
        layout.addWidget(self.title_label)
        if sub:
            layout.addWidget(self.sub_label)

    def set_value(self, value, sub=None):
        self.value_label.setText(str(value))
        if sub is not None:
            self.sub_label.setText(sub)


class PlantCard(QFrame):
    """花园里的一张植物卡片：QPainter 植物 + 名称 + 状态，可点击选中。"""

    clicked = pyqtSignal(int)

    def __init__(self, plant, parent=None):
        super().__init__(parent)
        self.plant = plant
        self.selected = False
        self.setObjectName("plantCard")
        self.setFixedSize(186, 232)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(self._style(False))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 10)
        layout.setSpacing(2)

        self.pic = PlantWidget(self, plant["species"], plant["progress"] / 100.0, plant["stage"])
        self.pic.setFixedHeight(140)
        self.pic.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.pic)

        name = QLabel(plant["name"])
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name.setStyleSheet("font-size:14px; font-weight:700;")
        name.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(name)

        bg, fg, icon = stage_style(plant["stage"])
        info = QLabel(f"{icon} {plant['species']} · {plant['stage']}")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setStyleSheet(f"color:{fg}; font-size:12px; background:{bg}; border-radius:8px; padding:3px 4px;")
        info.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(info)

        date_text = (plant.get("planted_at") or "")[:16]
        dt = QLabel(date_text)
        dt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dt.setStyleSheet("color:#7A8C84; font-size:11px;")
        dt.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(dt)

    @staticmethod
    def _style(selected):
        if selected:
            return "QFrame#plantCard { background:#F1FAF4; border:2px solid #4CAF7A; border-radius:16px; }"
        return "QFrame#plantCard { background:#FFFFFF; border:1px solid #DCE8DF; border-radius:16px; }"

    def set_selected(self, selected):
        self.selected = selected
        self.setStyleSheet(self._style(selected))

    def mousePressEvent(self, event):
        self.clicked.emit(self.plant["id"])
        super().mousePressEvent(event)


class BadgeCard(QFrame):
    """成就徽章卡片：已解锁彩色显示，未解锁灰色显示。"""

    def __init__(self, ach, parent=None):
        super().__init__(parent)
        self.ach = ach
        self.setObjectName("badgeCard")
        self.setFixedSize(206, 190)
        unlocked = ach["unlocked"]
        bg = "#FFFFFF" if unlocked else "#F4F6F4"
        border = "#DCE8DF" if unlocked else "#E6EBE7"
        self.setStyleSheet(f"QFrame#badgeCard {{ background:{bg}; border:1px solid {border}; border-radius:16px; }}")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        icon = QLabel(ach["icon"] if unlocked else "🔒")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("font-size:38px; background:transparent;" if unlocked else "font-size:30px; background:transparent;")
        layout.addWidget(icon)

        name = QLabel(ach["name"])
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name.setStyleSheet("font-size:15px; font-weight:700; background:transparent;"
                           + ("" if unlocked else " color:#8A9992;"))
        layout.addWidget(name)

        desc = QLabel(ach["description"])
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size:12px; background:transparent;" + ("color:#7A8C84;" if unlocked else "color:#9AA7A1;"))
        layout.addWidget(desc, 1)

        if unlocked:
            when = (ach.get("unlocked_at") or "")[:10]
            tip = QLabel(f"✅ 已解锁 {when}")
            tip.setAlignment(Qt.AlignmentFlag.AlignCenter)
            tip.setStyleSheet("font-size:11px; color:#2F7D5B; background:#E3F3E8; border-radius:8px; padding:3px;")
        else:
            tip = QLabel("🔒 尚未解锁")
            tip.setAlignment(Qt.AlignmentFlag.AlignCenter)
            tip.setStyleSheet("font-size:11px; color:#8A9992; background:#E9EEEA; border-radius:8px; padding:3px;")
        layout.addWidget(tip)


def make_stat_card(label, value="0", sub="", accent=None):
    return StatCard(label, value, sub, accent)


def hline():
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setStyleSheet("background:#EDF3EE; max-height:1px; border:none;")
    return line


# ====================================================================== 页面常用小工具
def page_header(title, subtitle=""):
    """页面顶部标题 + 副标题。"""
    box = QWidget()
    box.setObjectName("transparent")
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(2)
    t = QLabel(title)
    t.setObjectName("pageTitle")
    lay.addWidget(t)
    if subtitle:
        s = QLabel(subtitle)
        s.setObjectName("pageSubtitle")
        lay.addWidget(s)
    return box


def make_table(headers, stretch_last=True):
    """统一风格的数据表格：整行选中、不可编辑、交替行颜色。"""
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(40)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    header = table.horizontalHeader()
    header.setHighlightSections(False)
    header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    header.setStretchLastSection(stretch_last)
    return table


def table_item(text, id_value=None, align=None):
    item = QTableWidgetItem("" if text is None else str(text))
    if id_value is not None:
        item.setData(Qt.ItemDataRole.UserRole, id_value)
    if align is not None:
        item.setTextAlignment(align)
    return item


def selected_id(table):
    """取当前选中行第 0 列携带的主键 ID。"""
    row = table.currentRow()
    if row < 0:
        return None
    item = table.item(row, 0)
    if item is None:
        return None
    value = item.data(Qt.ItemDataRole.UserRole)
    if value is None:
        value = item.text()
    try:
        return int(value)
    except (TypeError, ValueError):
        return None