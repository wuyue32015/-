from __future__ import annotations

import importlib.util
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont


PROJECT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_PATH = PROJECT_DIR / "本科毕业设计论文_完整修改版.docx"
FLOWCHART_PATH = PROJECT_DIR / "paper_tools" / "system_flowchart.png"
SKILL_DIR = Path(
    "/Users/zhangwenbo/.codex/plugins/cache/openai-primary-runtime/documents/26.505.10851/skills/documents"
)


def load_table_helper():
    helper_path = SKILL_DIR / "scripts" / "table_geometry.py"
    spec = importlib.util.spec_from_file_location("table_geometry", helper_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


table_geometry = load_table_helper()


def set_run_font(run, east_asia: str = "宋体", western: str = "Times New Roman", size: Pt | None = None, bold: bool = False):
    run.font.name = western
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia)
    run._element.rPr.rFonts.set(qn("w:ascii"), western)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), western)
    if size is not None:
        run.font.size = size
    run.font.bold = bold


def set_paragraph_format(paragraph, line_spacing=1.5, before=0, after=0, first_line_chars=2):
    fmt = paragraph.paragraph_format
    fmt.line_spacing = line_spacing
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    if first_line_chars is None:
        fmt.first_line_indent = None
    else:
        fmt.first_line_indent = Pt(24)


def style_body(paragraph, text: str):
    run = paragraph.add_run(text)
    set_run_font(run, size=Pt(12))
    set_paragraph_format(paragraph, line_spacing=1.5, before=0, after=0, first_line_chars=2)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def style_heading(paragraph, text: str, level: int):
    run = paragraph.add_run(text)
    sizes = {1: 16, 2: 14, 3: 12}
    set_run_font(run, size=Pt(sizes[level]), bold=True)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(12 if level == 1 else 8)
    fmt.space_after = Pt(6 if level == 1 else 4)
    fmt.line_spacing = 1.2


def style_list(paragraph, text: str):
    run = paragraph.add_run(text)
    set_run_font(run, size=Pt(12))
    fmt = paragraph.paragraph_format
    fmt.left_indent = Cm(0.74)
    fmt.first_line_indent = Cm(-0.74)
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(6)
    fmt.line_spacing = 1.5


def add_page_field(paragraph):
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    r1 = paragraph.add_run()._r
    r1.append(fld_begin)
    r2 = paragraph.add_run()._r
    r2.append(instr)
    r3 = paragraph.add_run("1")._r
    r3.append(fld_sep)
    r4 = paragraph.add_run()._r
    r4.append(fld_end)


def add_toc_field(paragraph):
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = r' TOC \o "1-3" \h \z \u '
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    paragraph.add_run()._r.append(fld_begin)
    paragraph.add_run()._r.append(instr)
    paragraph.add_run("请在 Word 中右键更新目录")._r.append(fld_sep)
    paragraph.add_run()._r.append(fld_end)


def configure_document(doc: Document):
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(2.6)
    section.header_distance = Cm(1.5)
    section.footer_distance = Cm(1.5)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(12)

    title_style = styles["Title"]
    title_style.font.name = "Times New Roman"
    title_style._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
    title_style.font.size = Pt(22)
    title_style.font.bold = True

    for heading_name, size in [("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)]:
        style = styles[heading_name]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        style.font.size = Pt(size)
        style.font.bold = True

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = header.add_run("本科毕业设计论文")
    set_run_font(run, east_asia="黑体", size=Pt(9))
    run.font.color.rgb = RGBColor(100, 100, 100)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = footer.add_run("第 ")
    set_run_font(run, size=Pt(9))
    add_page_field(footer)
    run = footer.add_run(" 页")
    set_run_font(run, size=Pt(9))


def add_cover(doc: Document):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(30)
    p.paragraph_format.space_after = Pt(18)
    run = p.add_run("本科毕业设计论文")
    set_run_font(run, east_asia="黑体", size=Pt(24), bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("基于改进CNN和OpenCV的行人轨迹实时预测系统的设计与实现")
    set_run_font(run, east_asia="黑体", size=Pt(20), bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(24)
    run = p.add_run("完整修改版")
    set_run_font(run, east_asia="楷体", western="Times New Roman", size=Pt(16))

    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    note.paragraph_format.space_after = Pt(18)
    run = note.add_run(
        "说明：院系、姓名、学号、指导教师等信息可在正式提交前按学校模板替换。"
    )
    set_run_font(run, east_asia="楷体", size=Pt(11))
    run.font.color.rgb = RGBColor(90, 90, 90)

    table = doc.add_table(rows=5, cols=2)
    table.style = "Table Grid"
    table.rows[0].cells[0].text = "课题名称"
    table.rows[0].cells[1].text = "基于改进CNN和OpenCV的行人轨迹实时预测系统"
    table.rows[1].cells[0].text = "学生姓名"
    table.rows[1].cells[1].text = "待补充"
    table.rows[2].cells[0].text = "专业班级"
    table.rows[2].cells[1].text = "待补充"
    table.rows[3].cells[0].text = "指导教师"
    table.rows[3].cells[1].text = "待补充"
    table.rows[4].cells[0].text = "完成时间"
    table.rows[4].cells[1].text = str(date.today())
    widths = table_geometry.exact_column_widths([1800, 7560], total_width_dxa=9360)
    table_geometry.apply_table_geometry(table, widths, table_width_dxa=sum(widths))
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
                for run in p.runs:
                    set_run_font(run, size=Pt(11))

    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def add_toc(doc: Document):
    add_section_title(doc, "目  录")
    p = doc.add_paragraph()
    add_toc_field(p)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def add_section_title(doc: Document, title: str):
    p = doc.add_paragraph(style="Heading 1")
    style_heading(p, title, 1)


def add_subtitle(doc: Document, title: str, level: int = 2):
    p = doc.add_paragraph(style=f"Heading {level}")
    style_heading(p, title, level)


def add_body(doc: Document, text: str):
    p = doc.add_paragraph()
    style_body(p, text)


def add_bullets(doc: Document, items: list[str]):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        style_list(p, item)


def _load_font(size: int, bold: bool = False):
    font_candidates = [
        "/System/Library/Fonts/STHeiti Medium.ttc" if bold else "/System/Library/Fonts/STHeiti Light.ttc",
        "/System/Library/Fonts/Supplemental/Songti SC.ttc",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    ]
    for font_path in font_candidates:
        if Path(font_path).exists():
            return ImageFont.truetype(font_path, size=size)
    return ImageFont.load_default()


def _wrap_text_to_width(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> str:
    lines = []
    current = ""
    for char in text:
        candidate = current + char
        bbox = draw.textbbox((0, 0), candidate, font=font)
        if bbox[2] - bbox[0] <= max_width or not current:
            current = candidate
        else:
            lines.append(current)
            current = char
    if current:
        lines.append(current)
    return "\n".join(lines)


def create_system_flowchart_image(output_path: Path):
    width, height = 1500, 2100
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)

    title_font = _load_font(42, bold=True)
    box_title_font = _load_font(24, bold=True)
    box_body_font = _load_font(20, bold=False)

    draw.text((width // 2, 60), "图4-1 系统实际执行流程图", font=title_font, fill=(0, 0, 0), anchor="ma")

    boxes = [
        ((300, 150, 1200, 260), "视频帧输入", "读取视频流, 判断是否读帧成功, 再统一缩放到 960x540"),
        ((300, 320, 1200, 490), "YOLO 行人检测", "letterbox 到 640x640, BGR 转 RGB, 张量化, 前向推理, NMS, 只保留 person"),
        ((300, 550, 1200, 760), "DeepSORT 多目标跟踪", "检测框转为中心点加宽高格式, 裁剪行人区域提取 ReID 特征, 卡尔曼预测, 匈牙利匹配, 输出稳定 track id"),
        ((300, 820, 1200, 980), "轨迹记录", "以 track id 为索引保存目标中心点, 持续维护每个目标的历史轨迹"),
        ((300, 1040, 1200, 1250), "短时轨迹外推", "累计约 50 帧后计算首尾位移 delta_x 和 delta_y, 对纵向位移做经验放大, 将位移整体叠加到历史点"),
        ((300, 1310, 1200, 1470), "结果可视化", "绘制历史轨迹点, 绘制最新观测点叉号, 绘制绿色预测点"),
        ((300, 1530, 1200, 1640), "循环处理下一帧", "若视频未结束则继续执行, 否则释放资源并退出"),
    ]

    for left, top, right, bottom in [b[0] for b in boxes]:
        draw.rounded_rectangle((left, top, right, bottom), radius=20, outline=(30, 30, 30), width=4, fill=(248, 250, 252))

    for rect, title, body in boxes:
        left, top, right, bottom = rect
        center_x = (left + right) // 2
        draw.text((center_x, top + 28), title, font=box_title_font, fill=(0, 0, 0), anchor="ma")
        wrapped_body = _wrap_text_to_width(draw, body, box_body_font, right - left - 56)
        draw.multiline_text((left + 28, top + 76), wrapped_body, font=box_body_font, fill=(40, 40, 40), spacing=8)

    arrow_x = width // 2
    for index in range(len(boxes) - 1):
        _left1, _top1, _right1, bottom1 = boxes[index][0]
        _left2, top2, _right2, _bottom2 = boxes[index + 1][0]
        start_y = bottom1 + 10
        end_y = top2 - 10
        draw.line((arrow_x, start_y, arrow_x, end_y), fill=(0, 0, 0), width=4)
        draw.polygon(
            [
                (arrow_x, end_y),
                (arrow_x - 12, end_y - 18),
                (arrow_x + 12, end_y - 18),
            ],
            fill=(0, 0, 0),
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)


def add_figure_caption(doc: Document, text: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    set_run_font(run, size=Pt(10.5))
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.2


def add_system_flowchart(doc: Document):
    create_system_flowchart_image(FLOWCHART_PATH)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run()
    run.add_picture(str(FLOWCHART_PATH), width=Cm(14.6))
    add_figure_caption(doc, "图4-1 系统实际执行流程图")


def add_summary_table(doc: Document):
    add_subtitle(doc, "3.4 系统模块划分", 2)
    table = doc.add_table(rows=5, cols=3)
    table.style = "Table Grid"
    rows = [
        ("模块名称", "主要功能", "对应文件"),
        ("界面交互模块", "完成登录、视频选择、结果展示以及线程管理", "ui.py"),
        ("目标检测模块", "对输入视频帧进行行人检测，输出目标框与置信度", "detector_CPU.py"),
        ("目标跟踪模块", "对连续帧中的同一行人进行身份关联和轨迹维护", "tracker.py"),
        ("算法资源模块", "提供YOLO推理、DeepSORT跟踪及模型权重支持", "models/、utils/、deep_sort/、weights/"),
    ]
    for r, values in enumerate(rows):
        for c, value in enumerate(values):
            table.rows[r].cells[c].text = value
    widths = table_geometry.exact_column_widths([1800, 4500, 3060], total_width_dxa=9360)
    table_geometry.apply_table_geometry(table, widths, table_width_dxa=sum(widths))
    for row_index, row in enumerate(table.rows):
        for cell in row.cells:
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if row_index == 0 else WD_ALIGN_PARAGRAPH.LEFT
                for run in p.runs:
                    set_run_font(run, size=Pt(10.5), bold=(row_index == 0))


def add_test_table(doc: Document):
    add_subtitle(doc, "5.2 功能测试结果", 2)
    table = doc.add_table(rows=6, cols=4)
    table.style = "Table Grid"
    rows = [
        ("测试项目", "测试内容", "结果", "说明"),
        ("登录功能", "输入已注册账号与密码后进入主界面", "通过", "账号文件可正常读取"),
        ("视频导入", "选择mp4、mov等视频文件进行预览", "通过", "mp4稳定性优于avi"),
        ("行人检测", "视频帧中识别出行人目标框", "通过", "对中近距离目标识别效果较好"),
        ("多目标跟踪", "为不同行人分配稳定ID并维持轨迹", "基本通过", "遮挡严重时可能出现ID切换"),
        ("轨迹预测显示", "根据历史轨迹外推未来位置并显示预测点", "通过", "短时预测较直观"),
    ]
    for r, values in enumerate(rows):
        for c, value in enumerate(values):
            table.rows[r].cells[c].text = value
    widths = table_geometry.exact_column_widths([1700, 3400, 1100, 3160], total_width_dxa=9360)
    table_geometry.apply_table_geometry(table, widths, table_width_dxa=sum(widths))
    for row_index, row in enumerate(table.rows):
        for col_index, cell in enumerate(row.cells):
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                if row_index == 0:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                elif col_index == 2:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                else:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                for run in p.runs:
                    set_run_font(run, size=Pt(10.5), bold=(row_index == 0))


def add_algorithm_steps_table(doc: Document):
    table = doc.add_table(rows=7, cols=4)
    table.style = "Table Grid"
    rows = [
        ("阶段", "输入", "核心处理", "输出"),
        ("视频预处理", "原始视频帧", "读取帧、缩放到 960x540、统一坐标尺度", "标准化显示帧"),
        ("行人检测", "标准化视频帧", "letterbox、张量化、YOLO 前向推理、NMS、person 类筛选", "行人检测框与置信度"),
        ("目标跟踪", "检测框、置信度、当前帧", "ReID 特征提取、卡尔曼预测、余弦距离与 IoU 匹配", "带 track id 的行人框"),
        ("轨迹维护", "track id 与跟踪框", "按 ID 保存中心点序列，维护 pointlist 与 pointcopy", "目标历史轨迹"),
        ("轨迹预测", "约 50 帧历史中心点", "计算首尾位移并对纵向位移做经验修正，整体平移历史轨迹", "短时预测点"),
        ("结果绘制", "历史点与预测点", "绘制历史圆点、最新位置叉号、绿色预测点", "可视化输出帧"),
    ]
    for r, values in enumerate(rows):
        for c, value in enumerate(values):
            table.rows[r].cells[c].text = value
    widths = table_geometry.exact_column_widths([1450, 2050, 4100, 1760], total_width_dxa=9360)
    table_geometry.apply_table_geometry(table, widths, table_width_dxa=sum(widths))
    for row_index, row in enumerate(table.rows):
        for col_index, cell in enumerate(row.cells):
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if row_index == 0 or col_index == 0 else WD_ALIGN_PARAGRAPH.LEFT
                for run in p.runs:
                    set_run_font(run, size=Pt(9.5), bold=(row_index == 0))
    add_figure_caption(doc, "表4-1 核心算法处理步骤")


def build_document():
    doc = Document()
    configure_document(doc)
    add_cover(doc)

    add_section_title(doc, "摘  要")
    add_body(
        doc,
        "随着视频监控设备在校园、商场、交通路口和公共广场中的广泛部署，如何从连续视频中快速识别行人、稳定跟踪目标并进一步分析其运动趋势，已经成为计算机视觉领域中的一个实际问题。传统人工盯着监控画面的方法不仅效率低，而且容易出现漏看、看错和响应不及时等情况。基于这一背景，本文结合现有工程项目，设计并实现了一套行人轨迹实时预测系统，用于对视频中的行人进行检测、跟踪和短时轨迹预测显示。"
    )
    add_body(
        doc,
        "本系统在实现层面主要采用 PyQt5 构建桌面交互界面，利用 OpenCV 负责视频读取与图像处理，使用 YOLO 模型完成行人目标检测，并结合 DeepSORT 多目标跟踪算法为同一行人分配稳定身份编号。在获得连续帧中的目标身份后，系统以跟踪编号为索引记录目标中心点序列，并依据历史位移趋势进行短时轨迹外推。该技术路线将目标检测、目标跟踪和轨迹可视化预测组织为一个连续流程，能够较直观地展示视频中行人的运动趋势。"
    )
    add_body(
        doc,
        "从实际运行情况来看，该系统能够完成视频文件选择、检测结果展示、目标跟踪、轨迹绘制和预测点显示等基本功能，具有一定的可视化效果和工程应用价值。本文还对系统结构、关键代码实现、功能测试结果以及存在的问题进行了分析。研究结果表明，采用“目标检测 + 多目标跟踪 + 轨迹外推”的技术路线，可以较好地满足本科毕设项目对功能完整性、实现难度和演示效果的综合要求。"
    )
    add_body(
        doc,
        "需要说明的是，项目名称中沿用了“改进CNN”的表述，而在当前运行版代码中，核心实现更接近于基于 YOLO 检测网络与 DeepSORT 跟踪算法的组合式方案。因此，本文在写作过程中既尊重课题命名，也如实说明了工程实现路线，以保证论文内容与项目代码保持一致。"
    )
    add_body(doc, "关键词：行人轨迹预测；OpenCV；YOLO；DeepSORT；PyQt5；计算机视觉")

    add_section_title(doc, "Abstract")
    add_body(
        doc,
        "With the rapid deployment of video surveillance devices in campuses, commercial areas and public spaces, pedestrian detection and trajectory analysis have become important tasks in computer vision applications. Manual observation of surveillance video is time-consuming and highly dependent on human attention, which makes it unsuitable for long-term and real-time analysis. To address this issue, this thesis designs and implements a real-time pedestrian trajectory prediction system based on an existing engineering project."
    )
    add_body(
        doc,
        "The system uses PyQt5 to build the desktop interface, OpenCV for video processing, a YOLO-based detector for pedestrian recognition, and the DeepSORT algorithm for multi-object tracking. After target identities are maintained across frames, the system records the historical center points of each pedestrian and performs short-term trajectory extrapolation according to displacement trends. The final result is displayed in a visual manner on the interface, including pedestrian bounding boxes, tracking traces and predicted points."
    )
    add_body(
        doc,
        "Experimental usage shows that the system can complete the tasks of video loading, pedestrian detection, target tracking and trajectory visualization with acceptable stability. The work in this thesis focuses on system design, key implementation details, testing results and limitations. The project demonstrates that the combined technical route of detection, tracking and trajectory prediction can provide a practical and intuitive solution for undergraduate graduation design."
    )
    add_body(doc, "Key words: pedestrian trajectory prediction; OpenCV; YOLO; DeepSORT; PyQt5; computer vision")
    add_toc(doc)

    add_section_title(doc, "1 绪论")
    add_subtitle(doc, "1.1 课题背景与研究意义", 2)
    add_body(
        doc,
        "近几年，智慧校园、智慧交通和智慧安防的概念越来越常见，视频数据也因此越积越多。对于管理者来说，真正有价值的不只是“拍下来”，而是能不能从视频里把人和行为信息提取出来。行人轨迹预测正是在这种需求下被关注起来的。它不仅可以用于事后分析，也可以用于提前预警，例如判断某一区域是否会发生拥挤、某个目标是否存在异常移动趋势，或者某条通道的人流走向是否发生变化。"
    )
    add_body(
        doc,
        "从技术角度看，行人轨迹预测并不是一个单一动作，它通常涉及目标检测、目标跟踪、轨迹建模和结果展示等多个环节。其中，只要前面某一环节误差较大，后面的预测结果就会受到影响。因此，一个能够稳定运行的工程系统，往往比单独讨论某个算法指标更有实际意义。对于本科阶段的毕业设计而言，做出一套可运行、可演示、逻辑完整的系统，本身就具有较强的实践训练价值。"
    )
    add_subtitle(doc, "1.2 文献综述", 2)
    add_subtitle(doc, "1.2.1 目标检测研究现状", 3)
    add_body(
        doc,
        "目标检测是计算机视觉领域中的基础任务，其目标是在图像或视频帧中确定目标类别并给出对应位置。早期目标检测方法主要依赖人工设计特征，例如 HOG、SIFT 等，再结合支持向量机或级联分类器完成识别。这类方法在特定场景中具有一定效果，但对光照变化、遮挡、尺度变化和复杂背景的适应能力有限。随着深度学习技术的发展，基于卷积神经网络的目标检测方法逐渐成为主流，典型方法包括 R-CNN 系列、SSD 以及 YOLO 系列[5-8]。"
    )
    add_body(
        doc,
        "YOLO 系列算法将目标检测统一建模为从整幅图像到边界框与类别概率的端到端回归问题，不需要像两阶段检测算法那样显式生成候选区域，因此具有较好的实时性[1]。相关综述研究表明，YOLO 系列算法在网络结构、特征融合、损失函数和轻量化部署等方面不断发展，并广泛应用于视频监控、自动驾驶、遥感图像和工业检测等场景[5-6]。对于本文项目而言，系统需要对视频帧连续处理，因此检测算法不仅要具备一定精度，还要保证运行速度和工程部署难度可控。基于这一考虑，本文采用 YOLO 检测权重完成行人目标检测，并在后续流程中只保留 person 类结果。"
    )
    add_body(
        doc,
        "在行人检测场景中，小目标、密集分布和遮挡问题仍是影响检测效果的重要因素。相关研究指出，远距离行人目标在图像中占据像素较少，特征表达不充分，容易造成漏检；而密集人群中的目标互相遮挡，又会影响边界框定位精度[13-14]。这些问题说明，在实际视频分析系统中，仅依靠单帧检测结果往往难以保证轨迹连续性，还需要结合后续跟踪算法对多帧信息进行利用。"
    )
    add_subtitle(doc, "1.2.2 多目标跟踪研究现状", 3)
    add_body(
        doc,
        "在多目标跟踪方面，仅靠单帧检测结果无法保证同一个目标在前后帧中的身份一致，因此需要引入跟踪算法。SORT 利用卡尔曼滤波和匈牙利算法可以较快完成匹配，而 DeepSORT 在此基础上加入了外观特征表示，使得在遮挡、交叉行走等情况下仍有更好的身份保持能力[2]。近年来，YOLO 与 DeepSORT 的组合也常被用于实时多目标跟踪研究[9-10]。对于本文项目而言，DeepSORT 的工程适配性较强，因此被用作核心跟踪方案。"
    )
    add_body(
        doc,
        "DeepSORT 相关研究表明，在原始 SORT 的基础上引入深度外观关联度量后，可以减少目标身份切换问题[2]。其基本流程是先利用卡尔曼滤波预测目标当前帧可能出现的位置，再结合外观特征距离和运动距离构造匹配代价，最后通过匈牙利算法完成检测框与历史轨迹之间的分配。与只依赖位置关系的跟踪方法相比，DeepSORT 能够在短时遮挡和目标交叉场景下保留更多身份信息。这一特点与本文系统的需求相吻合，因为轨迹绘制和后续预测都依赖同一行人在连续帧中的编号一致性。"
    )
    add_body(
        doc,
        "已有基于 YOLO 和 DeepSORT 的实时多目标跟踪研究通常会围绕两个方向展开：一是改进检测器，提高小目标和遮挡目标的检测能力；二是改进跟踪器的外观模型或运动模型，减少 ID 切换并提高整体跟踪稳定性[9-10]。本文系统没有重新训练或改造检测网络，而是在现有模型权重基础上完成检测、跟踪和轨迹可视化的工程整合，因此更强调算法模块之间的衔接和运行流程的完整性。"
    )
    add_subtitle(doc, "1.2.3 轨迹预测研究现状", 3)
    add_body(
        doc,
        "轨迹预测是在目标检测和跟踪基础上进一步分析目标未来运动趋势的任务。传统轨迹预测方法常采用卡尔曼滤波、高斯混合模型等方式，对目标运动状态或轨迹分布进行建模[3,12]。这类方法计算量相对较小，解释性较强，适合短时预测和工程实现，但在复杂人群交互、突然转向和多模态未来路径等场景下表达能力有限。"
    )
    add_body(
        doc,
        "近年来，深度学习方法逐渐被引入行人轨迹预测研究，例如循环神经网络、生成对抗网络和图神经网络等模型，用于学习行人之间的社会交互关系和多种可能的未来路径。Social GAN 将序列预测与生成对抗网络结合，通过池化机制聚合行人之间的交互信息，能够生成多种社会可接受的未来轨迹[4]。不过，这类方法通常需要公开数据集、复杂训练流程和定量评价指标支撑，对本科工程项目来说实现成本较高。"
    )
    add_body(
        doc,
        "结合当前项目代码基础，本文没有采用复杂的深度轨迹预测模型，而是使用基于历史位移趋势的短时外推方法。系统先记录每个跟踪目标过去一段时间的中心点，再根据首尾位移估计未来短时位置。该方法虽然预测能力有限，但能够与现有检测跟踪流程直接衔接，便于在视频画面中展示历史轨迹和预测点，符合本文系统以工程实现和可视化演示为主的设计目标。"
    )
    add_subtitle(doc, "1.2.4 文献评述与本文定位", 3)
    add_body(
        doc,
        "综上所述，现有研究已经在目标检测、多目标跟踪和轨迹预测方面形成了较为丰富的技术体系。YOLO 系列算法适合实时目标检测，DeepSORT 能够在连续帧中保持目标身份，卡尔曼滤波、高斯混合模型和深度生成模型则分别代表了不同复杂度的轨迹预测思路。这些研究为本文系统提供了理论基础和实现参考。"
    )
    add_body(
        doc,
        "与侧重算法创新或公开数据集指标比较的研究不同，本文的重点在于基于现有工程代码完成一套可运行、可展示、可说明的行人轨迹实时预测系统。系统采用 YOLO 完成行人检测，利用 DeepSORT 维持目标 ID，最后根据历史中心点位移趋势进行短时外推显示。该方案在算法深度上仍有提升空间，但能够形成完整的视频处理闭环，并且便于结合本科毕业设计要求展开系统分析、代码说明和功能测试。"
    )
    add_subtitle(doc, "1.3 本文研究内容", 2)
    add_bullets(
        doc,
        [
            "围绕现有代码项目，梳理系统的真实运行流程，明确界面层、检测层、跟踪层和可视化层之间的调用关系。",
            "在论文中用较为规范的方式说明项目名称与实际代码实现之间的对应关系，使文本内容和工程事实保持一致。",
            "对行人检测、目标跟踪、轨迹记录与预测绘制等关键模块进行分析，并结合代码文件说明其作用。",
            "通过功能测试和运行现象分析系统的优点与不足，为后续论文定稿、答辩展示和内容扩展打下基础。",
        ],
    )
    add_subtitle(doc, "1.4 论文结构安排", 2)
    add_body(
        doc,
        "本文共分为六个章节。第一章介绍课题背景、研究意义和相关研究现状；第二章介绍系统实现所依赖的主要技术；第三章对系统需求和总体结构进行设计说明；第四章分析系统详细实现过程；第五章给出系统测试结果和问题分析；第六章对全文进行总结，并给出后续改进方向。"
    )

    add_section_title(doc, "2 相关技术介绍")
    add_subtitle(doc, "2.1 OpenCV 图像处理技术", 2)
    add_body(
        doc,
        "OpenCV 是一个常用的开源计算机视觉库，能够支持图像读取、视频流处理、颜色空间转换、图像缩放、绘图标注等功能[16-17]。在本文系统中，OpenCV 承担了基础但关键的工作，例如读取视频帧、调整分辨率、绘制轨迹点和显示预测结果。该部分为后续检测、跟踪和预测结果可视化提供了直接支撑。"
    )
    add_subtitle(doc, "2.2 PyQt5 桌面界面技术", 2)
    add_body(
        doc,
        "PyQt5 是 Python 生态中较为成熟的桌面界面框架，适合实现按钮、标签、文件选择框以及多线程界面交互。本文系统采用 PyQt5 构建登录窗口和主窗口，并通过独立线程运行视频处理流程，从而降低界面阻塞的可能性。对于本课题而言，图形界面不仅承担结果展示功能，也使检测、跟踪和预测流程能够以更直观的方式进行演示。"
    )
    add_subtitle(doc, "2.3 YOLO 行人检测技术", 2)
    add_body(
        doc,
        "YOLO 是一种单阶段目标检测算法，其核心思想是在一次前向传播中同时完成目标位置回归和类别判别，因此具有较好的实时性。本文代码中的 detector_CPU.py 会加载行人检测权重，对输入图像进行 letterbox 缩放、张量化处理和非极大值抑制，最终输出行人的边界框坐标和置信度。项目当前只保留 person 类目标，是因为课题目标聚焦在行人而非所有物体。"
    )
    add_body(
        doc,
        "从原始论文提出的思想来看，YOLO 相比传统两阶段检测方法更强调统一性和实时性，这一点和本文系统的视频逐帧处理需求非常契合。系统之所以能在界面中连续显示检测框，本质上依赖的就是这种“单次前向推理即可得到检测结果”的机制。"
    )
    add_subtitle(doc, "2.4 DeepSORT 多目标跟踪技术", 2)
    add_body(
        doc,
        "DeepSORT 的基本思想是把“位置预测”和“外观匹配”结合起来[2]。它先利用卡尔曼滤波预测目标下一时刻的大致位置，再通过匈牙利算法完成检测框与历史轨迹之间的匹配，同时引入 ReID 特征来减少身份切换。对于行人密集或部分遮挡的场景，这种方法通常比单纯依赖框位置的跟踪方式更加稳定。本文在 tracker.py 中对 DeepSORT 进行了封装，使其能够直接接收检测结果并返回带有 track id 的跟踪框。"
    )
    add_body(
        doc,
        "在 DeepSORT 的工作过程中，卡尔曼滤波用于根据上一时刻状态估计目标当前可能出现的位置，深度外观特征用于度量检测目标与历史轨迹之间的相似性，匈牙利算法则用于在多目标情况下求解检测框与轨迹之间的最优分配。三者结合后，系统能够在保持在线处理速度的同时提高目标身份关联的稳定性。"
    )
    add_subtitle(doc, "2.5 简化轨迹预测方法", 2)
    add_body(
        doc,
        "轨迹预测通常可以建模为时序学习问题，相关研究中也出现了高斯混合模型、循环神经网络和生成式模型等方法[4]。从当前工程实现出发，本文系统采用的是基于历史位移的短时外推：系统记录目标过去一段时间的中心点，再根据起点和终点之间的位移差估算后续点位。该方法并非复杂深度轨迹预测网络，但具有计算量小、实现稳定和解释性较强的特点，适合作为本科工程系统中的可视化预测方案。"
    )
    add_body(
        doc,
        "如果从理论延伸上看，卡尔曼滤波类预测方法、高斯混合模型以及 Social GAN 这类深度生成模型都可以作为后续升级方向[3-4,12]。本文当前方案可以理解为一种工程上可展示的简化版本，它并没有完全覆盖复杂轨迹预测研究中的社会交互、多模态采样和长期依赖建模，但作为毕设原型系统已经具备基本合理性。"
    )
    add_subtitle(doc, "2.6 行人场景中的小目标与遮挡问题", 2)
    add_body(
        doc,
        "行人检测和跟踪在实际视频中常受到尺度变化、遮挡、光照变化和背景干扰等因素影响。有关小目标行人和密集行人检测的研究指出，远距离或低分辨率场景中行人目标所占像素较少，检测器容易出现漏检；在人群密集区域中，行人之间互相遮挡，又会进一步增加目标定位和身份保持的难度[13-14]。这说明单纯依赖检测框并不能完全解决轨迹分析问题，必须结合跟踪算法对连续帧信息进行利用。"
    )
    add_body(
        doc,
        "本文系统主要面向本地视频演示场景，未对检测网络结构进行重新训练或复杂改造，而是采用已训练好的检测权重作为基础，并通过 DeepSORT 对检测结果进行身份关联。这样的实现方式在工程上较为稳妥：检测模块负责提供每帧的目标候选，跟踪模块负责平滑单帧检测误差并维持目标编号，预测模块再基于连续编号形成的历史点序列进行短时外推。"
    )

    add_section_title(doc, "3 系统需求分析与总体设计")
    add_subtitle(doc, "3.1 系统需求分析", 2)
    add_body(
        doc,
        "结合项目演示目标，本文系统主要面向本地视频文件场景，不强调分布式部署或海量并发处理，而是要求在普通计算环境下完成“能打开视频、能检测行人、能给出轨迹、能展示预测”的完整闭环。因此，系统需求可以概括为三个层面：一是功能要完整，二是界面要直观，三是代码结构要尽量清楚，便于论文撰写和答辩说明。"
    )
    add_subtitle(doc, "3.2 系统总体流程", 2)
    add_body(
        doc,
        "系统启动后，用户首先通过登录界面进入主页面，再选择待分析的视频文件。程序读取视频帧后，将图像传入检测模块获取行人边界框；随后跟踪模块根据检测结果维持目标身份并生成轨迹；主界面再对历史轨迹和预测点进行绘制。整个流程按帧循环执行，直到视频结束或用户主动停止。"
    )
    add_subtitle(doc, "3.3 系统总体架构", 2)
    add_body(
        doc,
        "从软件架构上看，本文系统更适合划分为界面交互层、算法处理层和资源支持层。界面交互层负责用户输入和结果显示；算法处理层由目标检测、目标跟踪和轨迹预测组成；资源支持层则包括模型权重、配置文件、示例视频及账号信息等。这样的划分方式既符合代码目录结构，也方便论文中的模块化描述。"
    )
    add_summary_table(doc)
    add_subtitle(doc, "3.5 关键设计思路", 2)
    add_bullets(
        doc,
        [
            "在工程实现上优先保证流程可跑通，而不是一开始就追求极复杂的预测模型。",
            "在算法选择上采用成熟的 YOLO 与 DeepSORT 组合，以降低实现风险并提升演示成功率。",
            "在界面设计上减少复杂操作，保留登录、选文件、开启预测、停止预测等核心交互。",
            "在论文表达上将检测、跟踪、预测和显示四个环节分层说明，使系统结构与代码实现保持一致。",
        ],
    )

    add_section_title(doc, "4 系统详细设计与实现")
    add_subtitle(doc, "4.1 主界面模块实现", 2)
    add_body(
        doc,
        "主界面模块主要由 ui.py 实现，包含登录窗口、主窗口、文件选择、视频预览和状态显示等功能。系统使用 PyQt5 的 QLabel 来展示图像帧，使用 QPushButton 控制选择文件、启动预测和停止预测等动作，并通过 QThread 将检测和预测流程放到后台线程中运行，以保证界面仍能响应用户操作。"
    )
    add_body(
        doc,
        "这一部分看起来像是“界面代码”，但它其实很重要。因为很多算法演示项目最后失败，不是算法完全不能用，而是界面卡顿、线程没停干净、视频打不开、状态提示不明确。本文在界面层做的事情，就是把用户最容易碰到的这些问题尽量处理清楚，让演示流程更加顺畅。"
    )
    add_subtitle(doc, "4.2 行人检测模块实现", 2)
    add_body(
        doc,
        "detector_CPU.py 是目标检测模块的核心入口。该模块首先加载权重文件 output_of_small_target_detection.pt，然后对输入图像进行预处理，包括尺度调整、通道变换、归一化和张量封装。模型推理完成后，再通过 non_max_suppression 去除重复框，最后只保留类别为 person 的结果。这意味着系统在设计上是面向单类行人检测的，而不是通用目标识别平台。"
    )
    add_body(
        doc,
        "从代码结构来看，检测模块本身并不算长，但它依赖 models 和 utils 目录中的 YOLO 结构定义和工具函数。这也是为什么这些文件虽然多，却不能随便删除。对于答辩来说，只需要讲清楚 detector_CPU.py 是“检测入口”，而 models 和 utils 是“模型结构和推理工具支持”即可，不必把底层网络层实现逐项展开。"
    )
    add_subtitle(doc, "4.3 目标跟踪模块实现", 2)
    add_body(
        doc,
        "tracker.py 的作用是把检测结果进一步变成稳定的行人轨迹信息。模块首先将边界框坐标转换为 DeepSORT 所需的中心点加宽高形式，然后把置信度一并传入跟踪器。DeepSORT 返回的结果包含更新后的目标位置和 track id。系统接着根据中心点距离，在检测框与跟踪框之间寻找最接近的类别标签，从而得到可用于后续绘制的跟踪信息。"
    )
    add_body(
        doc,
        "这一部分的核心价值不是“又检测了一次”，而是让同一个人在前后帧中有了持续身份。如果没有 track id，系统只能在每一帧里看到很多独立的框，根本没法说哪一个人是上一帧里的那个人，更谈不上画历史轨迹和预测未来路径。"
    )
    add_subtitle(doc, "4.4 轨迹记录与预测显示实现", 2)
    add_body(
        doc,
        "在 ui.py 的预测流程中，程序会为每个 track id 维护一个点集，用于保存行人历史中心点。当点数积累到一定程度后，系统根据历史位移趋势计算未来若干帧的预测点，并使用绿色点标出。历史轨迹通常使用蓝色或红色点绘制，最后一个观测位置会用叉号进行强调显示。"
    )
    add_body(
        doc,
        "这种实现方式的特点是可解释性较强。系统通过统计目标前一段时间的移动方向和位移量实现短时外推，预测结果与历史轨迹之间具有直接对应关系。虽然该方法在复杂场景下的预测精度有限，但其计算流程清楚、运行成本低，符合本文系统以工程实现和可视化展示为主的设计目标。"
    )
    add_subtitle(doc, "4.5 系统执行流程与算法细节", 2)
    add_body(
        doc,
        "为了使论文描述与当前代码实现保持一致，本文不再把系统笼统地概括为“检测后直接预测”，而是按照程序实际执行顺序进行分析。除界面与线程调度部分外，算法处理链路可以细分为视频帧读取、行人检测、目标跟踪、轨迹维护、短时外推以及结果绘制六个阶段。图4-1给出了该系统在后台线程中的实际执行流程。"
    )
    add_system_flowchart(doc)
    add_algorithm_steps_table(doc)
    add_body(
        doc,
        "在输入阶段，系统通过 OpenCV 的 VideoCapture 逐帧读取视频，并先将图像统一缩放到 960x540。这样做的目的并不是提升检测精度，而是让后续绘制轨迹和显示结果时的坐标系统保持一致，从而避免由于原始视频分辨率不同而导致轨迹点位置不统一的问题。换句话说，系统后面记录的中心点、绘制的预测点以及显示的检测框，都是基于这一统一分辨率完成的。"
    )
    add_body(
        doc,
        "在行人检测阶段，detector_CPU.py 首先加载 output_of_small_target_detection.pt 权重文件，并根据当前环境自动选择 GPU 或 CPU 作为推理设备。随后程序对输入帧执行 letterbox 预处理，把图像按比例缩放到 640x640，并在必要时使用边界填充保持原始宽高比。预处理后的图像再经过 BGR 到 RGB 的通道变换、张量封装、浮点化和归一化，最终送入 YOLO 网络执行一次前向推理。网络输出的候选框经过 non_max_suppression 去除重复目标后，再利用 scale_coords 映射回原始帧尺寸，最后只保留类别为 person 的检测结果。也就是说，系统虽然继承了通用检测网络的结构，但在当前工程实现中只服务于单类行人检测。"
    )
    add_body(
        doc,
        "在目标跟踪阶段，tracker.py 会把检测模块返回的边界框从左上角与右下角坐标形式转换为中心点加宽高形式，即 (center_x, center_y, w, h)，因为 DeepSORT 的输入接口采用的是这种表示方式。之后程序把每个框的置信度与当前视频帧一起传入 DeepSort.update。该过程内部并不是简单地“给框编号”，而是先根据检测框从原图中裁剪出行人区域，再调用 ReID 特征提取网络生成每个目标的外观特征向量。提取出的特征用于衡量两个目标在外观上的相似程度，这也是 DeepSORT 相比原始 SORT 更稳定的原因之一。"
    )
    add_body(
        doc,
        "DeepSORT 内部的数据关联可以进一步分成三步。第一步，利用卡尔曼滤波对上一时刻的轨迹状态进行预测，得到当前帧中每条轨迹可能出现的位置范围。卡尔曼滤波采用的状态变量包含边界框中心坐标 x、y，宽高比 a，高度 h 及其对应速度项，因此它既考虑了目标的位置，也考虑了目标尺度变化。第二步，对已经确认的轨迹优先使用外观特征进行级联匹配。系统先计算检测特征与历史轨迹特征之间的余弦距离，再结合卡尔曼门控得到代价矩阵，并使用匈牙利算法求解最优匹配关系。第三步，对于仍未匹配成功的轨迹，系统再使用 IoU 作为补充距离进行二次匹配，以提高近邻目标之间的关联成功率。若某个检测结果始终未与已有轨迹匹配，则系统会新建轨迹；若某个轨迹持续多帧未更新，则会被标记删除。"
    )
    add_body(
        doc,
        "需要特别说明的是，DeepSORT 并不会把所有轨迹都直接输出给主流程。当前代码只保留已经 confirmed 且 time_since_update 不大于 1 的轨迹，这意味着只有连续观测较稳定、并且在最近一帧完成更新的目标才会被用于后续轨迹绘制。这样的设计虽然会让某些刚出现的行人在前两三帧内暂时不显示稳定编号，但可以有效减少错误轨迹对后续预测的干扰。对于一个要展示历史轨迹的系统来说，这种“宁可保守一点，也不要乱编号”的策略是合理的。"
    )
    add_body(
        doc,
        "在轨迹维护阶段，程序以 track id 作为索引，为每个目标维护一个中心点序列 pointlist[track_id]。当前实现记录的是行人检测框的几何中心点，而不是脚底点、骨架关键点或质心预测点。这样做的优点是代码简单、计算成本低，而且与检测框输出天然一致。系统每接收到一条带 track id 的跟踪结果，就把该帧中心点追加到对应列表中。随着视频逐帧推进，这些点在时间轴上自然形成了每个目标的历史轨迹。为了让显示更清晰，程序还会在最后一个观测点画叉号，用于强调“这是当前最新位置”。"
    )
    add_body(
        doc,
        "在短时轨迹预测阶段，系统并没有调用额外训练好的时序神经网络，而是采用了基于历史位移趋势的简化外推方法。代码中设置了一个计数器，当累计处理帧数大于 50 时，系统开始根据当前 pointlist 中保存的轨迹点进行一次预测。具体做法是先计算每条轨迹首点与尾点之间的总位移，即 delta_x = x_last - x_first，delta_y = y_last - y_first。然后根据经验规则对纵向位移 delta_y 做轻微放大：若其绝对值较大则乘以 1.2，否则在不为零时乘以 1.1。这样做的目的在于让画面中前后方向的移动趋势更明显一些，使预测结果在视觉上更接近“继续沿当前方向前进”的状态。"
    )
    add_body(
        doc,
        "得到位移量之后，程序不是只生成一个终点，而是对历史序列中的多个点逐一平移，形成一串未来点。对于每个 frame_index，系统都会计算 predicted_x = history_x + delta_x，predicted_y = history_y + delta_y，并把得到的预测点写入绿色点集 green 中。这本质上是一种轨迹整体平移的外推方式，可以理解为把刚刚观察到的一小段运动轨迹，沿着近期位移方向复制到未来时刻。该方法虽然不具备复杂深度模型对交互行为和突然转向的建模能力，但实现成本低、逻辑清楚，而且便于在答辩过程中解释其来源和局限。"
    )
    add_body(
        doc,
        "在结果可视化阶段，系统使用不同颜色区分不同时间属性的轨迹点。历史点在预测前通常以蓝色显示，进入预测模式后当前轨迹点会以红色强调，预测结果则使用绿色圆点绘制。完成一轮预测后，程序会把原有轨迹复制到 pointcopy 作为已完成历史段保留显示，同时清空 pointlist 为下一轮累计做准备。这样一来，视频画面中既能看到刚刚观测到的真实移动轨迹，也能看到基于其位移趋势得到的预测结果，从而形成较完整的“观测 - 跟踪 - 预测 - 展示”闭环。"
    )
    add_body(
        doc,
        "综合来看，当前系统的算法实现重点并不在于重新训练底层检测或跟踪模型，而在于把 YOLO、DeepSORT 与轨迹外推逻辑整合成一个可以稳定运行的工程流程。检测模块负责把人找出来，跟踪模块负责把同一个人在连续帧中对应起来，轨迹模块负责把这些离散观测组织成时间序列，预测模块则负责根据已有位移趋势生成可视化未来点。正是这几部分按顺序衔接，才让系统最终具备了论文中所描述的实时行人轨迹分析能力。"
    )
    add_subtitle(doc, "4.6 运行文件与资源组织", 2)
    add_body(
        doc,
        "为了便于答辩展示和论文撰写，项目已经对文件结构进行了整理。当前真正需要重点说明的只有 ui.py、detector_CPU.py、tracker.py 以及 supporting 目录 deep_sort、models、utils、weights、video。其余缓存文件和系统自动生成文件已被清理。这样做的好处是，在介绍项目时可以聚焦到真正参与运行的内容，避免出现“文件很多但自己讲不清楚”的情况。"
    )

    add_section_title(doc, "5 系统测试与结果分析")
    add_subtitle(doc, "5.1 测试环境说明", 2)
    add_body(
        doc,
        "本系统主要在 Python 环境下运行，使用到的关键库包括 PyQt5、OpenCV、PyTorch 以及相关科学计算工具包。考虑到毕设项目的现实条件，测试重点放在功能可用性、界面稳定性和演示效果上，而不是和公开数据集上的最优精度进行严格对比。换句话说，本文更关注“系统能不能稳定跑起来并清晰展示结果”，这是工程实现中一个很实际的判断标准。"
    )
    add_test_table(doc)
    add_subtitle(doc, "5.3 测试结果分析", 2)
    add_body(
        doc,
        "综合测试现象可以看出，系统在正常光照、目标数量适中、遮挡不太严重的情况下，能够较稳定地识别行人并保持轨迹连续性。对于短时间的运动趋势展示，预测点也具有一定参考意义，尤其适合作为结果可视化来说明系统思路。"
    )
    add_body(
        doc,
        "系统仍存在一定局限。第一，当前预测方式本质上是简化外推，遇到突然转向、停走变化或多人交互时，预测点可能产生偏差。第二，当目标被大面积遮挡或者人群过于密集时，DeepSORT 仍可能出现 ID 切换问题。第三，项目当前更偏向普通计算环境下的演示，实时性能会受到硬件条件影响。第四，论文题目中的“改进 CNN”与当前运行版代码之间存在一定表述差异，本文已在摘要和实现章节中如实说明系统实际采用的工程路线。"
    )
    add_subtitle(doc, "5.4 可改进方向", 2)
    add_bullets(
        doc,
        [
            "引入 LSTM、Transformer 或图神经网络等时序模型，提高复杂场景下的轨迹预测能力。",
            "增加更多测试视频和定量评价指标，例如检测准确率、跟踪稳定性和预测误差。",
            "补充异常行为识别、人流密度统计等上层应用功能，增强系统拓展性。",
            "根据学校论文模板进一步统一封面、目录、编号格式和参考文献格式，使文档更加规范。",
        ],
    )

    add_section_title(doc, "6 总结与展望")
    add_body(
        doc,
        "本文围绕一个真实可运行的项目，完成了行人轨迹实时预测系统的分析、整理与论文式说明。系统以 PyQt5 为交互入口，以 OpenCV 为视频处理基础，以 YOLO 模型完成行人检测，并结合 DeepSORT 保持目标身份连续性，最终通过历史位移外推实现短时轨迹预测显示。整体来看，项目虽然不是一个追求学术指标极限的研究系统，但它具备较完整的工程闭环，能够较好地体现本科毕业设计所强调的综合实践能力。"
    )
    add_body(
        doc,
        "通过本次设计可以看出，一个计算机视觉系统的落地不仅依赖模型推理，还涉及界面交互、线程控制、资源组织、异常处理和结果展示等多方面内容。只有理解每一层模块的输入、输出和相互调用关系，才能保证系统能够稳定运行，并在论文中形成清晰的技术说明。"
    )
    add_body(
        doc,
        "后续如果继续完善，本文认为可以从两个方向推进：一是把当前简化轨迹外推升级为更标准的时序预测模型，提升算法研究深度；二是保持现有工程框架不变，继续丰富应用场景和测试数据，提升系统的稳定性和实用性。这样既能保留现有成果，也有利于把项目进一步扩展成更完整的研究与应用作品。"
    )

    add_section_title(doc, "参考文献")
    references = [
        "[1] Redmon J, Divvala S, Girshick R, et al. You Only Look Once: Unified, Real-Time Object Detection[C]. Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition, 2016.",
        "[2] Wojke N, Bewley A, Paulus D. Simple Online and Realtime Tracking with a Deep Association Metric[C]. 2017 IEEE International Conference on Image Processing, 2017.",
        "[3] Kalman R E. A New Approach to Linear Filtering and Prediction Problems[J]. Journal of Basic Engineering, 1960, 82(1): 35-45.",
        "[4] Gupta A, Johnson J, Fei-Fei L, et al. Social GAN: Socially Acceptable Trajectories with Generative Adversarial Networks[C]. Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition, 2018.",
        "[5] 王琳毅, 白静, 李文静, 等. YOLO系列目标检测算法研究进展[J]. 计算机工程与应用, 2023, 59(14).",
        "[6] 邵延华, 张铎, 楚红雨, 等. 基于深度学习的YOLO目标检测综述[J]. 电子与信息学报, 2022.",
        "[7] 赵永强, 饶元, 董世鹏, 等. 深度学习目标检测方法综述[J]. 中国图象图形学报, 2020, 25(4): 629-654.",
        "[8] 许德刚, 王露, 李凡. 深度学习的典型目标检测算法研究综述[J]. 计算机工程与应用, 2021, 57(8).",
        "[9] 黄凯文, 凌六一, 王成军, 等. 基于改进YOLO和DeepSORT的实时多目标跟踪算法[J]. 电子测量技术, 2022, 45(6).",
        "[10] 王红林, 黄浩, 孙彩云, 等. 基于YOLOv5s和DeepSORT的改进多目标跟踪算法[J]. 计算机仿真, 2025, 42(3).",
        "[11] 彭丁聪. 卡尔曼滤波的基本原理及应用[J].",
        "[12] 乔少杰, 金凯, 韩楠, 等. 一种基于高斯混合模型的轨迹预测算法[J]. 软件学报, 2015, 26(5): 1048-1063.",
        "[13] 杨鹏飞, 苏欣儿, 王建锋, 等. 对于小目标行人和密集行人的目标检测[J]. 现代电子技术, 2026, 49(7).",
        "[14] 陈海秀, 陈子昂, 宁馨, 等. 改进YOLOv10n的密集行人小目标检测方法[J]. 小型微型计算机系统, 2026, 47(4).",
        "[15] 李郑波, 刘巍. EHA-RETR: 改进复杂环境下的车辆行人检测算法[J/OL]. 计算机科学与探索, 2026.",
        "[16] 尹俊超, 刘直芳. 基于OpenCV的运动目标检测与跟踪[J].",
        "[17] 贾小军, 喻擎苍. 基于开源计算机视觉库OpenCV的图像处理[J]. 计算机应用与软件, 2008, 25(4).",
        "[18] 孙银健. 基于模型预测控制的无人驾驶车辆轨迹跟踪控制算法研究[D].",
    ]
    for ref in references:
        p = doc.add_paragraph()
        style_body(p, ref)
        p.paragraph_format.first_line_indent = Cm(-0.74)
        p.paragraph_format.left_indent = Cm(0.74)

    add_section_title(doc, "致谢")
    add_body(
        doc,
        "本课题能够顺利完成，离不开指导教师在选题、实现思路和论文撰写方面给予的帮助。指导教师在技术路线选择、项目整理和论文表达方面提出了许多有价值的建议，使本文能够围绕真实系统展开分析。与此同时，也感谢同学们在环境调试、测试视频准备和运行验证过程中给予的支持。通过本次毕业设计，我对计算机视觉工程项目的理解更加具体，也认识到从算法思路到可运行系统之间仍需要大量细致的工程实现工作。"
    )

    doc.save(OUTPUT_PATH)


if __name__ == "__main__":
    build_document()
