# -*- coding: utf-8 -*-
"""用 PyQt6 的 QPainter 程序化绘制实训报告插图（不依赖 graphviz / matplotlib）。

输出到 docs/images/：
  fig_dfd.png              顶层数据流图
  fig_hierarchy.png        系统功能层次图
  fig_er.png               数据库 E-R 图
  fig_flow_login.png       注册 / 登录流程
  fig_flow_pomodoro.png    番茄钟核心流程
  fig_flow_achievement.png 成就检测与解锁流程
  fig_flow_data.png        数据备份与导入导出流程
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if os.name == "nt" and Path(r"C:\Windows\Fonts").exists():
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")

from PyQt6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PyQt6.QtGui import (QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QPainter,  # noqa: E402
                         QPainterPath, QPen, QPolygonF)
from PyQt6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)

OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)

FAMILIES = set(QFontDatabase.families())
FONT = next((f for f in ["Microsoft YaHei", "微软雅黑", "Noto Sans SC", "DengXian", "SimHei", "Segoe UI"]
             if f in FAMILIES), "Sans Serif")

# 配色
C_TEXT = "#233A32"
C_MUTED = "#5E776C"
C_GREEN = "#2F7D5B"
C_GREEN_DARK = "#245C45"
C_GREEN_FILL = "#E3F3E9"
C_LIGHT = "#F2F9F4"
C_BORDER = "#9CC7B0"
C_ORANGE = "#C97F2E"
C_ORANGE_FILL = "#FFF3DF"
C_BLUE = "#3C6E9F"
C_BLUE_FILL = "#E8F1FA"
C_RED = "#B8544A"
C_RED_FILL = "#FBE9E7"
C_PURPLE = "#6B5BA5"
C_PURPLE_FILL = "#EFEBFA"
C_BG = "#FDFEFC"


def font(size, bold=False, family=None):
    f = QFont(family or FONT)
    f.setPixelSize(max(1, int(round(size))))
    f.setBold(bold)
    return f


def new_canvas(w, h):
    img = QImage(w, h, QImage.Format.Format_ARGB32)
    img.fill(QColor(C_BG))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    return img, p


def save(img, name):
    path = OUT / name
    img.save(str(path))
    print(f"  saved {name}  {img.width()}x{img.height()}")


# --------------------------------------------------------------------------- 基础图元
def rounded_box(p, x, y, w, h, fill, border, radius=12, line=2.0, dashed=False):
    pen = QPen(QColor(border), line)
    if dashed:
        pen.setStyle(Qt.PenStyle.DashLine)
    p.setPen(pen)
    p.setBrush(QColor(fill))
    p.drawRoundedRect(QRectF(x, y, w, h), radius, radius)


def plain_rect(p, x, y, w, h, fill, border, line=2.0):
    p.setPen(QPen(QColor(border), line))
    p.setBrush(QColor(fill))
    p.drawRect(QRectF(x, y, w, h))


def draw_text(p, rect, text, size=13, color=C_TEXT, bold=False, align="center", wrap=True, family=None):
    p.setFont(font(size, bold, family))
    p.setPen(QColor(color))
    flags = Qt.AlignmentFlag.AlignVCenter
    if align == "center":
        flags |= Qt.AlignmentFlag.AlignHCenter
    elif align == "left":
        flags |= Qt.AlignmentFlag.AlignLeft
    else:
        flags |= Qt.AlignmentFlag.AlignRight
    if wrap:
        flags |= Qt.TextFlag.TextWordWrap
    p.drawText(rect, flags, text)


def text_badge(p, x, y, text, size=12, color=C_TEXT, bg="#FFFFFF", border="#D5E3DA", align="center"):
    """以 (x, y) 为左上角画一个白底文字标签，返回宽度。"""
    f = font(size, False)
    fm = QFontMetricsF(f)
    tw = fm.horizontalAdvance(text) + 14
    th = fm.height() + 8
    if align == "center":
        rx = x - tw / 2
    elif align == "right":
        rx = x - tw
    else:
        rx = x
    ry = y - th / 2
    p.setPen(QPen(QColor(border), 1.0))
    p.setBrush(QColor(bg))
    p.drawRoundedRect(QRectF(rx, ry, tw, th), 6, 6)
    p.setFont(f)
    p.setPen(QColor(color))
    p.drawText(QRectF(rx, ry, tw, th), Qt.AlignmentFlag.AlignCenter, text)
    return tw


def arrow_head(p, tip, prev, color, size=11, half=5.5):
    dx, dy = tip[0] - prev[0], tip[1] - prev[1]
    length = (dx * dx + dy * dy) ** 0.5 or 1.0
    ux, uy = dx / length, dy / length
    bx, by = tip[0] - ux * size, tip[1] - uy * size
    left = QPointF(bx - uy * half, by + ux * half)
    right = QPointF(bx + uy * half, by - ux * half)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawPolygon(QPolygonF([QPointF(*tip), left, right]))


def poly_arrow(p, pts, color=C_GREEN_DARK, width=2.2, both=False, dashed=False):
    pen = QPen(QColor(color), width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    if dashed:
        pen.setStyle(Qt.PenStyle.DashLine)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPolyline(QPolygonF([QPointF(*pt) for pt in pts]))
    arrow_head(p, pts[-1], pts[-2], color)
    if both:
        arrow_head(p, pts[0], pts[1], color)


def edge_label(p, x, y, text, size=12, color=C_TEXT, align="center", bold=False):
    return text_badge(p, x, y, text, size=size, color=color, bg="#FFFFFF", border="#DCE8DF", align=align)


def stadium(p, cx, cy, w, h, text, size=15):
    rounded_box(p, cx - w / 2, cy - h / 2, w, h, C_GREEN, C_GREEN, radius=h / 2, line=1.5)
    draw_text(p, QRectF(cx - w / 2 + 8, cy - h / 2, w - 16, h), text, size=size, color="#FFFFFF", bold=True)


def proc_box(p, cx, cy, w, h, text, size=13.5, fill=C_LIGHT, border=C_BORDER, text_color=C_TEXT, bold=False):
    rounded_box(p, cx - w / 2, cy - h / 2, w, h, fill, border, radius=10, line=1.8)
    draw_text(p, QRectF(cx - w / 2 + 10, cy - h / 2 + 4, w - 20, h - 8), text, size=size,
              color=text_color, bold=bold)


def diamond(p, cx, cy, w, h, text, size=13, fill=C_ORANGE_FILL, border=C_ORANGE):
    pts = [QPointF(cx, cy - h / 2), QPointF(cx + w / 2, cy), QPointF(cx, cy + h / 2), QPointF(cx - w / 2, cy)]
    p.setPen(QPen(QColor(border), 2.0))
    p.setBrush(QColor(fill))
    p.drawPolygon(QPolygonF(pts))
    draw_text(p, QRectF(cx - w / 2 + 22, cy - h / 2 + 6, w - 44, h - 12), text, size=size,
              color="#6B4A14", bold=False)


# =========================================================================== 图 1：顶层数据流图
def draw_dfd():
    W, H = 1460, 830
    img, p = new_canvas(W, H)

    rounded_box(p, 40, 195, 190, 250, C_ORANGE_FILL, C_ORANGE, radius=10)
    draw_text(p, QRectF(50, 265, 170, 40), "用户", size=24, bold=True, color="#7A4A12")
    draw_text(p, QRectF(50, 305, 170, 30), "（专注学习者）", size=13, color="#8A6332")

    rounded_box(p, 40, 555, 190, 180, C_RED_FILL, C_RED, radius=10)
    draw_text(p, QRectF(50, 600, 170, 40), "管理员", size=24, bold=True, color="#8C3B32")
    draw_text(p, QRectF(50, 640, 170, 30), "（后台运维）", size=13, color="#9A5A52")

    rounded_box(p, 440, 250, 470, 320, C_GREEN_FILL, C_GREEN, radius=18, line=3.0)
    p.setPen(QPen(QColor(C_GREEN), 2.0))
    p.setBrush(QColor("#FFFFFF"))
    p.drawEllipse(QRectF(456, 266, 36, 36))
    draw_text(p, QRectF(456, 266, 36, 36), "0", size=16, bold=True, color=C_GREEN_DARK)
    draw_text(p, QRectF(470, 328, 410, 46), "专注花园番茄钟系统", size=28, bold=True, color=C_GREEN_DARK)
    draw_text(p, QRectF(470, 392, 410, 84),
              "PyQt6 桌面端（用户端 6 模块 / 管理端 7 页面）\n"
              "Service 业务层 · CLI 命令行\n"
              "Storage 存储适配层（MySQL → JSON → 内存 自动降级）",
              size=14.5, color="#365F4E")
    draw_text(p, QRectF(470, 500, 410, 40), "番茄钟 · 花园 · 任务 · 统计 · 成就 · 数据 · 后台管理",
              size=12.5, color=C_MUTED)

    # 用户 → 系统（输入）
    for y, lab in [(238, "注册 / 登录 / 切换账号"), (270, "任务 · 目标 · 导入数据"), (302, "开始 / 暂停 / 放弃专注")]:
        poly_arrow(p, [(230, y), (440, y)], C_GREEN_DARK, 2.4)
        edge_label(p, 335, y - 13, lab, size=11.5)
    # 系统 → 用户（输出）
    for y, lab in [(352, "计时状态 · 花园画面"), (386, "统计图表 · 徽章解锁通知"), (420, "导出文件 · 操作提示")]:
        poly_arrow(p, [(440, y), (230, y)], "#3C6E9F", 2.4)
        edge_label(p, 335, y - 13, lab, size=11.5, color="#2C557D")

    # 管理员 → 系统
    for y, lab in [(590, "用户 / 任务 / 记录维护"), (622, "徽章与备份管理"), (654, "清空 / 恢复数据")]:
        poly_arrow(p, [(230, y), (440, y)], C_GREEN_DARK, 2.4)
        edge_label(p, 335, y - 13, lab, size=11.5)
    # 系统 → 管理员
    poly_arrow(p, [(440, 700), (230, 700)], "#3C6E9F", 2.4)
    edge_label(p, 335, 687, "全库统计总览 · 操作结果", size=11.5, color="#2C557D")

    # 数据存储 D1~D6（右侧）
    stores = [
        ("D1", "用户数据", "users · admins", "账号数据读写"),
        ("D2", "任务数据", "tasks", "任务数据读写"),
        ("D3", "番茄记录", "pomodoro_records", "记录数据读写"),
        ("D4", "花园植物", "plants", "植物数据读写"),
        ("D5", "成就数据", "achievements · user_achievements", "徽章数据读写"),
        ("D6", "目标与备份", "goals · 备份归档（JSON）", "目标备份读写"),
    ]
    sy0, sh, sgap = 56, 78, 26
    start_ys = [262, 320, 378, 436, 494, 552]
    for i, (sid, name, detail, flow_lab) in enumerate(stores):
        y = sy0 + i * (sh + sgap)
        cy = y + sh / 2
        x, w = 1130, 290
        # 数据存储符号：左端双竖线
        rounded_box(p, x, y, w, sh, "#FFFFFF", C_BORDER, radius=6, line=1.8)
        p.setPen(QPen(QColor(C_BORDER), 1.4))
        p.drawLine(QPointF(x + 54, y), QPointF(x + 54, y + sh))
        p.drawLine(QPointF(x + 60, y), QPointF(x + 60, y + sh))
        draw_text(p, QRectF(x, y, 54, sh), sid, size=16, bold=True, color=C_GREEN_DARK)
        draw_text(p, QRectF(x + 68, y + 8, w - 76, 30), name, size=15, bold=True, align="left")
        draw_text(p, QRectF(x + 68, y + 38, w - 76, 30), detail,
                  size=10.5 if len(detail) > 22 else 11.5, color=C_MUTED, align="left", family="Consolas")

        # 系统 → 存储：折线双向箭头
        y_start = start_ys[i]
        x_turn = 1000 + i * 16
        pts = [(910, y_start), (x_turn, y_start), (x_turn, cy), (x + 4, cy)]
        poly_arrow(p, pts, "#3C6E9F", 2.2, both=True)
        edge_label(p, 914, y_start - 13, flow_lab, size=11, color="#2C557D", align="left")

    # 图例
    lx, ly = 40, 770
    p.setPen(QPen(QColor("#D5E3DA"), 1.2))
    p.setBrush(QColor("#FFFFFF"))
    p.drawRoundedRect(QRectF(lx, ly, 900, 40), 8, 8)
    p.setFont(font(12.5))
    p.setPen(QColor(C_MUTED))
    p.drawText(QRectF(lx + 16, ly, 880, 40), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
               "说明：矩形 = 外部实体；圆角框 0 = 系统加工；双竖线框 D1~D6 = 数据存储；"
               "→ 为数据流，系统与数据存储之间为双向读写。")
    p.end()
    save(img, "fig_dfd.png")


# =========================================================================== 图 2：功能层次图
def draw_hierarchy():
    W, H = 1560, 640
    img, p = new_canvas(W, H)

    # 根节点
    root_x, root_y, root_w, root_h = 610, 26, 340, 62
    rounded_box(p, root_x, root_y, root_w, root_h, C_GREEN, C_GREEN, radius=14, line=1.5)
    draw_text(p, QRectF(root_x, root_y, root_w, root_h), "专注花园番茄钟系统", size=23, bold=True, color="#FFFFFF")
    root_cx = root_x + root_w / 2
    root_bottom = root_y + root_h

    # 二级节点
    l2 = [
        ("用户端（PyQt6 主窗口 · 6 大模块）", 50, 630),
        ("管理端（PyQt6 后台 · 7 个页面）", 700, 570),
        ("命令行 CLI（共用 Service）", 1290, 250),
    ]
    l2_y, l2_h = 136, 50
    bus_y = 112
    p.setPen(QPen(QColor(C_GREEN), 2.4))
    p.drawLine(QPointF(root_cx, root_bottom), QPointF(root_cx, bus_y))
    centers = []
    for title, x, w in l2:
        cx = x + w / 2
        centers.append(cx)
        p.drawLine(QPointF(cx, bus_y), QPointF(cx, l2_y))
        rounded_box(p, x, l2_y, w, l2_h, C_GREEN_FILL, C_GREEN, radius=10, line=2.2)
        draw_text(p, QRectF(x + 6, l2_y, w - 12, l2_h), title, size=15, bold=True, color=C_GREEN_DARK)
    p.drawLine(QPointF(centers[0], bus_y), QPointF(centers[-1], bus_y))

    # 三级节点：模块卡片
    user_mods = [
        ("番茄钟核心", "🍅", ["25/5/15 计时", "暂停/放弃/跳过", "分心 60 秒枯萎", "完成弹窗庆祝", "本轮植物预览"]),
        ("专注花园", "🌱", ["6 品种手绘卡", "成熟/枯萎态", "搜索与筛选", "种一棵植物", "编辑 / 删除"]),
        ("任务绑定", "📋", ["新增/编辑/删除", "优先级与状态", "完成/取消完成", "番茄数自动统计", "搜索与筛选"]),
        ("统计面板", "📊", ["日/周/月汇总", "连续打卡天数", "近 7 日柱状图", "16 周热力图", "专注目标 CRUD"]),
        ("成就系统", "🏅", ["10 枚徽章墙", "解锁进度条", "搜索与筛选", "重新检测成就", "解锁弹窗"]),
        ("数据管理", "💾", ["新建 / 重命名", "恢复 / 删除备份", "JSON / CSV 导出", "合并 / 覆盖导入", "清空我的数据"]),
    ]
    admin_mods = [
        ("系统总览", "🧭", ["全库统计卡", "最近记录", "存储与连接", "数据库状态"]),
        ("用户管理", "👥", ["搜索筛选", "新增用户", "编辑/改密", "删除用户"]),
        ("任务管理", "📋", ["关键词搜索", "状态筛选", "优先级筛选", "新增改删"]),
        ("番茄记录", "🍅", ["关键词搜索", "类型/状态", "补录记录", "编辑/删除"]),
        ("花园植物", "🌿", ["搜索植物", "状态筛选", "品种筛选", "新增改删"]),
        ("成就管理", "🏅", ["搜索徽章", "新增徽章", "编辑徽章", "删除徽章"]),
        ("数据管理", "🗄", ["全库备份", "重命名/恢复", "导出 / 导入", "清空全库"]),
    ]
    cli_lines = ["start · stats", "tasks", "garden", "records", "goals", "achievements", "backup",
                 "export / import", "clear / register", "admin"]

    l3_y, l3_h = 252, 310
    bus2_y = (l2_y + l2_h + l3_y) / 2

    def draw_module(x, y, w, h, title, icon, bullets, title_size=14.5, bullet_size=11.2, fill=C_LIGHT):
        rounded_box(p, x, y, w, h, fill, C_BORDER, radius=10, line=1.8)
        # 标题区
        rounded_box(p, x, y, w, 62, "#D6EEDF", C_BORDER, radius=10, line=1.8)
        draw_text(p, QRectF(x + 2, y + 4, w - 4, 30), f"{icon} {title}", size=title_size, bold=True,
                  color=C_GREEN_DARK)
        draw_text(p, QRectF(x + 2, y + 32, w - 4, 24), "────────", size=9, color="#8DB9A0")
        by = y + 76
        step = (h - 86) / max(1, len(bullets))
        for i, b in enumerate(bullets):
            cy = by + step * i + step / 2
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(C_GREEN))
            p.drawEllipse(QPointF(x + 13, cy), 2.3, 2.3)
            draw_text(p, QRectF(x + 19, cy - step / 2, w - 22, step), b, size=bullet_size,
                      color=C_TEXT, align="left", wrap=True)

    # 用户端 6 个模块
    ux0, u_gap = 50, 8
    uw = (630 - u_gap * 5) / 6
    p.setPen(QPen(QColor(C_GREEN), 2.0))
    p.drawLine(QPointF(centers[0], l2_y + l2_h), QPointF(centers[0], bus2_y))
    p.drawLine(QPointF(ux0 + uw / 2, bus2_y), QPointF(ux0 + 5 * (uw + u_gap) + uw / 2, bus2_y))
    for i, (title, icon, bullets) in enumerate(user_mods):
        x = ux0 + i * (uw + u_gap)
        cx = x + uw / 2
        p.setPen(QPen(QColor(C_GREEN), 2.0))
        p.drawLine(QPointF(cx, bus2_y), QPointF(cx, l3_y))
        draw_module(x, l3_y, uw, l3_h, title, icon, bullets, title_size=14, bullet_size=10.5)

    # 管理端 7 个模块
    ax0, a_gap = 700, 6
    aw = (570 - a_gap * 6) / 7
    p.setPen(QPen(QColor("#7A6A3A"), 2.0))
    p.drawLine(QPointF(centers[1], l2_y + l2_h), QPointF(centers[1], bus2_y))
    p.drawLine(QPointF(ax0 + aw / 2, bus2_y), QPointF(ax0 + 6 * (aw + a_gap) + aw / 2, bus2_y))
    for i, (title, icon, bullets) in enumerate(admin_mods):
        x = ax0 + i * (aw + a_gap)
        cx = x + aw / 2
        p.setPen(QPen(QColor("#7A6A3A"), 2.0))
        p.drawLine(QPointF(cx, bus2_y), QPointF(cx, l3_y))
        draw_module(x, l3_y, aw, l3_h, title, icon, bullets, title_size=12,
                    bullet_size=9.8, fill="#FCF9EF")

    # CLI 模块
    cx3 = centers[2]
    p.setPen(QPen(QColor("#3C6E9F"), 2.0))
    p.drawLine(QPointF(cx3, l2_y + l2_h), QPointF(cx3, l3_y))
    rounded_box(p, 1290, l3_y, 250, l3_h, "#F1F6FB", "#9DBAD6", radius=10, line=1.8)
    rounded_box(p, 1290, l3_y, 250, 62, "#E1ECF8", "#9DBAD6", radius=10, line=1.8)
    draw_text(p, QRectF(1290, l3_y + 4, 250, 34), "💻 CLI 子命令", size=14.5, bold=True, color="#2C557D")
    draw_text(p, QRectF(1290, l3_y + 34, 250, 22), "main.py --cli <命令>", size=11, color="#56779A")
    for i, line in enumerate(cli_lines):
        cy = l3_y + 82 + i * 21.5
        draw_text(p, QRectF(1310, cy - 11, 220, 22), line, size=11.5, color="#2C435A", align="left",
                  family="Consolas")

    # 图例
    p.setFont(font(12.5))
    p.setPen(QColor(C_MUTED))
    p.drawText(QRectF(50, 592, 1460, 30), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
               "说明：第一层为系统；第二层为用户端、管理端与命令行三个入口；第三层为各入口包含的功能模块及模块内的主要功能点。")
    p.end()
    save(img, "fig_hierarchy.png")


# =========================================================================== 图 3：E-R 图
def draw_er():
    W, H = 1680, 1010
    img, p = new_canvas(W, H)

    def entity(x, y, w, h, title, rows, accent=C_GREEN, fill="#F2FAF5", header="#D6EEDF"):
        rounded_box(p, x, y, w, h, fill, accent, radius=10, line=2.2)
        rounded_box(p, x, y, w, 40, header, accent, radius=10, line=2.2)
        draw_text(p, QRectF(x, y, w, 40), title, size=16.5, bold=True, color=C_GREEN_DARK)
        for i, (tag, name, note) in enumerate(rows):
            ry = y + 48 + i * 22
            tx = x + 12
            if tag:
                color = "#B4651B" if tag == "PK" else "#2C557D"
                draw_text(p, QRectF(tx, ry, 26, 20), tag, size=10.5, bold=True, color=color, align="left",
                          family="Consolas")
                tx += 28
            label = name + (f"  {note}" if note else "")
            draw_text(p, QRectF(tx, ry, w - (tx - x) - 8, 20), label, size=12,
                      color=C_TEXT if not note else C_MUTED, align="left", family="Consolas")

    def rel(cx, cy, w, h, title, sub=""):
        pts = [QPointF(cx, cy - h / 2), QPointF(cx + w / 2, cy), QPointF(cx, cy + h / 2), QPointF(cx - w / 2, cy)]
        p.setPen(QPen(QColor(C_ORANGE), 2.0))
        p.setBrush(QColor(C_ORANGE_FILL))
        p.drawPolygon(QPolygonF(pts))
        draw_text(p, QRectF(cx - w / 2 + 10, cy - h / 2 + 4, w - 20, h - 8 if not sub else h - 26),
                  title, size=14, bold=True, color="#7A4A12")
        if sub:
            draw_text(p, QRectF(cx - w / 2 + 8, cy + 2, w - 16, h / 2 - 6), sub, size=10, color="#8A6332")

    # ---------- 实体（矩形）
    entity(680, 40, 300, 168, "users 用户", [
        ("PK", "id", "INT 自增"),
        ("", "username", "VARCHAR(30) 唯一"),
        ("", "password", "哈希"),
        ("", "nickname", "昵称"),
        ("", "created_at", ""),
    ])
    entity(60, 40, 270, 150, "admins 管理员", [
        ("PK", "id", "INT 自增"),
        ("", "username", "VARCHAR(30) 唯一"),
        ("", "password", "哈希"),
        ("", "created_at", ""),
    ], accent="#B8544A", fill="#FDF3F1", header="#F8DEDA")
    entity(1340, 40, 300, 196, "achievements 徽章", [
        ("PK", "id", "INT 自增"),
        ("", "code", "唯一编码"),
        ("", "name / icon", ""),
        ("", "condition_type", ""),
        ("", "threshold", "阈值"),
        ("", "description", ""),
    ], accent="#6B5BA5", fill="#F7F4FD", header="#E7E0F7")
    entity(300, 380, 290, 186, "tasks 待办任务", [
        ("PK", "id", ""),
        ("FK", "user_id", "→ users.id"),
        ("", "title / description", ""),
        ("", "priority / status", ""),
        ("", "est_pomodoros", ""),
        ("", "created_at / completed_at", ""),
    ])
    entity(800, 560, 320, 206, "pomodoro_records 番茄记录", [
        ("PK", "id", ""),
        ("FK", "user_id", "→ users.id"),
        ("FK", "task_id", "→ tasks.id（可空）"),
        ("", "kind / duration_min", ""),
        ("", "status", "完成 / 放弃"),
        ("", "started_at / ended_at", ""),
        ("", "note", ""),
    ])
    entity(1340, 560, 300, 186, "plants 花园植物", [
        ("PK", "id", ""),
        ("FK", "user_id", "→ users.id"),
        ("FK", "record_id", "→ records.id"),
        ("", "name / species", ""),
        ("", "stage / progress", ""),
        ("", "planted_at / note", ""),
    ])
    entity(60, 720, 280, 186, "goals 专注目标", [
        ("PK", "id", ""),
        ("FK", "user_id", "→ users.id"),
        ("", "period", "日 / 周 / 月"),
        ("", "target_minutes", ""),
        ("", "note", ""),
        ("", "created_at", ""),
    ])

    # ---------- 关系（菱形）
    # 管理：admins 1 ── N users
    rel(505, 118, 150, 82, "管理", "后台维护")
    poly_arrow(p, [(330, 118), (430, 118)], C_GREEN_DARK, 2.2)
    poly_arrow(p, [(580, 118), (680, 118)], C_GREEN_DARK, 2.2)
    edge_label(p, 372, 101, "1", size=13)
    edge_label(p, 636, 101, "N", size=13)

    # 解锁：users M ── N achievements （生成 user_achievements）
    rel(1170, 118, 140, 82, "解锁", "M : N")
    poly_arrow(p, [(980, 118), (1100, 118)], C_GREEN_DARK, 2.2)
    poly_arrow(p, [(1240, 118), (1340, 118)], C_GREEN_DARK, 2.2)
    edge_label(p, 1035, 101, "M", size=13)
    edge_label(p, 1288, 101, "N", size=13)
    draw_text(p, QRectF(1040, 168, 260, 46),
              "关联表 user_achievements\n(id, user_id, achievement_id, unlocked_at，联合唯一)",
              size=11, color=C_MUTED, align="center")

    # 拥有：users 1 ── N tasks
    rel(600, 300, 140, 80, "拥有")
    poly_arrow(p, [(740, 208), (600, 260)], C_GREEN_DARK, 2.2)
    poly_arrow(p, [(600, 340), (450, 380)], C_GREEN_DARK, 2.2)
    edge_label(p, 676, 226, "1", size=13)
    edge_label(p, 470, 348, "N", size=13)

    # 产生：users 1 ── N pomodoro_records
    rel(900, 390, 150, 82, "产生")
    poly_arrow(p, [(900, 208), (900, 349)], C_GREEN_DARK, 2.2)
    poly_arrow(p, [(900, 431), (900, 560)], C_GREEN_DARK, 2.2)
    edge_label(p, 916, 270, "1", size=13)
    edge_label(p, 916, 486, "N", size=13)

    # 绑定：tasks 1 ── N records
    rel(690, 620, 140, 76, "绑定", "可空")
    poly_arrow(p, [(470, 566), (470, 620), (620, 620)], C_GREEN_DARK, 2.2)
    poly_arrow(p, [(760, 620), (800, 620)], C_GREEN_DARK, 2.2)
    edge_label(p, 486, 592, "1", size=13)
    edge_label(p, 778, 603, "N", size=13)

    # 培育：records 1 ── 1 plants
    rel(1230, 620, 140, 80, "培育", "1 : 1")
    poly_arrow(p, [(1120, 620), (1160, 620)], C_GREEN_DARK, 2.2)
    poly_arrow(p, [(1300, 620), (1340, 620)], C_GREEN_DARK, 2.2)
    edge_label(p, 1140, 603, "1", size=13)
    edge_label(p, 1320, 603, "1", size=13)

    # 设定：users 1 ── N goals（沿左侧空白区域走折线：users 左侧 → 下方 → goals）
    rel(200, 620, 130, 74, "设定")
    poly_arrow(p, [(680, 196), (200, 196), (200, 583)], C_GREEN_DARK, 2.2)
    poly_arrow(p, [(200, 657), (200, 720)], C_GREEN_DARK, 2.2)
    edge_label(p, 216, 300, "1", size=13)
    edge_label(p, 216, 686, "N", size=13)

    # 图例 / 说明
    p.setPen(QPen(QColor("#D5E3DA"), 1.2))
    p.setBrush(QColor("#FFFFFF"))
    p.drawRoundedRect(QRectF(400, 830, 1230, 140), 10, 10)
    p.setFont(font(13))
    p.setPen(QColor(C_TEXT))
    p.drawText(QRectF(420, 842, 1200, 30), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
               "E-R 图说明：矩形 = 实体；菱形 = 实体间的联系；1 / N / M 为联系基数；PK = 主键，FK = 外键。")
    lines = [
        "• users 1 : N tasks（拥有）；users 1 : N pomodoro_records（产生）；tasks 1 : N pomodoro_records（绑定，task_id 可空，删除任务时置 NULL）。",
        "• pomodoro_records 1 : 1 plants（培育，一条专注记录对应一棵植物）；plants 同时保留 user_id 便于直接按用户查询花园。",
        "• users M : N achievements（解锁），由关联表 user_achievements 实现，(user_id, achievement_id) 联合唯一；users 1 : N goals（设定）；admins 负责后台管理。",
    ]
    for i, line in enumerate(lines):
        p.setFont(font(12))
        p.setPen(QColor(C_MUTED))
        p.drawText(QRectF(420, 878 + i * 28, 1200, 26), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, line)

    p.end()
    save(img, "fig_er.png")


# =========================================================================== 图 4：注册 / 登录流程
def draw_flow_login():
    W, H = 1020, 790
    img, p = new_canvas(W, H)
    cx = 470

    stadium(p, cx, 38, 150, 44, "开始", 15)
    proc_box(p, cx, 110, 400, 52, "主页点击「我是用户」，打开登录 / 注册对话框")
    diamond(p, cx, 224, 260, 86, "已有账号？")

    # 登录主路径
    proc_box(p, cx, 332, 410, 58, "输入用户名 / 密码，AuthService.login()\n校验加盐 SHA-256 哈希", size=13)
    diamond(p, cx, 448, 250, 86, "校验通过？")
    proc_box(p, cx, 592, 400, 58, "进入用户端主窗口\n（侧栏：番茄钟 / 花园 / 任务 / 统计 / 成就 / 数据）", size=13)
    stadium(p, cx, 700, 300, 46, "结束：开始今日专注", 14)

    # 注册分支
    proc_box(p, 800, 224, 340, 62, "切换到「注册」页\n填写用户名（2~20 位）、昵称、密码（≥6 位）", size=12.5,
             fill=C_BLUE_FILL, border="#9DBAD6", text_color="#223B54")
    diamond(p, 800, 336, 240, 86, "格式校验通过？\n（用户名未被占用）", size=12)
    proc_box(p, 800, 456, 340, 62, "AuthService.register()\n写入 users 表 → 自动登录", size=13,
             fill=C_BLUE_FILL, border="#9DBAD6", text_color="#223B54")

    # 连线：开始 → 对话框
    poly_arrow(p, [(cx, 60), (cx, 84)])
    poly_arrow(p, [(cx, 136), (cx, 181)])
    # 已有账号：是（向下） / 否（向右）
    poly_arrow(p, [(cx, 267), (cx, 303)])
    edge_label(p, cx + 16, 285, "是", size=13)
    poly_arrow(p, [(600, 224), (630, 224)])
    edge_label(p, 615, 208, "否", size=13)
    # 注册：校验通过？
    poly_arrow(p, [(800, 286), (800, 293)])
    poly_arrow(p, [(800, 379), (800, 425)])
    edge_label(p, 816, 402, "是", size=13)
    # 注册校验失败：右侧回路
    poly_arrow(p, [(920, 336), (985, 336), (985, 224), (970, 224)], C_RED, 2.2)
    edge_label(p, 948, 296, "否：提示重填", size=11.5, color=C_RED)
    # 登录校验失败：左侧回路
    poly_arrow(p, [(345, 448), (230, 448), (230, 332), (265, 332)], C_RED, 2.2)
    edge_label(p, 286, 480, "否：提示「用户名或密码错误」", size=11.5, color=C_RED)
    # 登录通过 → 主窗口
    poly_arrow(p, [(cx, 491), (cx, 563)])
    edge_label(p, cx + 18, 526, "是", size=13)
    # 注册成功 → 主窗口（右侧汇入）
    poly_arrow(p, [(800, 487), (800, 592), (670, 592)], C_BLUE, 2.2)
    edge_label(p, 724, 574, "注册成功", size=12, color="#2C557D")
    # 主窗口 → 结束
    poly_arrow(p, [(cx, 621), (cx, 677)])

    p.end()
    save(img, "fig_flow_login.png")


# =========================================================================== 图 5：番茄钟核心流程
def draw_flow_pomodoro():
    W, H = 1200, 1090
    img, p = new_canvas(W, H)
    cx = 450

    stadium(p, cx, 36, 170, 44, "开始专注", 15)
    proc_box(p, cx, 106, 500, 54, "选择模式：专注 25 / 短休息 5 / 长休息 15 分钟，或自定义专注时长")
    proc_box(p, cx, 184, 480, 52, "可选操作：绑定待办任务、填写本轮备注、选择植物品种")
    proc_box(p, cx, 262, 500, 56, "点击「开始」：启动 QTimer（每秒 _tick），记录 started_at，\n右侧预览植物随进度生长")
    diamond(p, cx, 372, 330, 100, "计时过程中发生什么？", size=13.5)

    # 左：暂停 / 继续
    proc_box(p, 150, 372, 204, 96, "暂停：停止 QTimer\n再次点击继续恢复计时\n（暂停超过 60 秒\n判定为分心，本轮枯萎）", size=11.5,
             fill=C_ORANGE_FILL, border=C_ORANGE, text_color="#6B4A14")
    poly_arrow(p, [(285, 372), (252, 372)], C_ORANGE, 2.2)
    edge_label(p, 268, 356, "暂停", size=12)
    poly_arrow(p, [(150, 324), (150, 262), (200, 262)], C_ORANGE, 2.2)
    edge_label(p, 158, 290, "继续", size=12, color="#7A4A12")

    # 右：放弃 / 分心
    proc_box(p, 900, 372, 230, 92, "点击「放弃」或\n暂停超过 60 秒被判定分心\n→ abandon_focus()", size=12.5,
             fill=C_RED_FILL, border=C_RED, text_color="#7C3B34")
    poly_arrow(p, [(615, 372), (785, 372)], C_RED, 2.2)
    edge_label(p, 700, 356, "放弃 / 分心超 60 秒", size=12, color=C_RED)
    proc_box(p, 900, 482, 230, 68, "写入「放弃」专注记录\n按已投入比例生成\n「已枯萎」植物", size=12, fill=C_RED_FILL,
             border=C_RED, text_color="#7C3B34")
    proc_box(p, 900, 580, 230, 52, "刷新花园 / 记录表\n提示本轮已放弃", size=12, fill=C_RED_FILL, border=C_RED,
             text_color="#7C3B34")
    stadium(p, 900, 660, 230, 44, "结束（本轮作废）", 13.5)
    poly_arrow(p, [(900, 418), (900, 448)], C_RED, 2.2)
    poly_arrow(p, [(900, 516), (900, 554)], C_RED, 2.2)
    poly_arrow(p, [(900, 606), (900, 638)], C_RED, 2.2)

    # 主路径：倒计时归零
    diamond(p, cx, 480, 250, 86, "当前模式是？", size=14)
    poly_arrow(p, [(cx, 422), (cx, 437)])
    edge_label(p, cx + 72, 430, "倒计时归零", size=12)

    # 左：休息
    proc_box(p, 150, 480, 214, 96, "休息完成：\n写入「完成」休息记录\n（不长植物、\n不触发成就检测）", size=12,
             fill=C_BLUE_FILL, border="#9DBAD6", text_color="#223B54")
    poly_arrow(p, [(325, 480), (257, 480)], C_BLUE, 2.2)
    edge_label(p, 290, 464, "休息", size=12, color="#2C557D")
    stadium(p, 150, 592, 170, 44, "结束", 14)
    poly_arrow(p, [(150, 528), (150, 570)], C_BLUE, 2.2)

    # 主路径：专注完成
    poly_arrow(p, [(cx, 523), (cx, 562)])
    edge_label(p, cx + 16, 542, "专注", size=13)
    proc_box(p, cx, 600, 430, 66, "complete_focus()：写入「完成」专注记录\n生成「已成熟」植物（progress = 100）", size=13)
    proc_box(p, cx, 696, 430, 56, "若绑定任务为「待办」→ 自动推进为「进行中」", size=13)
    proc_box(p, cx, 790, 430, 62, "check_and_unlock()：汇总指标并逐枚比对徽章\n满足条件的徽章写入 user_achievements", size=12.5)
    proc_box(p, cx, 886, 450, 66, "弹出完成弹窗（展示成熟植物）\n如有新徽章 → 再弹出解锁弹窗", size=13)
    proc_box(p, cx, 972, 400, 50, "刷新今日概览 / 记录表 / 花园 / 统计", size=12.5)
    stadium(p, cx, 1046, 290, 46, "结束（界面自动切到短休息）", 14)

    poly_arrow(p, [(cx, 633), (cx, 668)])
    poly_arrow(p, [(cx, 724), (cx, 759)])
    poly_arrow(p, [(cx, 821), (cx, 853)])
    poly_arrow(p, [(cx, 919), (cx, 947)])
    poly_arrow(p, [(cx, 997), (cx, 1023)])

    p.end()
    save(img, "fig_flow_pomodoro.png")


# =========================================================================== 图 6：成就检测与解锁流程
def draw_flow_achievement():
    W, H = 980, 800
    img, p = new_canvas(W, H)
    cx = 390

    stadium(p, cx, 36, 190, 44, "开始检测", 15)
    proc_box(p, cx, 104, 470, 52, "触发时机：专注完成 / 手动修改记录 / 点击「重新检测成就」")
    proc_box(p, cx, 180, 480, 62, "AchievementService._metrics(user_id)：\n累计番茄数 · 连续天数 · 单日最多番茄 / 分钟 · 早起 / 夜猫 · 已完成任务数",
             size=12.5)
    proc_box(p, cx, 264, 430, 52, "读取该用户已解锁徽章 id 集合 unlocked_ids", size=13)
    proc_box(p, cx, 346, 430, 52, "遍历 achievements 表中的每一枚徽章", size=13)
    diamond(p, cx, 446, 310, 90, "已解锁？否 且\n指标值 ≥ 阈值 threshold？", size=12.5)

    # 否：继续下一枚（右侧回路）
    proc_box(p, 740, 446, 180, 60, "跳过，继续\n下一枚徽章", size=12.5, fill="#F4F4F4", border="#B9C2BC",
             text_color=C_MUTED)
    poly_arrow(p, [(545, 446), (648, 446)], C_MUTED, 2.2)
    edge_label(p, 596, 430, "否", size=13)
    poly_arrow(p, [(740, 416), (740, 346), (605, 346)], C_MUTED, 2.2)
    edge_label(p, 676, 332, "还有下一枚", size=11.5, color=C_MUTED)

    # 是：解锁
    proc_box(p, cx, 560, 470, 62, "storage.unlock_achievement()：写入 user_achievements\n（user_id + achievement_id 联合唯一，防重复解锁）", size=12.5)
    poly_arrow(p, [(cx, 491), (cx, 528)])
    edge_label(p, cx + 16, 508, "是", size=13)
    proc_box(p, cx, 654, 430, 58, "加入新解锁列表 newly\n弹窗展示新徽章，并刷新徽章墙 / 解锁进度", size=12.5)
    poly_arrow(p, [(cx, 591), (cx, 624)])
    # 解锁后继续检查剩余徽章（左侧回路）
    poly_arrow(p, [(155, 560), (105, 560), (105, 346), (174, 346)], C_GREEN_DARK, 2.2)
    edge_label(p, 44, 452, "继续\n下一枚", size=11.5)
    poly_arrow(p, [(cx, 683), (cx, 712)])
    stadium(p, cx, 738, 300, 46, "返回 newly，结束检测", 14)
    p.end()
    save(img, "fig_flow_achievement.png")


# =========================================================================== 图 7：数据备份与导入导出流程
def draw_flow_data():
    W, H = 1180, 720
    img, p = new_canvas(W, H)
    cx = 490

    stadium(p, cx, 36, 180, 44, "打开「数据管理」", 14)
    diamond(p, cx, 128, 300, 92, "选择数据操作")
    poly_arrow(p, [(cx, 58), (cx, 81)])

    # 左分支：备份 / 恢复
    proc_box(p, 165, 246, 240, 86, "BackupService：\n新建快照（全库 JSON）\n写入 data/backups/ 并记录索引", size=12.5)
    proc_box(p, 165, 352, 240, 70, "恢复：二次确认后校验备份\n清空并回灌数据，刷新各模块页面", size=12)
    stadium(p, 165, 450, 150, 42, "结束", 14)
    poly_arrow(p, [(340, 128), (165, 128), (165, 200)], C_GREEN_DARK, 2.2)
    edge_label(p, 232, 112, "备份 / 恢复", size=12)
    poly_arrow(p, [(165, 289), (165, 316)], C_GREEN_DARK, 2.2)
    poly_arrow(p, [(165, 387), (165, 428)], C_GREEN_DARK, 2.2)

    # 右分支：导出
    proc_box(p, 950, 246, 270, 86, "DataService 导出：\n生成 UTF-8 JSON（个人数据）\n或 CSV（番茄记录）→ data/exports/", size=12.5)
    proc_box(p, 950, 352, 270, 56, "弹窗提示导出文件路径与记录条数", size=12)
    stadium(p, 950, 450, 150, 42, "结束", 14)
    poly_arrow(p, [(640, 128), (950, 128), (950, 200)], C_GREEN_DARK, 2.2)
    edge_label(p, 790, 112, "导出", size=12)
    poly_arrow(p, [(950, 289), (950, 323)], C_GREEN_DARK, 2.2)
    poly_arrow(p, [(950, 380), (950, 428)], C_GREEN_DARK, 2.2)

    # 主路径：导入
    proc_box(p, cx, 246, 380, 56, "选择备份文件（JSON），选择导入模式：合并 / 覆盖", size=13)
    diamond(p, cx, 356, 290, 86, "文件与字段格式\n校验通过？", size=12.5)
    poly_arrow(p, [(cx, 174), (cx, 217)])
    edge_label(p, cx + 40, 194, "导入", size=12)
    poly_arrow(p, [(cx, 274), (cx, 312)])
    proc_box(p, cx, 466, 430, 62, "写入 storage：合并（按标题 / 时间戳去重追加）\n覆盖（先清空当前用户的任务、记录、植物、目标等）", size=12.5)
    poly_arrow(p, [(cx, 399), (cx, 434)])
    edge_label(p, cx + 16, 414, "是", size=13)
    proc_box(p, cx, 566, 400, 52, "刷新统计 / 花园 / 任务 / 记录，提示导入条数", size=12.5)
    poly_arrow(p, [(cx, 497), (cx, 539)])
    stadium(p, cx, 650, 200, 44, "结束", 14)
    poly_arrow(p, [(cx, 592), (cx, 627)])

    # 校验失败：右侧错误分支（折线从右侧空隙绕行，不穿过其他节点）
    proc_box(p, 950, 560, 230, 58, "弹出错误提示\n原数据保持不变", size=12.5, fill=C_RED_FILL, border=C_RED,
             text_color="#7C3B34")
    poly_arrow(p, [(635, 356), (730, 356), (730, 560), (835, 560)], C_RED, 2.2)
    edge_label(p, 692, 340, "否", size=13, color=C_RED)
    stadium(p, 950, 650, 150, 42, "结束", 14)
    poly_arrow(p, [(950, 589), (950, 628)], C_RED, 2.2)

    p.end()
    save(img, "fig_flow_data.png")


if __name__ == "__main__":
    print("生成报告插图 ...")
    draw_dfd()
    draw_hierarchy()
    draw_er()
    draw_flow_login()
    draw_flow_pomodoro()
    draw_flow_achievement()
    draw_flow_data()
    print("完成，输出目录：", OUT)