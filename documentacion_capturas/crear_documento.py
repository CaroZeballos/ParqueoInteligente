from pathlib import Path

from PIL import Image
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


BASE = Path(__file__).resolve().parent
OUTPUT = BASE / "Evidencia_visual_ParkIoT.docx"

FIGURES = [
    (
        "Inicio de sesión",
        "01_inicio_sesion.png",
        "Pantalla de acceso para administradores y usuarios. La autenticación valida las credenciales almacenadas de forma segura en PostgreSQL.",
    ),
    (
        "Panel administrativo",
        "02_dashboard.png",
        "Resumen general de capacidad, ocupación, sensores instalados y estado actual de los cinco espacios de estacionamiento.",
    ),
    (
        "Estado de los espacios",
        "03_espacios.png",
        "Vista detallada de los espacios P 01 a P 05. Los espacios con sensor muestran su distancia y los espacios sin hardware permanecen como desconocidos.",
    ),
    (
        "Usuarios registrados",
        "04_usuarios.png",
        "Listado conectado al backend que presenta las cuentas registradas, su correo, rol y estado dentro del sistema.",
    ),
    (
        "Monitoreo de sensores",
        "05_sensores.png",
        "Vista técnica de los sensores instalados y la información recibida desde el dispositivo asociado al parqueo.",
    ),
]


def set_cell_margins(cell, top=100, start=120, bottom=100, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_borders(cell, color="D9D9D9", size="6"):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "start", "bottom", "end", "insideH", "insideV"):
        node = borders.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            borders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), size)
        node.set(qn("w:color"), color)


def add_picture_fitted(paragraph, path: Path, max_width=6.75, max_height=7.55):
    with Image.open(path) as image:
        width_px, height_px = image.size
    ratio = height_px / width_px
    width = max_width
    height = width * ratio
    if height > max_height:
        height = max_height
        width = height / ratio
    run = paragraph.add_run()
    run.add_picture(str(path), width=Inches(width), height=Inches(height))


document = Document()
section = document.sections[0]
section.page_width = Inches(8.5)
section.page_height = Inches(11)
section.top_margin = Inches(0.75)
section.bottom_margin = Inches(0.7)
section.left_margin = Inches(0.75)
section.right_margin = Inches(0.75)

styles = document.styles
styles["Normal"].font.name = "Aptos"
styles["Normal"].font.size = Pt(11)
styles["Normal"].font.color.rgb = RGBColor(45, 43, 46)

title_style = styles["Title"]
title_style.font.name = "Aptos Display"
title_style.font.size = Pt(30)
title_style.font.bold = True
title_style.font.color.rgb = RGBColor(0, 0, 0)
title_p_pr = title_style.element.get_or_add_pPr()
title_border = title_p_pr.find(qn("w:pBdr"))
if title_border is not None:
    title_p_pr.remove(title_border)

styles["Subtitle"].font.color.rgb = RGBColor(0, 0, 0)

for style_name, size in (("Heading 1", 17), ("Heading 2", 15)):
    style = styles[style_name]
    style.font.name = "Aptos Display"
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor(0, 0, 0)

document.core_properties.title = "Evidencia visual del sistema ParkIoT"
document.core_properties.subject = "Capturas de la aplicación de parqueo inteligente"

document.add_paragraph("ParkIoT", style="Subtitle")
title = document.add_paragraph("Evidencia visual del sistema ParkIoT", style="Title")
title.alignment = WD_ALIGN_PARAGRAPH.LEFT

intro = document.add_paragraph()
intro.paragraph_format.space_before = Pt(18)
intro.paragraph_format.space_after = Pt(16)
intro.add_run(
    "Este documento presenta cinco capturas del sistema de parqueo inteligente ParkIoT. "
    "Las imágenes muestran el acceso a la aplicación, el panel administrativo, el estado de los espacios, "
    "los usuarios registrados y el monitoreo de sensores."
)

summary = document.add_table(rows=3, cols=2)
summary.autofit = False
summary.columns[0].width = Inches(1.75)
summary.columns[1].width = Inches(4.9)
summary_data = [
    ("Proyecto", "Sistema de parqueo inteligente ParkIoT"),
    ("Contenido", "Cinco capturas funcionales del frontend conectado al backend"),
    ("Fecha", "25 de octubre de 2026"),
]
for row_index, (label, value) in enumerate(summary_data):
    left, right = summary.rows[row_index].cells
    left.text = label
    right.text = value
    left.paragraphs[0].runs[0].bold = True
    left.paragraphs[0].runs[0].font.color.rgb = RGBColor(72, 28, 43)
    if row_index % 2 == 0:
        for cell in (left, right):
            shading = OxmlElement("w:shd")
            shading.set(qn("w:fill"), "F5F1F2")
            cell._tc.get_or_add_tcPr().append(shading)
    for cell in (left, right):
        set_cell_margins(cell)
        set_cell_borders(cell)

document.add_paragraph(
    "Las capturas fueron obtenidas directamente de la versión local verificada del proyecto.",
    style=None,
).paragraph_format.space_before = Pt(18)

for index, (heading, filename, caption) in enumerate(FIGURES, start=1):
    document.add_page_break()
    heading_paragraph = document.add_paragraph(f"Captura {index}  {heading}", style="Heading 1")
    heading_paragraph.paragraph_format.space_after = Pt(8)

    image_paragraph = document.add_paragraph()
    image_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    image_paragraph.paragraph_format.space_after = Pt(10)
    add_picture_fitted(image_paragraph, BASE / filename)

    caption_paragraph = document.add_paragraph()
    caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption_paragraph.paragraph_format.space_before = Pt(4)
    caption_paragraph.paragraph_format.space_after = Pt(0)
    caption_run = caption_paragraph.add_run(f"Figura {index}. {caption}")
    caption_run.italic = True
    caption_run.font.size = Pt(10)
    caption_run.font.color.rgb = RGBColor(90, 86, 88)

for doc_section in document.sections:
    footer = doc_section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_run = footer.add_run("ParkIoT  Evidencia visual")
    footer_run.font.size = Pt(9)
    footer_run.font.color.rgb = RGBColor(120, 115, 117)

document.save(OUTPUT)
print(OUTPUT)
