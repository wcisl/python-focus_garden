# -*- coding: utf-8 -*-
"""生成《专注花园番茄钟》实训报告（沿用模板封面 + 五章结构 + 图表 + 代码 + 截图）。

模板：C:\\Users\\l1819\\AppData\\Local\\Temp\\template_ref.docx（由参考模板 .doc 另存得到）
输出：docs/专注花园番茄钟实训报告.docx
生成后由 Word COM 更新目录域并另存，使目录页码为真实页码。
"""
import copy
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "docs" / "images"
TEMPLATE = Path(r"C:\Users\l1819\AppData\Local\Temp\template_ref.docx")
OUT_DOCX = ROOT / "docs" / "专注花园番茄钟实训报告.docx"

from docx import Document  # noqa: E402
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Inches, Pt, RGBColor  # noqa: E402
from docx.text.paragraph import Paragraph  # noqa: E402

doc = Document(str(TEMPLATE))


# =========================================================================== 基础工具
def set_run_font(run, ascii_font="宋体", east="宋体", size=12, bold=False, italic=False, color=None):
    run.font.name = ascii_font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), east)
    rFonts.set(qn("w:hint"), "eastAsia")


def _fmt_para(p, line=20, before=0, after=0, indent=None, align=None, keep_next=False):
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(line)
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    if indent is not None:
        pf.first_line_indent = Pt(indent)
    if align is not None:
        p.alignment = align
    pf.keep_with_next = keep_next
    return p


def P(text="", indent=True, size=12, bold=False, align=None, before=0, after=0, line=20):
    """正文段落：宋体小四（12pt），首行缩进 2 字符，固定行距 20 磅（与模板一致）。"""
    p = doc.add_paragraph()
    _fmt_para(p, line=line, before=before, after=after, indent=(size * 2 if indent else 0), align=align)
    if text:
        r = p.add_run(text)
        set_run_font(r, "宋体", "宋体", size, bold, color="1F2E28")
    return p


def H1(text, new_page=True):
    p = doc.add_paragraph(text, style="Heading 1")
    _fmt_para(p, line=20, before=6, after=12, indent=0, align=WD_ALIGN_PARAGRAPH.CENTER)
    p.paragraph_format.page_break_before = new_page
    for r in p.runs:
        set_run_font(r, "黑体", "黑体", 16, True, color="1A2B24")
    return p


def H2(text):
    p = doc.add_paragraph(text, style="Heading 2")
    _fmt_para(p, line=20, before=12, after=6, indent=0, align=WD_ALIGN_PARAGRAPH.LEFT, keep_next=True)
    for r in p.runs:
        set_run_font(r, "Times New Roman", "黑体", 15, True, color="1A2B24")
    return p


def H3(text):
    p = doc.add_paragraph(text, style="Heading 3")
    _fmt_para(p, line=20, before=8, after=4, indent=0, align=WD_ALIGN_PARAGRAPH.LEFT, keep_next=True)
    for r in p.runs:
        set_run_font(r, "Times New Roman", "黑体", 14, False, color="1A2B24")
    return p


def CAPTION(text, before=2, after=10, keep_next=True):
    p = doc.add_paragraph()
    _fmt_para(p, line=18, before=before, after=after, indent=0, align=WD_ALIGN_PARAGRAPH.CENTER, keep_next=keep_next)
    r = p.add_run(text)
    set_run_font(r, "宋体", "宋体", 10.5, False, color="2F3E38")
    return p


def IMG(fname, caption=None, width_in=5.8):
    path = IMG_DIR / fname
    assert path.exists(), f"缺少图片 {path}"
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.space_before = Pt(6)
    pf.space_after = Pt(0)
    pf.first_line_indent = Pt(0)
    pf.left_indent = Pt(0)
    pf.right_indent = Pt(0)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.keep_with_next = bool(caption)
    p.add_run().add_picture(str(path), width=Inches(width_in))
    if caption:
        CAPTION(caption)


def CODE(text, size=8.5):
    """核心代码块：Consolas 8.5 磅 + 浅绿灰底纹。"""
    text = (text or "").replace("\t", "    ").rstrip("\n")
    if not text:
        raise ValueError("空代码块")
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F3F7F4")
    pPr.insert_element_before(shd, "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap", "w:overflowPunct",
                              "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi", "w:adjustRightInd",
                              "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing", "w:mirrorIndents",
                              "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
                              "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr",
                              "w:sectPr", "w:pPrChange")
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.space_before = Pt(3)
    pf.space_after = Pt(8)
    pf.left_indent = Cm(0.15)
    pf.right_indent = Cm(0.05)
    # 短代码块整段同页，长代码块允许自然分页，避免出现大面积空白页
    pf.keep_together = len(text.splitlines()) <= 20
    # 代码前的引导段落与代码块同页，避免引导语单独占一页
    prev = p._p.getprevious()
    if prev is not None and prev.tag == qn("w:p"):
        Paragraph(prev, p._parent).paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, "Consolas", "宋体", size, False, color="1D302A")
    return p


def src(rel_path, start, end):
    """从真实源码中截取行区间（1 起始，含首尾），保证报告代码与项目一致。"""
    lines = (ROOT / rel_path).read_text(encoding="utf-8").splitlines()
    chunk = "\n".join(lines[start - 1:end])
    if not chunk.strip():
        raise ValueError(f"源码截取为空: {rel_path} {start}-{end}")
    return chunk


def _cell_shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def _table_borders(table):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "808080")
        borders.append(el)
    tblPr.append(borders)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)


def TABLE(headers, rows, widths_cm, font_size=10, center_cols=None, header_fill="E8F2EC"):
    center_cols = set(center_cols if center_cols is not None else range(len(headers)))
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _table_borders(table)

    def fill_cell(cell, text, bold, width):
        cell.width = Cm(width)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        para = cell.paragraphs[0]
        _fmt_para(para, line=15, before=2, after=2, indent=0,
                  align=WD_ALIGN_PARAGRAPH.CENTER if len(str(text)) <= 14 else WD_ALIGN_PARAGRAPH.LEFT)
        r = para.add_run(str(text))
        set_run_font(r, "宋体", "宋体", font_size, bold, color="1F2E28")

    def row_props(row, header=False):
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        trPr.append(cs)
        if header:
            th = OxmlElement("w:tblHeader")
            trPr.append(th)

    hdr = table.rows[0]
    row_props(hdr, header=True)
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        fill_cell(c, h, True, widths_cm[i])
        _cell_shade(c, header_fill)
        c.paragraphs[0].paragraph_format.keep_with_next = True
    total_rows = len(rows)
    for r_idx, row in enumerate(rows):
        new_row = table.add_row()
        row_props(new_row)
        cells = new_row.cells
        for i, val in enumerate(row):
            fill_cell(cells[i], val, False, widths_cm[i])
            para = cells[i].paragraphs[0]
            if i in center_cols and len(str(val)) > 14:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            # 除最后一行外都与下段同页，避免一张字段表被分页拆开
            para.paragraph_format.keep_with_next = r_idx < total_rows - 1
    # 列宽同时写入 tblGrid，保证固定布局下列宽按预期生效
    grid = table._tbl.tblGrid
    for i, gc in enumerate(grid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths_cm[i] / 2.54 * 1440)))
    return table


def add_toc():
    """插入 Word 目录域（打开文档时自动更新，随后由 Word COM 生成真实目录）。"""
    title = doc.add_paragraph()
    _fmt_para(title, line=24, before=0, after=12, indent=0, align=WD_ALIGN_PARAGRAPH.CENTER)
    r = title.add_run("目 录")
    set_run_font(r, "黑体", "黑体", 16, True, color="1A2B24")

    p = doc.add_paragraph()
    _fmt_para(p, line=20, before=0, after=0, indent=0)
    r1 = p.add_run()
    fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), "begin"); fc.set(qn("w:dirty"), "true")
    r1._r.append(fc)
    r2 = p.add_run()
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve")
    it.text = ' TOC \\o "1-3" \\h \\z \\u '
    r2._r.append(it)
    r3 = p.add_run()
    fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), "separate")
    r3._r.append(fc)
    r4 = p.add_run("正在生成目录……")
    set_run_font(r4, "宋体", "宋体", 12, color="555555")
    r5 = p.add_run()
    fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), "end")
    r5._r.append(fc)


# =========================================================================== 0. 处理模板：保留封面、换标题、清空后续内容
body = doc.element.body
children = list(body)

cover_count = 29  # 段落 0~28 为封面
sect_pr_cover = None
for el in children[cover_count:]:
    if el.tag == qn("w:p"):
        pPr = el.find(qn("w:pPr"))
        if pPr is not None and pPr.find(qn("w:sectPr")) is not None:
            sect_pr_cover = copy.deepcopy(pPr.find(qn("w:sectPr")))
            break
assert sect_pr_cover is not None, "未找到模板封面的分节符"
final_sect = body.find(qn("w:sectPr"))
assert final_sect is not None

# 修改封面题目（保留原段落格式：22pt 加粗下划线）
cover_title_p = doc.paragraphs[14]
assert "水果超市管理系统" in cover_title_p.text, cover_title_p.text
first = True
for r in cover_title_p.runs:
    if first and "水果超市管理系统" in r.text:
        r.text = r.text.replace("水果超市管理系统", "专注花园番茄钟")
        first = False
    elif "水果超市管理系统" in r.text:
        r.text = r.text.replace("水果超市管理系统", "")

# 删除封面之后的全部元素（保留最后的 body sectPr）
for el in children[cover_count:]:
    if el is not final_sect:
        body.remove(el)

# 在封面末尾插入带分节符的空段落：封面单独一节（无页眉），其余内容为第二节
p_break = OxmlElement("w:p")
pPr = OxmlElement("w:pPr")
pPr.append(copy.deepcopy(sect_pr_cover))
p_break.append(pPr)
final_sect.addprevious(p_break)

# 第二节页眉改为新系统名称
assert len(doc.sections) == 2
hdr = doc.sections[1].header
for para in hdr.paragraphs:
    for r in para.runs:
        if "水果超市管理系统" in r.text:
            r.text = r.text.replace("水果超市管理系统", "专注花园番茄钟")

# 模板开启了“奇偶页不同”，偶数页页眉是另一个页眉部件，也要一并替换
for part in doc.part.package.iter_parts():
    if "header" in str(part.content_type) and hasattr(part, "element"):
        for t_el in part.element.iter(qn("w:t")):
            if t_el.text and "水果超市管理系统" in t_el.text:
                t_el.text = t_el.text.replace("水果超市管理系统", "专注花园番茄钟")

# =========================================================================== 目录
add_toc()

# =========================================================================== 第一章 需求分析
H1("第一章  需求分析", new_page=True)
P("软件需求分析是软件生命周期中重要的一步，也是最关键的一步，通过软件需求分析把软件功能和性能的总体概念描述为具体的软件需求规格说明，进而确立软件开发的基础。专注花园番茄钟是面向个人学习与时间管理的一套 Windows 桌面应用，需求分析的对象主要是使用番茄钟的用户以及负责维护系统的管理员。")

H2("1.1 系统综合要求")
H3("1.1.1 功能需求")
P("在学习和工作中，很多人会用番茄工作法安排时间，但单纯倒计时的工具往往缺少持续使用的动力，也看不到自己一天天积累了多少。专注花园番茄钟把“25 分钟专注 + 5 分钟休息”的番茄工作法和“养成花园”结合起来：每完成一次专注，花园里就会长出一棵植物；中途放弃或者暂停超过 60 秒，这棵植物就会枯萎。系统采用 Python 3 与 PyQt6 开发桌面图形界面，数据以 MySQL 8.0 为主存储，当 MySQL 不可用时自动降级为本地 JSON 文件或内存存储，并在界面上提示当前存储状态。系统共包括主页面、用户登录/注册对话框、管理员登录对话框、用户端主窗口（6 个功能模块）、管理端主窗口（7 个管理页面）以及命令行（CLI）入口。")
P("本系统的需求分析工作主要从用户端、管理端和命令行三个部分展开，通过反复分析，确定系统需求主要有以下内容：")
P("1、用户端功能需求")
for t in [
    "（1）注册与登录：用户填写用户名（2~20 个字符）、昵称、密码（至少 6 位）完成注册并自动登录；登录时由 AuthService 校验加盐 SHA-256 哈希，错误时给出提示。",
    "（2）番茄钟核心：支持专注 25 分钟、短休息 5 分钟、长休息 15 分钟三种模式以及自定义专注时长；可以绑定待办任务、填写本轮备注、选择植物品种；支持开始 / 暂停 / 继续、放弃、跳过休息。暂停超过 60 秒判定为分心，植物枯萎；倒计时归零后写入“完成”记录、长出成熟植物、自动推进任务状态并检测成就，随后自动切换到短休息。",
    "（3）专注花园：用卡片墙展示用户的全部植物，包含向日葵、仙人掌、多肉、玫瑰、竹子、郁金香 6 个品种的手绘造型和成熟 / 枯萎状态；支持按名称、品种、备注搜索，按状态和品种筛选，支持新增、编辑、删除植物。",
    "（4）任务绑定：管理待办任务（标题、描述、优先级、预计番茄数、状态），支持关键词搜索、按状态和优先级筛选、新增、编辑、完成 / 取消完成、删除，并统计每个任务已经投入的番茄数。",
    "（5）统计面板：展示今日 / 本周 / 本月专注时长与番茄数、连续专注天数、近 7 天柱状图、近 16 周专注热力图；管理日 / 周 / 月专注目标，支持搜索、按周期筛选、新增、编辑、删除，并显示当前完成、完成率和还差时长。",
    "（6）成就系统：提供 10 枚默认徽章的徽章墙，显示解锁进度、已解锁 / 未解锁状态，支持按名称 / 描述搜索、按状态筛选、手动重新检测成就；完成专注或修改记录时自动检测并解锁。",
    "（7）数据管理：查看当前存储方式与个人数据量；个人备份列表支持搜索、按类型筛选、新建、重命名、恢复、删除；支持导出个人数据 JSON、导出记录 CSV、合并 / 覆盖导入以及清空个人数据。",
]:
    P(t)
P("2、管理端功能需求")
for t in [
    "（1）管理员登录：管理员输入管理员账号与密码（默认 admin / admin123）登录管理后台。",
    "（2）系统总览：展示注册用户、待办任务、番茄记录、花园植物、成就徽章数量，最近 8 条番茄记录，以及存储方式、数据库名、连接状态、专注总时长等运行信息。",
    "（3）用户管理：查看用户列表及每个用户的任务数、完成番茄数、花园植物数，支持按用户名 / 昵称搜索、新增用户、编辑用户（昵称、重置密码）、删除用户（级联删除该用户的全部数据）。",
    "（4）任务管理：查看全部用户的待办任务，支持关键词搜索、状态 / 优先级筛选、新增、编辑、删除任务。",
    "（5）番茄记录管理：查看全部用户的专注与休息记录，支持关键词搜索、状态 / 类型筛选、新增（补录）、编辑、删除记录。",
    "（6）花园植物管理：查看全部用户的植物，支持搜索、状态 / 品种筛选、新增、编辑、删除植物。",
    "（7）成就管理：维护徽章定义（编码、图标、名称、描述、条件类型、阈值），支持搜索、新增、编辑、删除，并显示每枚徽章当前的解锁人数。",
    "（8）数据管理：全库备份列表支持搜索、按类型筛选、新建全库备份、重命名、恢复、删除；支持导出全库 JSON、导入全库（覆盖）以及清空全库业务数据。",
]:
    P(t)
P("3、命令行（CLI）功能需求")
P("通过 python main.py --cli <子命令> 在控制台完成主要操作，与 GUI 共用同一套 Service 层：start（倒计时，支持绑定任务、自定义秒数和模拟放弃）、stats（统计信息）、tasks / garden / records / goals / achievements（各模块增删改查）、backup（备份管理）、export / import、clear、register、admin（管理员查看用户与删除用户）等。")
P("此外，系统要求全中文界面与中文注释；每个模块都要有列表视图以及新增、编辑、删除和搜索 / 筛选功能；本项目由 1 人完成，采用 MySQL 数据库，并实现 MySQL 连接失败时自动降级到 JSON / 内存存储且给出提示。")

H2("1.2 系统数据要求")
P("根据对系统数据需求的分析，系统需要保存的主要实体有用户账号信息、管理员信息、待办任务信息、番茄记录信息、花园植物信息、成就徽章信息、用户成就信息、专注目标信息，各实体主要包括以下属性：")
for t in [
    "1、用户账号信息（users）：主要包括用户ID、用户名、密码哈希、昵称、注册时间。其中用户ID是唯一标识，用户名不能重复。",
    "2、管理员信息（admins）：主要包括管理员ID、管理员账号、密码哈希、创建时间。其中管理员ID是唯一标识，管理员账号不能重复。",
    "3、待办任务信息（tasks）：主要包括任务ID、所属用户ID、任务标题、任务描述、优先级、状态、预计番茄数、创建时间、完成时间。其中任务ID是唯一标识。",
    "4、番茄记录信息（pomodoro_records）：主要包括记录ID、所属用户ID、绑定任务ID（可空）、计时类型（专注 / 短休息 / 长休息）、时长（分钟）、状态（完成 / 放弃）、开始时间、结束时间、备注。其中记录ID是唯一标识。",
    "5、花园植物信息（plants）：主要包括植物ID、所属用户ID、来源番茄记录ID、植物名称、品种、生长状态（生长中 / 已成熟 / 已枯萎）、生长进度、种植时间、备注。其中植物ID是唯一标识。",
    "6、成就徽章信息（achievements）：主要包括徽章ID、徽章编码、徽章名称、描述、图标、条件类型、阈值、创建时间。其中徽章ID是唯一标识，徽章编码不能重复。",
    "7、用户成就信息（user_achievements）：主要包括关联ID、用户ID、徽章ID、解锁时间。其中关联ID是唯一标识，同一用户对同一徽章只能有一条解锁记录。",
    "8、专注目标信息（goals）：主要包括目标ID、用户ID、周期（日 / 周 / 月）、目标专注分钟数、备注、创建时间。其中目标ID是唯一标识。",
]:
    P(t)
P("这些实体之间的联系为：一个用户可以拥有多个任务、多条番茄记录、多棵植物和多个专注目标；一条专注记录最多绑定一个任务，并对应培育一棵植物；用户与徽章之间是多对多关系，由用户成就表记录解锁时间；管理员负责对全库数据进行维护和管理。")

H2("1.3 逻辑模型")
H3("1.3.1 数据流图")
P("顶层数据流图反映目标系统所要实现的功能与外部环境的接口，顶层数据流图中仅有一个代表整个系统的加工，数据的源点和终点对应着系统的外部实体，表明系统输入数据的来源和数据的去向。本系统的外部实体为“用户”和“管理员”；系统右侧的 D1~D6 为数据存储，分别保存用户数据、任务数据、番茄记录、花园植物、成就数据以及目标与备份信息。专注花园番茄钟系统的顶层数据流图如图1.3.1所示。")
IMG("fig_dfd.png", "图1.3.1 专注花园番茄钟系统顶层数据流图", width_in=6.2)

# =========================================================================== 第二章 概要设计
H1("第二章  概要设计")
P("本章根据需求分析的结果确定系统的功能划分、系统结构与数据库结构，为后续的详细设计和编码实现提供依据。")

H2("2.1 系统功能划分")
P("通过对系统进行详细的需求分析，本系统分为用户端、管理端和命令行三大部分，各部分的模块划分如下：")
P("1、用户端（PyQt6 主窗口，6 个模块）")
for t in [
    "（1）番茄钟核心：25 / 5 / 15 分钟计时与自定义时长、暂停 / 继续 / 放弃 / 跳过、分心 60 秒判定、完成弹窗与成就解锁、本轮植物预览，以及番茄记录列表（搜索、状态 / 类型筛选、补录、编辑、删除）。",
    "（2）专注花园：6 个品种的植物卡片墙、成熟 / 枯萎状态展示、搜索与筛选、种一棵植物、编辑、删除。",
    "（3）任务绑定：待办任务列表、搜索、状态 / 优先级筛选、新增、编辑、完成 / 取消完成、删除。",
    "（4）统计面板：日 / 周 / 月专注时长与番茄数、连续打卡天数、近 7 天柱状图、近 16 周热力图、专注目标的新增 / 编辑 / 删除。",
    "（5）成就系统：徽章墙、解锁进度条、搜索与状态筛选、重新检测成就、解锁弹窗。",
    "（6）数据管理：存储状态、备份列表（搜索 / 筛选 / 新建 / 重命名 / 恢复 / 删除）、导出 JSON / CSV、合并 / 覆盖导入、清空个人数据。",
]:
    P(t)
P("2、管理端（PyQt6 后台，7 个页面）")
for t in [
    "（1）系统总览：全库统计卡片、最近 8 条番茄记录、存储与数据库信息。",
    "（2）用户管理：搜索、新增、编辑（昵称 / 重置密码）、删除用户。",
    "（3）任务管理：搜索、状态 / 优先级筛选、新增、编辑、删除任务。",
    "（4）番茄记录管理：搜索、状态 / 类型筛选、补录、编辑、删除记录。",
    "（5）花园植物管理：搜索、状态 / 品种筛选、新增、编辑、删除植物。",
    "（6）成就管理：搜索、新增、编辑、删除徽章。",
    "（7）数据管理：全库备份的新建 / 重命名 / 恢复 / 删除、导出全库 JSON、导入全库（覆盖）、清空全库业务数据。",
]:
    P(t)
P("3、命令行（CLI）：提供 start、stats、tasks、garden、records、goals、achievements、backup、export、import、clear、register、admin 等子命令，与 GUI 共用同一套 Service 层和存储层。")

H2("2.2 系统结构设计")
P("系统采用分层结构设计：表现层由 PyQt6 窗口、页面、对话框、自定义绘制控件以及 CLI 命令行组成；业务层由 AuthService、TaskService、GardenService、GoalService、StatsService、AchievementService、PomodoroService、DataService、BackupService 组成，并通过 AppContext 统一装配；存储层定义 Storage 抽象基类，提供 MySQLStorage、JsonStorage、MemoryStorage 三种实现，由 create_storage 工厂按“MySQL → JSON → 内存”的顺序自动选择可用存储。")
P("专注花园番茄钟的主干需求是根据系统的需求分析、系统的功能划分，确定的系统方案设计系统结构如功能层次图2.2所示：")
IMG("fig_hierarchy.png", "图2.2 系统功能层次图", width_in=6.25)
P("采用存储适配层的好处是业务层只依赖 Storage 抽象接口，切换数据库不需要修改任何界面与服务代码。当 MySQL 连接失败（服务未启动、账号密码错误等）时，create_storage 会自动降级到 data/focus_garden.json；若 JSON 文件也不可用，则降级为内存存储，并通过 AppContext.notice 在主页、侧栏和数据管理页提示用户当前已降级。")

H2("2.3 数据库设计")
P("数据库可以实现数据共享，包含所有用户可同时存取数据库中的数据，也包括用户可以用各种方式通过接口使用数据库并提供数据共享。系统采用 MySQL 8.0，数据库名为 focus_garden，字符集 utf8mb4，存储引擎 InnoDB。根据系统的需求分析、功能划分与系统方案，共设计 users、admins、tasks、pomodoro_records、plants、achievements、user_achievements、goals 8 张表，数据库 E-R 图如图2.3所示。")
IMG("fig_er.png", "图2.3 数据库 E-R 图", width_in=6.3)
P("结合在需求分析阶段建立的 E-R 图以及系统的流程，确定该系统主要由以下表组成，使用 MySQL 数据库的数据结构如下：")

FIELD_HEADERS = ["列名", "数据类型", "可否为空", "说明", "是否外键", "备注"]
FIELD_WIDTHS = [3.0, 3.3, 1.9, 3.3, 1.8, 2.1]

tables_spec = [
    ("表2.1  admins（管理员表）", [
        ("id", "INT", "否", "管理员ID（主码）", "否", "自增"),
        ("username", "VARCHAR(30)", "否", "管理员账号（唯一）", "否", ""),
        ("password", "VARCHAR(64)", "否", "密码（SHA-256 加盐哈希）", "否", ""),
        ("created_at", "DATETIME", "否", "创建时间", "否", ""),
    ]),
    ("表2.2  users（用户表）", [
        ("id", "INT", "否", "用户ID（主码）", "否", "自增"),
        ("username", "VARCHAR(30)", "否", "用户名（唯一）", "否", ""),
        ("password", "VARCHAR(64)", "否", "密码（SHA-256 加盐哈希）", "否", ""),
        ("nickname", "VARCHAR(30)", "是", "昵称", "否", "默认空串"),
        ("created_at", "DATETIME", "否", "注册时间", "否", ""),
    ]),
    ("表2.3  tasks（待办任务表）", [
        ("id", "INT", "否", "任务ID（主码）", "否", "自增"),
        ("user_id", "INT", "否", "所属用户ID", "是", "→ users.id，级联删除"),
        ("title", "VARCHAR(100)", "否", "任务标题", "否", ""),
        ("description", "VARCHAR(255)", "是", "任务描述", "否", "默认空串"),
        ("priority", "ENUM('高','中','低')", "否", "优先级", "否", "默认 '中'"),
        ("status", "ENUM('待办','进行中','已完成')", "否", "任务状态", "否", "默认 '待办'"),
        ("est_pomodoros", "INT", "否", "预计番茄数", "否", "默认 1"),
        ("created_at", "DATETIME", "否", "创建时间", "否", ""),
        ("completed_at", "DATETIME", "是", "完成时间", "否", ""),
    ]),
    ("表2.4  pomodoro_records（番茄记录表）", [
        ("id", "INT", "否", "记录ID（主码）", "否", "自增"),
        ("user_id", "INT", "否", "所属用户ID", "是", "→ users.id，级联删除"),
        ("task_id", "INT", "是", "绑定任务ID", "是", "→ tasks.id，删除任务置 NULL"),
        ("kind", "ENUM('专注','短休息','长休息')", "否", "计时类型", "否", "默认 '专注'"),
        ("duration_min", "INT", "否", "时长（分钟）", "否", "默认 25"),
        ("status", "ENUM('完成','放弃')", "否", "记录状态", "否", "默认 '完成'"),
        ("started_at", "DATETIME", "否", "开始时间", "否", ""),
        ("ended_at", "DATETIME", "是", "结束时间", "否", ""),
        ("note", "VARCHAR(255)", "是", "备注", "否", "默认空串"),
    ]),
    ("表2.5  plants（花园植物表）", [
        ("id", "INT", "否", "植物ID（主码）", "否", "自增"),
        ("user_id", "INT", "否", "所属用户ID", "是", "→ users.id，级联删除"),
        ("record_id", "INT", "是", "来源番茄记录ID", "是", "→ pomodoro_records.id，级联删除"),
        ("name", "VARCHAR(50)", "否", "植物名称", "否", ""),
        ("species", "VARCHAR(20)", "否", "植物品种", "否", "默认 '多肉'"),
        ("stage", "ENUM('生长中','已成熟','已枯萎')", "否", "生长状态", "否", "默认 '已成熟'"),
        ("progress", "INT", "否", "生长进度（0~100）", "否", "默认 100"),
        ("planted_at", "DATETIME", "否", "种植时间", "否", ""),
        ("note", "VARCHAR(255)", "是", "备注", "否", "默认空串"),
    ]),
    ("表2.6  achievements（成就徽章表）", [
        ("id", "INT", "否", "徽章ID（主码）", "否", "自增"),
        ("code", "VARCHAR(30)", "否", "徽章编码（唯一）", "否", ""),
        ("name", "VARCHAR(50)", "否", "徽章名称", "否", ""),
        ("description", "VARCHAR(200)", "是", "徽章描述", "否", "默认空串"),
        ("icon", "VARCHAR(10)", "是", "图标（emoji）", "否", "默认 '🏅'"),
        ("condition_type", "VARCHAR(30)", "否", "条件类型", "否", "total_focus / streak 等"),
        ("threshold", "INT", "否", "条件阈值", "否", "默认 1"),
        ("created_at", "DATETIME", "否", "创建时间", "否", ""),
    ]),
    ("表2.7  user_achievements（用户成就关联表）", [
        ("id", "INT", "否", "关联ID（主码）", "否", "自增"),
        ("user_id", "INT", "否", "用户ID", "是", "→ users.id，级联删除"),
        ("achievement_id", "INT", "否", "徽章ID", "是", "→ achievements.id，级联删除"),
        ("unlocked_at", "DATETIME", "否", "解锁时间", "否", ""),
        ("(user_id, achievement_id)", "UNIQUE", "—", "联合唯一约束", "否", "uk_user_achievement"),
    ]),
    ("表2.8  goals（专注目标表）", [
        ("id", "INT", "否", "目标ID（主码）", "否", "自增"),
        ("user_id", "INT", "否", "用户ID", "是", "→ users.id，级联删除"),
        ("period", "ENUM('日','周','月')", "否", "目标周期", "否", "默认 '日'"),
        ("target_minutes", "INT", "否", "目标专注分钟数", "否", "默认 120"),
        ("note", "VARCHAR(100)", "是", "备注", "否", "默认空串"),
        ("created_at", "DATETIME", "否", "创建时间", "否", ""),
    ]),
]

for cap, rows in tables_spec:
    CAPTION(cap, before=8, after=3)
    TABLE(FIELD_HEADERS, rows, FIELD_WIDTHS, font_size=9.5, center_cols=[1, 2, 4, 5])
    P("", indent=False, size=6, line=8, after=2)

P("除主键外，数据库还设置了以下唯一约束与索引：users.username、admins.username、achievements.code 唯一；user_achievements 的 (user_id, achievement_id) 联合唯一，防止同一徽章被重复解锁；tasks 建立 idx_tasks_user_status(user_id, status)，pomodoro_records 建立 idx_records_user_time(user_id, started_at) 和 idx_records_task(task_id)，plants 建立 idx_plants_user(user_id) 和 idx_plants_record(record_id)，user_achievements 建立 idx_ua_achievement(achievement_id)，goals 建立 idx_goals_user(user_id)。外键约束为：tasks.user_id → users.id（级联删除）；pomodoro_records.user_id → users.id（级联删除）、task_id → tasks.id（删除任务时置 NULL）；plants.user_id → users.id、record_id → pomodoro_records.id（级联删除）；user_achievements.user_id → users.id、achievement_id → achievements.id（级联删除）；goals.user_id → users.id（级联删除）。")

H3("2.3.1 完整建表 SQL 脚本")
P("完整的建表脚本保存在 sql/schema.sql 中，包含建库语句、8 张表的建表语句、主键、唯一约束、索引、外键，以及默认管理员（admin / admin123）和 10 枚默认徽章的初始化数据，完整 SQL 如下：")
CODE(src("sql/schema.sql", 1, 200), size=8.2)

# =========================================================================== 第三章 详细设计
H1("第三章  详细设计")
P("系统的详细设计主要包括主页面设计、用户端界面设计、管理端界面设计和命令行设计。主页面设计包括用户入口、管理员入口和退出入口；用户端界面设计包括番茄钟核心、专注花园、任务绑定、统计面板、成就系统和数据管理 6 个模块；管理端详细设计包括管理员登录、系统总览以及用户、任务、番茄记录、花园植物、成就、数据 6 个管理模块。以下通过程序流程图和文字说明对各子模块进行详细分析与设计。")

H2("3.1 主页面详细设计")
P("初次使用该系统，程序启动时先调用 create_storage() 创建存储（MySQL 优先，失败自动降级）并构造 AppContext，然后进入主页面 HomeWindow（980×680）。主页面上方是用 QPainter 手绘的花园横幅，中部显示系统名称与口号，下方提供 3 个功能按键：")
for t in [
    "“我是用户”：进入用户登录 / 注册对话框，登录成功后进入用户端主窗口。",
    "“我是管理员”：进入管理员登录对话框，验证通过后进入管理后台。",
    "“退出”：关闭窗口，退出系统。",
]:
    P(t)
P("页面底部显示当前存储方式（MySQL / JSON / 内存，降级时附带“已自动降级”提示）以及演示账号和 CLI 用法提示。登录 / 注册对话框用 QTabWidget 分成“登录”和“注册”两页：登录页输入用户名和密码，由 AuthService.login 校验；注册页输入用户名、昵称、密码和确认密码，由 AuthService.register 校验用户名长度、密码长度以及用户名是否已被占用，校验通过后写入 users 表并自动登录。注册与登录程序流程如图3.2.1所示。")
IMG("fig_flow_login.png", "图3.2.1 注册与登录程序流程图", width_in=5.3)

H2("3.2 用户端界面详细设计")
P("用户端主窗口 UserWindow（1280×840）左侧为导航栏（番茄钟、专注花园、任务绑定、统计面板、成就系统、数据管理 6 项）和当前用户信息，右侧为顶部栏与 QStackedWidget 页面容器。每个模块都遵循“顶部工具栏（搜索框 + 筛选下拉框 + 新增 / 编辑 / 删除按钮）+ 列表或卡片区 + 底部统计”的统一布局。下面分别说明 6 个模块的设计。")

H3("3.2.1 番茄钟核心模块设计")
P("番茄钟页面分为左、中、右三栏：左栏为模式按钮（专注 25、短休息 5、长休息 15）、自定义时长输入框、圆环倒计时 TimerRing 以及“开始 / 暂停 / 继续、放弃、跳过”按钮；中栏为本轮专注设置（绑定任务下拉框、备注输入框、植物生长预览）；右栏为今日概览（今日专注分钟、今日番茄数、连续天数、花园植物数）；下方为“番茄记录”表格，支持搜索任务 / 备注、按状态和类型筛选，以及补录、编辑、删除记录。")
P("计时采用 QTimer 每秒触发一次 _tick()，用 time.monotonic() 计算真实经过的秒数，避免界面卡顿造成误差。点击开始时记录 started_at，右侧预览植物随进度从幼苗长到成熟；倒计时归零后调用 PomodoroService.complete_focus()：写入“完成”专注记录、生成一棵“已成熟”植物、把绑定的“待办”任务推进为“进行中”、检测并解锁成就，随后弹出完成庆祝弹窗与新徽章解锁弹窗，并自动切换到短休息。点击“放弃”或暂停超过 60 秒则调用 abandon_focus()：写入“放弃”记录，并按已投入比例生成一棵“已枯萎”植物。番茄钟核心程序流程如图3.2.2所示。")
IMG("fig_flow_pomodoro.png", "图3.2.2 番茄钟核心程序流程图", width_in=5.4)
P("记录表支持手动补录、编辑和删除。修改记录的状态或类型时，服务层会同步调整对应植物的状态：改为“完成”则植物变为已成熟，改为“放弃”则植物枯萎，改为休息类型则删除对应植物，并重新检测成就。")

H3("3.2.2 专注花园模块设计")
P("专注花园以 FlowLayout 流式布局展示植物卡片墙，卡片内用 QPainter 绘制花盆、茎叶与花朵：向日葵、仙人掌、多肉、玫瑰、竹子、郁金香 6 个品种各有不同的造型，另有“已枯萎”形态（茎秆下垂、花朵凋谢）。工具栏支持按名称 / 品种 / 备注搜索，按状态（已成熟、生长中、已枯萎）和品种筛选，以及“种一棵植物”“编辑”“删除”操作。单击卡片选中，双击可直接编辑；上方显示植物总数与成熟 / 生长中 / 枯萎数量。")

H3("3.2.3 任务绑定模块设计")
P("任务绑定页面以表格展示当前用户的待办任务，包括 ID、任务标题、优先级、状态、预计番茄、已用番茄、创建时间和完成时间。工具栏提供关键词搜索、状态筛选、优先级筛选，以及“新增任务”“编辑”“完成 / 取消完成”“删除”按钮。“已用番茄”由服务层根据绑定到该任务的“完成”专注记录实时统计；把任务标记为已完成时会立刻检测一次成就（例如“任务终结者”需要累计完成 5 个待办任务）。删除任务时，关联的番茄记录会保留，但其 task_id 被置为空。")

H3("3.2.4 统计面板模块设计")
P("统计面板上方为 5 个统计卡片：今日专注、本周专注、本月专注、连续专注（附最长连续天数与打卡天数）和花园植物（附成熟 / 枯萎数量）。中部左侧为近 7 天专注时长柱状图，右侧为近 16 周专注热力图（按每日专注分钟分为 0~4 共 5 个等级，颜色由浅到深，鼠标悬停显示日期与分钟数）。下方为“我的专注目标”表格，支持按备注搜索、按周期（日 / 周 / 月）筛选，以及新增、编辑、删除目标；每行显示目标时长、当前完成、完成率进度条与还差时长。日 / 周 / 月目标分别按今天、本周一至今天、本月 1 号至今天统计。")

H3("3.2.5 成就系统模块设计")
P("成就系统上方显示已解锁徽章数量与解锁进度条，右侧提供按名称 / 描述搜索、状态筛选（全部徽章、已解锁、未解锁）和“重新检测成就”按钮；下方以卡片墙展示每枚徽章的图标、名称、描述、解锁状态与解锁时间。系统预置 10 枚徽章：初芽、小园丁、专注大师、三日不辍、七日之约、番茄收割机、深度专注、早起园丁、夜猫子、任务终结者，覆盖累计番茄数、连续专注天数、单日番茄数、单日专注分钟数、早起 / 夜猫、已完成任务数等条件类型。成就检测与解锁程序流程如图3.2.5所示。")
IMG("fig_flow_achievement.png", "图3.2.5 成就检测与解锁程序流程图", width_in=5.0)

H3("3.2.6 数据管理模块设计")
P("数据管理页面分为三块：顶部显示当前存储方式、连接状态和个人数据量；中部为“我的备份”表格，支持按备份名称 / 内容搜索、按类型（手动 / 自动）筛选，以及新建备份、重命名、恢复、删除；底部提供导出个人数据（JSON）、导出记录（CSV）、导入（合并）、导入（覆盖）、清空我的数据 5 个操作。备份文件保存在 data/backups/ 目录并在备份索引中记录，导出文件保存在 data/exports/。数据备份与导入导出程序流程如图3.2.6所示。")
IMG("fig_flow_data.png", "图3.2.6 数据备份与导入导出程序流程图", width_in=5.8)

H2("3.3 管理端界面详细设计")
H3("3.3.1 管理员登录模块设计")
P("管理员从主页点击“我是管理员”进入管理员登录对话框，输入管理员账号和密码后，由 AuthService.admin_login() 查询 admins 表并校验哈希。校验通过则进入管理后台 AdminWindow，失败则提示“管理员账号或密码错误”。")

H3("3.3.2 管理端主窗口与系统总览设计")
P("管理端主窗口 AdminWindow（1320×850）左侧为导航栏（系统总览、用户管理、任务管理、番茄记录、花园植物、成就管理、数据管理 7 项），右侧为顶部栏与页面容器。系统总览页面顶部为 5 个统计卡片（注册用户、待办任务、番茄记录、花园植物、成就徽章），下方左侧显示最近 8 条番茄记录，右侧显示存储方式、数据库名、连接状态、专注总时长、全库任务数和全库记录数。")

H3("3.3.3 用户与业务数据管理模块设计")
P("用户管理、任务管理、番茄记录管理、花园植物管理和成就管理 5 个页面均继承自通用列表页基类 AdminListPage，具有统一的“标题 + 工具栏 + 表格 + 底部统计”结构，每个页面都提供列表视图、关键词搜索、条件筛选以及新增、编辑、删除操作：")
for t in [
    "（1）用户管理：按用户名 / 昵称搜索；新增用户；编辑用户（修改用户名、昵称，可重置密码）；删除用户（二次确认，级联删除该用户的全部任务、记录、植物、目标和解锁记录）；表格额外显示该用户的任务数、完成番茄数和植物数。",
    "（2）任务管理：按标题 / 描述搜索，按状态、优先级筛选；新增任务时可选择所属用户；编辑时不允许修改所属用户；删除任务时保留关联记录并将其 task_id 置空。",
    "（3）番茄记录管理：按备注 / 任务搜索，按状态、类型筛选；可补录记录、编辑记录、删除记录（删除专注记录会同时删除对应植物）。",
    "（4）花园植物管理：按名称 / 品种 / 备注搜索，按状态、品种筛选；支持新增、编辑、删除植物。",
    "（5）成就管理：按编码 / 名称 / 描述搜索；支持新增、编辑、删除徽章；表格显示解锁条件类型、阈值和当前解锁人数。新增徽章后，用户已有记录会在下次检测时自动判定解锁。",
]:
    P(t)

H3("3.3.4 管理端数据管理模块设计")
P("管理端数据管理页面只显示管理员创建的全库备份（owner=0），支持搜索、按类型筛选、新建全库备份、重命名、恢复和删除；底部“全库操作”提供导出全库（JSON）、导入全库（覆盖）、清空全库业务数据 3 个按钮，恢复、导入与清空操作前都有二次确认。")

H2("3.4 命令行（CLI）详细设计")
P("当运行 python main.py --cli ... 时，main.py 将参数交给 cli.app.run_cli()。CLI 启动时同样调用 create_storage() 创建存储并构造 AppContext，然后通过 argparse 分发子命令。默认使用演示用户 garden / 123456（不存在时自动创建），也可以通过 --user / --password 或环境变量 FG_USER / FG_PASSWORD 指定用户。start 子命令在控制台实时刷新进度条并倒计时，按 Ctrl+C 视为中途放弃；--abandon 可以在 1 秒内模拟放弃，--seconds 用于快速演示。其他子命令与 GUI 调用相同的 Service 方法，因此命令行产生的数据重新打开 GUI 后可以立即看到。")

# =========================================================================== 第四章 编码与实现
H1("第四章  编码与实现")
H2("4.1 实现任务和目标")
P("通过对整个系统的需求分析、概要设计和详细设计，本项目使用 Python 3 与 PyQt6 完成了“专注花园番茄钟”桌面应用以及配套的命令行工具，实现目标如下：")
for t in [
    "（1）用户端：完成主页面、注册登录、番茄钟核心（计时与植物联动）、专注花园、任务绑定、统计面板、成就系统、数据管理 6 个模块，每个模块都支持列表展示、新增、编辑、删除和搜索 / 筛选。",
    "（2）管理端：完成管理员登录、系统总览以及用户、任务、番茄记录、花园植物、成就、数据 6 个管理模块。",
    "（3）数据与存储：以 MySQL 8.0 为主存储，共 8 张表；MySQL 不可用时自动降级为 JSON 文件或内存存储并给出提示；GUI 与 CLI 共用同一套 Service 层。",
    "（4）测试与验证：编写 20 个单元测试，覆盖内存 / JSON / MySQL 存储、自动降级、备份、导入导出、统计、成就和目标；编写离屏 GUI 冒烟测试，验证登录、计时、放弃、分心、休息以及全部用户端和管理端页面的渲染。",
]:
    P(t)
CAPTION("表4.1  开发与运行环境", before=8, after=3)
TABLE(["类别", "配置 / 说明"], [
    ("操作系统", "Windows 11 / Windows 10（64 位）"),
    ("编程语言", "Python 3.13"),
    ("图形界面", "PyQt6（QPainter 自绘控件、QSS 主题）"),
    ("数据库", "MySQL 8.0，PyMySQL 驱动，数据库 focus_garden"),
    ("降级存储", "data/focus_garden.json（JSON 文件）、内存存储"),
    ("命令行", "python main.py --cli <子命令>"),
    ("测试", "unittest 单元测试（20 项）+ 离屏 GUI 冒烟测试"),
], [3.4, 12.0], font_size=10, center_cols=[0])
P("", indent=False, size=6, line=8, after=2)

CAPTION("表4.2  项目目录结构", before=6, after=3)
TABLE(["目录 / 文件", "说明"], [
    ("main.py", "统一入口：无参数启动 GUI，带 --cli 时进入命令行"),
    ("config.py", "路径、MySQL 连接配置、默认时长、主题色等常量"),
    ("requirements.txt", "依赖清单：PyQt6、PyMySQL"),
    ("sql/schema.sql", "完整建表脚本与默认管理员、默认徽章初始化 SQL"),
    ("core/", "defaults.py 默认徽章与品种；utils.py 时间、哈希、格式化工具"),
    ("storage/", "base.py 抽象接口；mysql_storage.py / json_storage.py（含 MemoryStorage）；__init__.py 存储工厂"),
    ("services/", "auth / task / garden / goal / stats / achievement / pomodoro / data / backup 九个服务与 AppContext"),
    ("cli/app.py", "命令行子命令解析与实现"),
    ("gui/", "theme 主题、widgets 自绘控件、dialogs 对话框、main_window 主页、user_window / admin_window 主窗口、admin_pages 管理页、app.py 控制器"),
    ("gui/modules/", "pomodoro_page、garden_page、tasks_page、stats_page、achievements_page、data_page"),
    ("scripts/", "seed_demo.py 演示数据、smoke_gui.py 冒烟测试、capture_screenshots.py 截图、draw_diagrams.py 绘图"),
    ("tests/test_services.py", "20 个 unittest 单元测试用例"),
    ("docs/", "实训报告、界面截图与插图"),
], [4.6, 10.8], font_size=9.5, center_cols=[0])
P("", indent=False, size=6, line=8, after=2)

# ---------------------------------------------------------------- 4.2 主界面
H2("4.2 主界面编码与实现")
H3("4.2.1 主界面的编码与实现")
P("实现目标：通过主界面展示用户端与管理员两个入口以及退出按钮，实现对应界面的跳转，并在底部提示当前存储方式和演示账号。", indent=True)
P("实现代码：统一入口 main.py 根据是否带有 --cli 参数决定进入命令行还是图形界面；主页面 HomeWindow 使用 QPainter 自绘的 HomeBanner 作为背景，放置“我是用户”“我是管理员”“退出”三个按钮，并发出 user_clicked / admin_clicked 信号供控制器打开对应的登录对话框。", indent=True)
CODE(src("main.py", 13, 20))
CODE(src("gui/main_window.py", 34, 72))
P("实现结果：主页面如图4.2.1所示。")
IMG("fig_home.png", "图4.2.1 主页面界面", width_in=5.7)

H3("4.2.2 用户登录与注册的编码与实现")
P("实现目标：用户可以通过同一个对话框完成登录和注册；注册时校验用户名长度（2~20 个字符）、密码长度（至少 6 位）以及两次密码是否一致，并检查用户名是否已被占用；登录成功后把用户信息交给主窗口。", indent=True)
P("实现代码：LoginDialog 使用 QTabWidget 组织“登录”“注册”两页，_do_login() 与 _do_register() 调用 AuthService 完成校验，业务错误统一以弹窗提示。", indent=True)
CODE(src("gui/dialogs.py", 158, 175))
P("实现结果：登录界面如图4.2.2所示，注册界面如图4.2.3所示。")
IMG("fig_login.png", "图4.2.2 用户登录界面", width_in=2.9)
IMG("fig_register.png", "图4.2.3 用户注册界面", width_in=2.9)

H3("4.2.3 管理员登录的编码与实现")
P("实现目标：管理员通过独立的登录对话框进入管理后台，普通用户账号不能登录后台。", indent=True)
P("实现代码：AdminLoginDialog 调用 AuthService.admin_login() 查询 admins 表并校验密码哈希，校验通过后保存管理员信息并关闭对话框。", indent=True)
CODE(src("gui/dialogs.py", 222, 227))
P("实现结果：管理员登录界面如图4.2.4所示。")
IMG("fig_admin_login.png", "图4.2.4 管理员登录界面", width_in=2.9)

# ---------------------------------------------------------------- 4.3 用户端
H2("4.3 用户端编码与实现")
P("用户端由 UserWindow 统一管理 6 个功能模块页面，切换页面时调用对应页面的 refresh() 刷新数据。下面按照模块分别说明其实现目标、核心代码和实现结果。")

H3("4.3.1 番茄钟核心的编码与实现")
P("实现目标：实现 25 / 5 / 15 分钟计时与自定义时长，计时过程中实时更新圆环与植物预览；倒计时结束自动完成并长出一棵成熟植物，点击放弃或暂停超过 60 秒则植物枯萎；完成后把结果写入数据库并触发成就检测。", indent=True)
P("实现代码：", indent=True)
P("（1）计时与分心判定（gui/modules/pomodoro_page.py）：", indent=False)
CODE(src("gui/modules/pomodoro_page.py", 357, 375))
P("（2）完成 / 放弃的业务联动（services/pomodoro_service.py）：", indent=False)
CODE(src("services/pomodoro_service.py", 54, 110))
P("（3）计时结束后的界面处理（gui/modules/pomodoro_page.py）：_finish() 根据完成或放弃调用不同的服务方法，弹出庆祝弹窗、成就解锁弹窗或枯萎提示，并自动切换模式。", indent=True)
CODE(src("gui/modules/pomodoro_page.py", 392, 446))
P("实现结果：番茄钟准备状态界面如图4.3.1所示，专注进行中界面（圆环进度、剩余时间 15:30 与生长中的植物预览）如图4.3.2所示；专注完成后弹出的庆祝弹窗如图4.3.3所示，解锁新徽章时的弹窗如图4.3.4所示。")
IMG("fig_pomodoro.png", "图4.3.1 番茄钟界面（准备状态）", width_in=6.15)
IMG("fig_pomodoro_running.png", "图4.3.2 番茄钟专注进行中界面", width_in=6.15)
IMG("fig_celebration.png", "图4.3.3 专注完成庆祝弹窗", width_in=2.5)
IMG("fig_unlocked.png", "图4.3.4 成就解锁弹窗", width_in=2.7)

H3("4.3.2 专注花园的编码与实现")
P("实现目标：以卡片墙的形式展示用户的全部植物，支持按名称 / 品种 / 备注搜索、按状态和品种筛选，并支持新增、编辑、删除植物。", indent=True)
P("实现代码：GardenPage.refresh() 根据搜索框与筛选条件调用 GardenService.list_plants()，为每棵植物创建 PlantCard 并加入 FlowLayout；on_add()、on_edit()、on_delete() 分别调用服务层的增删改方法，操作完成后刷新卡片与统计信息。", indent=True)
CODE(src("gui/modules/garden_page.py", 76, 124))
P("实现结果：专注花园界面如图4.3.5所示（演示数据共 55 棵植物，包含成熟与枯萎状态）。")
IMG("fig_garden.png", "图4.3.5 专注花园界面", width_in=6.15)

H3("4.3.3 任务绑定的编码与实现")
P("实现目标：管理当前用户的待办任务，支持搜索、状态筛选、优先级筛选以及新增、编辑、完成 / 取消完成、删除，并显示每个任务已经投入的番茄数。", indent=True)
P("实现代码：TasksPage.refresh() 调用 TaskService.list_tasks() 并填充表格，表格中的“已用番茄”由服务层按完成专注记录统计得到；on_add() 等操作通过 TaskDialog 收集表单数据。", indent=True)
CODE(src("gui/modules/tasks_page.py", 83, 124))
P("实现结果：任务绑定界面如图4.3.6所示，新增任务对话框如图4.3.7所示。")
IMG("fig_tasks.png", "图4.3.6 任务绑定界面", width_in=6.15)
IMG("fig_task_dialog.png", "图4.3.7 新增任务对话框", width_in=2.9)

H3("4.3.4 统计面板的编码与实现")
P("实现目标：统计今日 / 本周 / 本月专注时长与番茄数、连续打卡天数，绘制近 7 天柱状图与近 16 周热力图，并提供专注目标的新增、编辑、删除、搜索和周期筛选。", indent=True)
P("实现代码：StatsPage.refresh() 调用 StatsService.summary()、daily_bars()、heatmap() 获取统计数据并交给自绘控件显示；连续天数由 StatsService.calc_streak() 从今天（今天没有记录则从昨天）开始向前统计。", indent=True)
CODE(src("gui/modules/stats_page.py", 138, 148))
CODE(src("services/stats_service.py", 29, 42))
P("实现结果：统计面板界面如图4.3.8所示。")
IMG("fig_stats.png", "图4.3.8 统计面板界面", width_in=6.15)

H3("4.3.5 成就系统的编码与实现")
P("实现目标：展示全部徽章及解锁状态，支持搜索、状态筛选和手动重新检测；在完成专注、修改记录、完成任务等时机自动检测并解锁满足条件的徽章。", indent=True)
P("实现代码：AchievementsPage 根据 list_for_user() 返回的徽章列表生成 BadgeCard；AchievementService.check_and_unlock() 汇总累计番茄数、连续天数等指标后逐枚比对阈值，满足条件且尚未解锁的徽章写入 user_achievements 表并返回给界面弹窗展示。", indent=True)
CODE(src("gui/modules/achievements_page.py", 68, 99))
CODE(src("services/achievement_service.py", 71, 86))
P("实现结果：成就系统界面如图4.3.9所示（演示用户已解锁 8 / 10 枚徽章）。")
IMG("fig_achievements.png", "图4.3.9 成就系统界面", width_in=6.15)

H3("4.3.6 数据管理的编码与实现")
P("实现目标：查看当前存储方式和数据量；对个人备份进行新建、重命名、恢复、删除、搜索和类型筛选；支持导出个人数据 JSON、导出记录 CSV、合并 / 覆盖导入以及清空个人数据。", indent=True)
P("实现代码：DataPage 的备份操作调用 BackupService，导入导出调用 DataService；所有删除、恢复、覆盖导入和清空操作都先弹出确认框。", indent=True)
CODE(src("gui/modules/data_page.py", 160, 212))
CODE(src("gui/modules/data_page.py", 240, 253))
P("实现结果：数据管理界面如图4.3.10所示。")
IMG("fig_data.png", "图4.3.10 数据管理界面", width_in=6.15)

H3("4.3.7 命令行模式的编码与实现")
P("实现目标：提供与 GUI 共用 Service 层的控制台入口，支持开始专注（含倒计时进度条、Ctrl+C 中途放弃、--abandon 模拟放弃）、查看统计以及各模块的增删改查。", indent=True)
P("实现代码：cli/app.py 的 cmd_start() 每秒计算剩余时间并刷新字符进度条，倒计时结束后调用 PomodoroService.complete_focus() 并打印长出的植物和新解锁的成就；按 Ctrl+C 则调用 abandon_focus()。", indent=True)
CODE(src("cli/app.py", 56, 106))
P("实现结果：执行 python main.py --cli stats 的输出如图4.3.11所示，可以看到存储方式、今日 / 本周 / 本月 / 累计专注时长、连续天数、近 7 天柱状图和专注目标完成情况。")
IMG("fig_cli.png", "图4.3.11 命令行模式运行效果（python main.py --cli stats）", width_in=5.7)

# ---------------------------------------------------------------- 4.4 管理端
H2("4.4 管理端编码与实现")
P("管理端由 AdminWindow 统一管理 7 个页面，页面之间通过左侧导航栏切换。用户、任务、番茄记录、花园植物、成就 5 个管理页面共用通用列表页基类 AdminListPage，数据管理页面复用 BackupService / DataService 的全库接口。")

H3("4.4.1 管理端主窗口与系统总览的编码与实现")
P("实现目标：管理员登录后进入后台主窗口，左侧导航栏切换 7 个管理页面；系统总览展示全库统计卡片、最近 8 条番茄记录以及存储与数据库的运行状态。", indent=True)
P("实现代码：AdminWindow 用 ADMIN_NAV 列表定义导航项，创建 7 个页面放入 QStackedWidget，switch_page() 负责切换页面并刷新数据。", indent=True)
CODE(src("gui/admin_window.py", 12, 20))
CODE(src("gui/admin_window.py", 108, 124))
P("实现结果：管理端系统总览界面如图4.4.1所示。")
IMG("fig_admin_overview.png", "图4.4.1 管理端系统总览界面", width_in=6.15)

H3("4.4.2 用户管理的编码与实现")
P("实现目标：管理员可以查看全部注册用户及其任务数、完成番茄数、植物数，支持按用户名 / 昵称搜索、新增用户、编辑用户（昵称、重置密码）和删除用户。", indent=True)
P("实现代码：AdminListPage 提供工具栏构建方法 add_toolbar_button()；UsersAdminPage 在 refresh() 中调用 AuthService.list_users() 填充表格，新增、编辑、删除分别调用 admin_add_user()、admin_update_user()、admin_delete_user()。", indent=True)
CODE(src("gui/admin_pages.py", 21, 54))
CODE(src("gui/admin_pages.py", 190, 213))
CODE(src("gui/admin_pages.py", 236, 249))
P("实现结果：用户管理界面如图4.4.2所示。")
IMG("fig_admin_users.png", "图4.4.2 用户管理界面", width_in=6.15)

H3("4.4.3 任务管理的编码与实现")
P("实现目标：管理员可以查看和管理所有用户的待办任务，支持关键词搜索、状态和优先级筛选，以及新增、编辑、删除任务。", indent=True)
P("实现代码：TasksAdminPage.refresh() 调用 storage.list_tasks() 查询全库任务，并通过 Counter 统计每个任务已完成的专注次数作为“已用番茄”；新增任务时使用 AdminTaskDialog 选择所属用户。", indent=True)
CODE(src("gui/admin_pages.py", 307, 340))
P("实现结果：任务管理界面如图4.4.3所示。")
IMG("fig_admin_tasks.png", "图4.4.3 任务管理界面", width_in=6.15)

H3("4.4.4 番茄记录管理的编码与实现")
P("实现目标：管理员可以查看所有用户的专注 / 休息记录，支持关键词搜索、状态和类型筛选，并可补录、修改或删除记录。", indent=True)
P("实现代码：RecordsAdminPage.refresh() 调用 storage.list_records() 查询全库记录并显示用户名与绑定任务；新增和编辑使用 AdminRecordDialog（可选择所属用户及其任务），删除专注记录时会同步删除对应植物。", indent=True)
CODE(src("gui/admin_pages.py", 452, 470))
P("实现结果：番茄记录管理界面如图4.4.4所示。")
IMG("fig_admin_records.png", "图4.4.4 番茄记录管理界面", width_in=6.15)

H3("4.4.5 花园植物管理的编码与实现")
P("实现目标：管理员可以查看并维护所有用户花园中的植物，支持按名称搜索、按状态和品种筛选，以及新增、编辑、删除植物。", indent=True)
P("实现代码：PlantsAdminPage.refresh() 调用 storage.list_plants() 查询全库植物并补充所属用户名；新增和编辑使用 AdminPlantDialog 选择所属用户。", indent=True)
CODE(src("gui/admin_pages.py", 586, 603))
P("实现结果：花园植物管理界面如图4.4.5所示。")
IMG("fig_admin_plants.png", "图4.4.5 花园植物管理界面", width_in=6.15)

H3("4.4.6 成就管理的编码与实现")
P("实现目标：管理员可以维护徽章定义（编码、图标、名称、描述、条件类型、阈值），支持搜索、新增、编辑、删除，并查看每枚徽章当前的解锁人数。", indent=True)
P("实现代码：AchievementsAdminPage.refresh() 调用 AchievementService.list_all() 获取徽章及解锁人数；新增、编辑、删除分别调用 add_achievement()、update_achievement()、delete_achievement()，服务层会校验编码格式、编码唯一性和阈值范围。", indent=True)
CODE(src("gui/admin_pages.py", 689, 702))
CODE(src("services/achievement_service.py", 101, 126))
P("实现结果：成就管理界面如图4.4.6所示，新增 / 编辑徽章对话框如图4.4.7所示。")
IMG("fig_admin_achievements.png", "图4.4.6 成就管理界面", width_in=6.15)
IMG("fig_achievement_dialog.png", "图4.4.7 新增 / 编辑徽章对话框", width_in=3.0)

H3("4.4.7 管理端数据管理的编码与实现")
P("实现目标：管理员可以对全库数据进行备份与恢复、导出全库 JSON、导入全库（覆盖）以及清空全库业务数据，所有备份操作都支持搜索、类型筛选和二次确认。", indent=True)
P("实现代码：AdminDataPage 继承 AdminListPage，使用 owner=0 区分管理员创建的全库备份：恢复前先弹出确认框，确认后调用 BackupService.restore_backup() 并刷新备份列表与统计；导出全库调用 DataService.export_to_file(path, user_id=None) 把全部表写入一个 JSON 文件；导入全库与清空全库同样先二次确认再调用对应服务。", indent=True)
CODE(src("gui/admin_pages.py", 861, 874))
CODE(src("gui/admin_pages.py", 889, 913))
P("实现结果：管理端数据管理界面如图4.4.8所示。")
IMG("fig_admin_data.png", "图4.4.8 管理端数据管理界面", width_in=6.15)

# ---------------------------------------------------------------- 4.5 数据库展示
H2("4.5 数据库展示")
P("系统使用 PyMySQL 连接本地 MySQL 8.0，MySQLStorage 在初始化时先连接 MySQL 服务并自动创建 focus_garden 数据库（若不存在），再依次创建 8 张表，并把行中的 datetime 统一转换成字符串，保证与 JSON 存储返回格式一致。数据库连接配置集中在 config.py 中，也可以通过环境变量 FG_DB_HOST、FG_DB_PORT、FG_DB_USER、FG_DB_PASSWORD、FG_DB_NAME 覆盖。", indent=True)
CODE(src("config.py", 13, 20))
P("为了验证系统的实际运行效果，项目提供了 scripts/seed_demo.py 演示数据脚本：重置 focus_garden 数据库后生成演示用户 garden / 123456（昵称“小园丁”）、9 个待办任务、58 条番茄记录（52 条完成专注、3 条放弃、3 条休息）、55 棵植物（52 棵成熟、3 棵枯萎）、3 个专注目标、8 / 10 枚已解锁徽章以及 3 个备份。数据库中 8 张表的记录数以及 pomodoro_records 表的部分数据如图4.5.1所示。", indent=True)
IMG("fig_database.png", "图4.5.1 focus_garden 数据库表与 pomodoro_records 表数据展示", width_in=6.15)

# =========================================================================== 第五章 总结
H1("第五章  总结")
H2("5.1 开发背景")
P("在学习和备考过程中，很多同学会使用番茄工作法来安排复习节奏，但普通的倒计时软件功能单一，坚持下来往往缺少正向反馈。本项目利用 Python 与 PyQt6 开发了一个把“专注计时”和“养成花园”结合起来的桌面应用：每完成一次 25 分钟专注就种下一棵植物，中途放弃或分心超过 60 秒植物就会枯萎，同时用统计图表、专注目标和成就徽章把每一次坚持都记录下来。项目使用 MySQL 保存数据，并考虑到演示或换电脑时数据库可能不可用的情况，加入了自动降级到 JSON 文件 / 内存存储的机制；此外还提供了与界面共用业务层的命令行入口。")
H2("5.2 功能与特点")
P("专注花园番茄钟分为用户端、管理端和命令行三个入口。用户端包括番茄钟核心、专注花园、任务绑定、统计面板、成就系统和数据管理 6 个模块，每个模块都有列表视图以及新增、编辑、删除和搜索 / 筛选功能；管理端包括系统总览、用户管理、任务管理、番茄记录管理、花园植物管理、成就管理和数据管理 7 个页面，管理员可以对全库数据进行维护。")
P("本系统的主要特点有：")
for t in [
    "（1）业务联动：完成专注自动长出成熟植物并推进任务状态，放弃或暂停超时则生成枯萎植物，修改记录状态时植物状态同步变化；专注完成后自动检测并解锁成就。",
    "（2）自绘界面：倒计时圆环、6 个品种的植物、首页花园横幅、近 7 天柱状图和 16 周热力图均使用 QPainter 手绘，界面风格统一、不依赖外部图片资源。",
    "（3）三层架构与存储降级：界面层、Service 业务层、Storage 存储层分离，GUI 与 CLI 共用同一套服务；MySQL 连接失败时自动降级为 JSON 或内存存储并在界面提示。",
    "（4）数据可迁移：支持个人数据与全库数据的 JSON 导出 / 导入（合并或覆盖）、番茄记录 CSV 导出，以及按用户和全库的备份、恢复、重命名与删除。",
    "（5）测试与可复现：20 个 unittest 用例覆盖三种存储与主要服务，离屏 GUI 冒烟测试覆盖主要交互流程，演示数据脚本与截图脚本可一键复现报告中的数据与图片。",
]:
    P(t)
H2("5.3 不足与改进")
for t in [
    "（1）当前番茄钟只能在程序打开时前台计时，关闭程序后无法继续；后续可以把本轮开始时间与剩余秒数保存到数据库，实现重新打开后继续计时，或增加系统托盘与桌面通知。",
    "（2）多个用户同时使用时，统计和徽章检测都是实时查询数据库计算得到的，数据量较大时可能变慢；后续可以为常用统计增加缓存或按天汇总表，并在高频查询字段上进一步优化索引。",
    "（3）界面目前使用系统默认字体渲染表情图标，在部分没有彩色 emoji 字体的电脑上图标会显示为黑白或方块；后续可以把图标换成内置的矢量绘制或图片资源。",
    "（4）备份目前保存为 JSON 文件加上索引表，恢复时逐条写入；后续可以增加自动定时备份（例如每天首次登录时自动生成一份），并提供导出为 SQL 脚本的功能。",
    "（5）目前仅支持本地单机使用，后续可以增加云端同步、好友花园互访与排行榜等社交功能，让坚持专注更有动力。",
]:
    P(t)

# 打开文档时自动更新域（目录、页码）
settings = doc.settings.element
update = settings.find(qn("w:updateFields"))
if update is None:
    update = OxmlElement("w:updateFields")
    settings.append(update)
update.set(qn("w:val"), "true")

doc.save(str(OUT_DOCX))
print("报告已生成：", OUT_DOCX)
print("段落数：", len(doc.paragraphs), " 表格数：", len(doc.tables), " 图片数：", len(doc.inline_shapes))