from __future__ import annotations

from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


PROJECT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_PATH = PROJECT_DIR / "文献综述.docx"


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

    paragraph.add_run()._r.append(fld_begin)
    paragraph.add_run()._r.append(instr)
    paragraph.add_run("1")._r.append(fld_sep)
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

    for heading_name, size in [("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)]:
        style = styles[heading_name]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        style.font.size = Pt(size)
        style.font.bold = True

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = header.add_run("本科毕业设计文献综述")
    set_run_font(run, east_asia="黑体", size=Pt(9))
    run.font.color.rgb = RGBColor(100, 100, 100)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = footer.add_run("第 ")
    set_run_font(run, size=Pt(9))
    add_page_field(footer)
    run = footer.add_run(" 页")
    set_run_font(run, size=Pt(9))


def add_title(doc: Document):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(20)
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run("文献综述")
    set_run_font(run, east_asia="黑体", size=Pt(22), bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    run = p.add_run("基于改进CNN和OpenCV的行人轨迹实时预测系统的设计与实现")
    set_run_font(run, east_asia="黑体", size=Pt(16), bold=True)

    info_items = [
        ("学生姓名", "待补充"),
        ("专业班级", "待补充"),
        ("指导教师", "待补充"),
        ("完成时间", str(date.today())),
    ]
    for label, value in info_items:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(f"{label}: {value}")
        set_run_font(run, east_asia="宋体", size=Pt(12))

    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def add_heading(doc: Document, text: str, level: int = 1):
    p = doc.add_paragraph(style=f"Heading {level}")
    run = p.add_run(text)
    set_run_font(run, east_asia="黑体", size=Pt({1: 16, 2: 14, 3: 12}[level]), bold=True)
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(6 if level == 1 else 4)
    p.paragraph_format.line_spacing = 1.2


def add_body(doc: Document, text: str):
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_run_font(run, size=Pt(12))
    set_paragraph_format(p, line_spacing=1.5, before=0, after=0, first_line_chars=2)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def add_reference(doc: Document, text: str):
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_run_font(run, size=Pt(10.5))
    p.paragraph_format.left_indent = Cm(0.74)
    p.paragraph_format.first_line_indent = Cm(-0.74)
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_after = Pt(3)


def build_document():
    doc = Document()
    configure_document(doc)
    add_title(doc)

    add_heading(doc, "1 研究背景")
    add_body(
        doc,
        "随着视频监控设备在校园、道路、商场和公共区域中的广泛部署，视频数据已经成为安全管理和行为分析的重要信息来源。行人轨迹预测系统通常不是单一算法能够完成的任务，而是由视频读取、目标检测、目标跟踪、轨迹记录和结果显示等多个环节组成。前端检测环节需要从连续视频帧中识别出行人目标，跟踪环节需要判断连续帧中的目标是否属于同一行人，轨迹预测环节则要根据历史位置变化估计短时运动趋势。因此，对相关研究进行梳理，有助于明确本课题所采用技术路线的依据和局限。"
    )
    add_body(
        doc,
        "本文课题为“基于改进CNN和OpenCV的行人轨迹实时预测系统的设计与实现”。从当前工程实现来看，系统主要采用 OpenCV 完成视频处理和图像绘制，利用 YOLO 模型进行行人检测，结合 DeepSORT 完成多目标跟踪，并根据历史轨迹位移趋势进行短时预测显示。因此，本综述将围绕目标检测、多目标跟踪、轨迹预测和 OpenCV 工程实现四个方面展开。"
    )

    add_heading(doc, "2 目标检测相关研究")
    add_body(
        doc,
        "目标检测的任务是在图像中定位目标位置并判断目标类别。早期目标检测方法通常依赖人工设计特征，例如 HOG、SIFT 等，再结合传统分类器完成识别。这类方法的优点是原理直观、计算过程相对明确，但在复杂背景、光照变化、尺度变化和遮挡场景中鲁棒性不足。随着深度学习的发展，基于卷积神经网络的目标检测方法逐渐成为主流。相关综述指出，深度学习目标检测方法在特征提取能力、检测准确率和场景适应性方面较传统方法有明显提升[5-8]。"
    )
    add_body(
        doc,
        "在深度学习目标检测算法中，YOLO 系列算法具有较强代表性。Redmon 等提出的 YOLO 将目标检测看作端到端回归问题，直接从整幅图像预测边界框和类别概率，避免了两阶段检测方法中候选区域生成的复杂过程[1]。后续 YOLO 系列算法不断在网络结构、特征融合、损失函数和轻量化部署等方面进行改进，在实时目标检测任务中得到广泛应用[5-6]。对于行人轨迹预测系统来说，检测模块需要逐帧处理视频画面，因此检测速度和部署难度同样重要。基于这一需求，YOLO 类算法适合作为系统中的行人检测基础。"
    )
    add_body(
        doc,
        "行人检测还面临小目标、遮挡和密集分布等问题。有关小目标行人和密集行人检测的研究表明，当目标在画面中占据像素较少时，模型对局部特征的提取难度增加，容易产生漏检；当人群密集或发生遮挡时，边界框定位也会受到影响[13-14]。这些研究说明，单帧检测结果并不能完全满足轨迹分析系统的需求。为了形成连续轨迹，系统还需要引入多目标跟踪算法，对连续帧之间的检测结果进行身份关联。"
    )

    add_heading(doc, "3 多目标跟踪相关研究")
    add_body(
        doc,
        "多目标跟踪的主要目标是在连续视频帧中为多个目标维持稳定身份编号。仅有目标检测结果时，系统只能知道每一帧中出现了哪些行人，却无法确定某一帧中的行人与上一帧中的哪一个目标对应。SORT 算法通过卡尔曼滤波预测目标运动状态，并利用匈牙利算法完成检测框与已有轨迹之间的匹配，具有速度快、结构简单的特点。卡尔曼滤波本身是一类重要的线性估计方法，能够在存在噪声的情况下对目标状态进行预测和更新[3,11]。"
    )
    add_body(
        doc,
        "DeepSORT 在 SORT 的基础上加入了深度外观特征度量，使跟踪器不仅考虑目标位置关系，也考虑目标外观相似度[2]。其基本思想是先使用卡尔曼滤波预测历史轨迹在当前帧中的可能位置，再提取检测目标的 ReID 外观特征，并根据外观距离和运动距离构造匹配代价，最后使用匈牙利算法完成最优匹配。由于引入了外观信息，DeepSORT 在短时遮挡和目标交叉场景下通常比只依赖位置匹配的方法更加稳定。"
    )
    add_body(
        doc,
        "近年来，YOLO 与 DeepSORT 的组合被广泛用于实时多目标跟踪研究。相关研究通常从两个方向进行改进：一是优化检测器结构，提高小目标和遮挡目标检测能力；二是优化跟踪器中的外观模型或运动模型，减少 ID 切换并提升跟踪稳定性[9-10]。本文系统未重新设计检测器或跟踪器结构，而是在现有 YOLO 检测权重和 DeepSORT 跟踪模块基础上完成系统集成，使检测结果能够进一步转化为带有稳定 ID 的轨迹点序列。"
    )

    add_heading(doc, "4 轨迹预测相关研究")
    add_body(
        doc,
        "轨迹预测是在目标检测和跟踪基础上对目标未来运动趋势进行估计。传统预测方法通常依赖运动模型或统计模型，例如卡尔曼滤波、高斯混合模型等。乔少杰等提出的基于高斯混合模型的轨迹预测方法，体现了利用统计模型描述轨迹分布和运动模式的思路[12]。这类方法的优点是计算过程相对清晰，适合短时运动趋势预测，但面对复杂人群交互和突然转向时表达能力有限。"
    )
    add_body(
        doc,
        "随着深度学习在序列建模中的应用，轨迹预测研究逐渐开始关注行人之间的社会交互关系和多模态未来路径。Social GAN 将循环序列模型与生成对抗网络结合，通过池化机制聚合行人之间的交互信息，能够生成多种可能的未来轨迹[4]。这类方法在公开数据集上具有较高研究价值，但往往需要较大规模训练数据、复杂模型结构和定量评价指标，对本科毕业设计中的工程演示系统来说实现成本较高。"
    )
    add_body(
        doc,
        "结合当前项目实际情况，本文系统采用的是基于历史位移趋势的短时外推方法。系统以 DeepSORT 输出的 track id 为索引，记录每个行人的历史中心点，当累计一定帧数后计算轨迹首尾位移，并将该位移叠加到历史点序列上形成预测点。该方法不属于复杂深度学习轨迹预测模型，但具有计算量小、实现稳定、可解释性强的特点，能够较好地服务于系统演示和论文实现分析。"
    )

    add_heading(doc, "5 OpenCV 工程实现相关研究")
    add_body(
        doc,
        "OpenCV 是计算机视觉工程项目中常用的开源库，提供了图像读取、视频处理、图像缩放、颜色空间转换和绘图标注等功能。相关研究指出，OpenCV 具有跨平台、函数丰富和工程部署方便等特点，适合用于运动目标检测与跟踪系统的基础图像处理工作[16-17]。在本文系统中，OpenCV 主要负责读取视频帧、调整图像尺寸、绘制历史轨迹点、绘制预测点和显示处理结果。"
    )
    add_body(
        doc,
        "从工程实现角度看，OpenCV 并不直接决定检测或跟踪算法的精度，但它连接了视频输入、模型推理和结果显示三个环节。没有稳定的视频读取和图像绘制模块，检测与跟踪模型的输出就难以转化为直观的系统效果。因此，OpenCV 在本文系统中承担了算法流程落地和结果可视化的重要作用。"
    )

    add_heading(doc, "6 现有研究不足与本文课题定位")
    add_body(
        doc,
        "综合已有研究可以看出，行人轨迹预测系统涉及目标检测、多目标跟踪和轨迹预测等多个研究方向。YOLO 系列算法适合实时目标检测，DeepSORT 能够为连续帧中的行人维持稳定 ID，传统统计方法和深度学习方法则分别代表了不同复杂度的轨迹预测思路。这些研究为本文课题提供了理论基础和实现参考。"
    )
    add_body(
        doc,
        "但是，现有研究也存在一定局限。复杂检测模型和深度轨迹预测模型往往需要较强算力和大量训练数据，不一定适合本科毕业设计周期内完成完整训练与部署；而过于简单的单帧检测又无法满足轨迹连续分析需求。基于此，本文课题将重点放在系统集成和工程实现上，采用 YOLO 完成行人检测，使用 DeepSORT 完成目标跟踪，再根据历史中心点位移趋势实现短时预测显示。该方案虽然在算法创新深度上仍有提升空间，但能够形成从视频输入到轨迹预测可视化输出的完整闭环，符合本科毕业设计对系统完整性和可运行性的要求。"
    )

    add_heading(doc, "参考文献")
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
    ]
    for ref in references:
        add_reference(doc, ref)

    doc.save(OUTPUT_PATH)


if __name__ == "__main__":
    build_document()
