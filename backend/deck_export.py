"""Bildleken som PowerPoint och Markdown. Innehållet kommer från deck.py, här finns bara utseendet."""

import re
from io import BytesIO
from itertools import groupby
from typing import Any, NamedTuple
from uuid import uuid4

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Pt

from deck import ANNOTATION_NAMES, LEAD_HEIGHT, row_height
from deck_map import draw_map_slide
from models import (
    Block,
    ChartBlock,
    Deck,
    ListBlock,
    MapBlock,
    Slide,
    SlideSource,
    TableBlock,
    TextBlock,
)
from zones import zone_name

# Samma färger som i frontend/src/index.css och chartSeries.js.
NIGHT = RGBColor(0x05, 0x0A, 0x10)
PANEL = RGBColor(0x0B, 0x16, 0x22)
LINE = RGBColor(0x24, 0x40, 0x5A)
INK = RGBColor(0xE8, 0xF2, 0xF7)
MUTED = RGBColor(0xA8, 0xC0, 0xCF)
SERIES = [
    (RGBColor(0x90, 0x85, 0xE9), MSO_LINE.SOLID),
    (RGBColor(0xDD, 0x7A, 0x30), MSO_LINE.DASH),
    (RGBColor(0xD5, 0x51, 0x81), MSO_LINE.ROUND_DOT),
]
BIG_TITLES = ("title", "divider")  # bilder med stor rubrik mitt på
HEADING_FONT = "Consolas"
BODY_FONT = "Segoe UI"
NO_TABLE_STYLE = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
SECTION_URI = "{521415D9-36F7-43E2-AB2F-B90AF26B5E84}"
DRAWING = "http://schemas.openxmlformats.org/drawingml/2006/main"
P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"


class SourceStyle(NamedTuple):
    """Färgen och ikonen för en källa. Frontend har samma val i deckSources.jsx."""

    color: RGBColor
    icon: MSO_SHAPE


STYLES: dict[SlideSource, SourceStyle] = {
    "data": SourceStyle(MUTED, MSO_SHAPE.CAN),  # en cylinder, som en databas
    "players": SourceStyle(RGBColor(0x8F, 0xD3, 0xC7), MSO_SHAPE.RECTANGULAR_CALLOUT),  # pratbubbla
    "ai": SourceStyle(RGBColor(0xE8, 0xB4, 0xF0), MSO_SHAPE.STAR_4_POINT),
}


def px(value: float) -> Emu:
    """Bilden är 1280 x 720 punkter, precis som i webbläsaren."""
    return Emu(round(value * 9525))


# --- PowerPoint ---


def to_pptx(deck: Deck, map_images: dict[str, bytes] | None = None) -> bytes:
    presentation = Presentation()
    presentation.slide_width, presentation.slide_height = px(1280), px(720)
    layout = presentation.slide_layouts.get_by_name("Title Only")
    for number, slide in enumerate(deck.slides, 1):
        page = presentation.slides.add_slide(layout)
        page.background.fill.solid()
        page.background.fill.fore_color.rgb = NIGHT
        draw_frame(page, slide, f"{number} / {len(deck.slides)}")
        draw_blocks(page, slide, map_images)
        if slide.notes:
            page.notes_slide.notes_text_frame.text = slide.notes
    presentation.core_properties.title = deck.title
    presentation.core_properties.author = "Krigsspelsledaren"
    add_sections(presentation, deck)
    buffer = BytesIO()
    presentation.save(buffer)
    return buffer.getvalue()


def draw_frame(page: Any, slide: Slide, number: str) -> None:
    """Rubriken, etiketten med ikon, sidfoten och bildnumret."""
    style = STYLES[slide.source]
    is_first = slide.kind in BIG_TITLES
    paint(page.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, px(12), px(720)), style.color)

    title = page.shapes.title  # en riktig rubrik, så att disposition och skärmläsare fungerar
    title.left, title.top = px(60), px(150 if is_first else 28)
    title.width, title.height = px(1160 if is_first else 960), px(160 if is_first else 70)
    frame = title.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.BOTTOM if is_first else MSO_ANCHOR.MIDDLE
    set_margins(frame)
    frame.paragraphs[0].alignment = PP_ALIGN.LEFT
    size = 33 if is_first else 24
    write(frame.paragraphs[0], slide.title, size, INK, HEADING_FONT, bold=True)

    icon = page.shapes.add_shape(style.icon, px(1096), px(50), px(20), px(24))
    paint(icon, style.color)
    add_text(page, (1126, 44, 130, 36), slide.label, 14, style.color, HEADING_FONT, bold=True)
    add_text(page, (60, 672, 900, 30), slide.footer, 12, MUTED)
    add_text(page, (1100, 672, 120, 30), number, 12, MUTED, HEADING_FONT, align=PP_ALIGN.RIGHT)


def draw_blocks(
    page: Any, slide: Slide, map_images: dict[str, bytes] | None = None
) -> None:
    """Ett diagram, en karta eller en tabell ligger överst. Text får sin egen ruta, under dem om de finns. Bara
    en text som står före en tabell hamnar över den."""
    top = 330 if slide.kind in BIG_TITLES else 112
    size = 22
    blocks = slide.blocks
    if len(blocks) > 1 and isinstance(blocks[0], TextBlock) and isinstance(blocks[1], TableBlock):
        draw_text(page, [blocks[0]], top, 16)
        top, blocks = top + LEAD_HEIGHT, blocks[1:]
    for block in blocks:
        if isinstance(block, MapBlock):
            draw_map_slide(page, block, top, map_images)
            top, size = 650, 16
        elif isinstance(block, ChartBlock):
            draw_chart(page, block, top)
            top, size = 535, 16
        elif isinstance(block, TableBlock):
            draw_table(page, block, top)
            heights = [row_height(cells, block.widths) for cells in block.rows]
            top, size = top + 60 + sum(heights), 16
    texts = [block for block in blocks if isinstance(block, TextBlock | ListBlock)]
    if texts:
        draw_text(page, texts, top, size)


def draw_text(page: Any, blocks: list[TextBlock | ListBlock], top: float, size: int) -> None:
    frame = page.shapes.add_textbox(px(60), px(top), px(1160), px(660 - top)).text_frame
    frame.word_wrap = True
    set_margins(frame)
    lines = []
    for block in blocks:
        if isinstance(block, ListBlock):
            lines += [f"•  {item}" for item in block.items]
        else:
            lines.append(block.text)
    for index, line in enumerate(lines):
        paragraph = frame.add_paragraph() if index else frame.paragraphs[0]
        paragraph.space_after = Pt(size / 2 if size > 16 else 3)
        write(paragraph, line, size, INK)


def draw_table(page: Any, block: TableBlock, top: float) -> None:
    # PowerPoint gör raderna högre när texten behöver det.
    size = (px(60), px(top), px(1160), px(40 + 43 * len(block.rows)))
    shape = page.shapes.add_table(len(block.rows) + 1, len(block.columns), *size)
    table = shape.table
    table._tbl.tblPr.find(f"{{{DRAWING}}}tableStyleId").text = NO_TABLE_STYLE
    for column, width in zip(table.columns, block.widths, strict=True):
        column.width = px(1160 * width / 100)
    for index, name in enumerate(block.columns):
        fill_cell(table.cell(0, index), name, LINE, HEADING_FONT, 13)
    for row, (cells, color) in enumerate(zip(block.rows, block.colors, strict=True), 1):
        for index, text in enumerate(cells):
            mark = color if index == block.color_column else ""
            fill_cell(table.cell(row, index), text, PANEL if row % 2 else NIGHT, mark=mark)


def fill_cell(
    cell: Any,
    text: str,
    background: RGBColor,
    font: str = BODY_FONT,
    size: int = 16,
    mark: str = "",
) -> None:
    """mark är aktörens färg. Den blir en ruta före namnet."""
    cell.fill.solid()
    cell.fill.fore_color.rgb = background
    cell.margin_left = cell.margin_right = px(12)
    cell.margin_top = cell.margin_bottom = px(8)
    frame = cell.text_frame
    if mark:
        color = RGBColor.from_string(mark.lstrip("#").upper())
        write(frame.paragraphs[0], "■ ", size, color, font)
    for index, line in enumerate(text.split("\n")):
        paragraph = frame.add_paragraph() if index else frame.paragraphs[0]
        write(paragraph, line, size, INK, font)


def draw_chart(page: Any, block: ChartBlock, top: float) -> None:
    """Ett riktigt diagram, så att siffrorna går att ändra i PowerPoint."""
    data = CategoryChartData()
    data.categories = block.categories
    for series in block.series:
        data.add_series(series.name, series.values)
    size = (px(60), px(top), px(1160), px(405))
    chart = page.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, *size, data).chart
    chart.font.size, chart.font.name = Pt(16), BODY_FONT
    chart.font.color.rgb = INK
    chart.has_title = False
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.include_in_layout = False
    axis = chart.value_axis
    axis.minimum_scale, axis.maximum_scale, axis.major_unit = block.min, block.max, 2
    axis.major_gridlines.format.line.color.rgb = LINE
    axis.format.line.color.rgb = LINE
    chart.category_axis.format.line.color.rgb = LINE
    for series, (color, dash) in zip(chart.plots[0].series, SERIES):
        series.smooth = False
        line = series.format.line
        line.color.rgb, line.width, line.dash_style = color, Pt(2.5), dash
        series.marker.style, series.marker.size = XL_MARKER_STYLE.CIRCLE, 9
        series.marker.format.fill.solid()
        series.marker.format.fill.fore_color.rgb = color
        series.marker.format.line.color.rgb = color


def add_text(
    page: Any,
    place: tuple[int, int, int, int],
    text: str,
    size: int,
    color: RGBColor,
    font: str = BODY_FONT,
    bold: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
) -> None:
    frame = page.shapes.add_textbox(*(px(value) for value in place)).text_frame
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_margins(frame)
    frame.paragraphs[0].alignment = align
    write(frame.paragraphs[0], text, size, color, font, bold)


def write(
    paragraph: Any, text: str, size: int, color: RGBColor, font: str = BODY_FONT, bold: bool = False
) -> None:
    run = paragraph.add_run()
    run.text = text
    run.font.size, run.font.name, run.font.bold = Pt(size), font, bold
    run.font.color.rgb = color


def set_margins(frame: Any) -> None:
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0


def paint(shape: Any, color: RGBColor) -> None:
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    shape.shadow.inherit = False


def add_sections(presentation: Any, deck: Deck) -> None:
    """Delar in bilderna i avsnitt efter källa. python-pptx saknar stöd, så det skrivs som XML."""
    root = presentation.part._element
    main = root.nsmap["p"]
    extensions = root.find(f"{{{main}}}extLst")
    if extensions is None:
        extensions = etree.SubElement(root, f"{{{main}}}extLst")
    extension = etree.SubElement(extensions, f"{{{main}}}ext", uri=SECTION_URI)
    sections = etree.SubElement(extension, f"{{{P14}}}sectionLst", nsmap={"p14": P14})
    ids = [item.get("id") for item in root.sldIdLst]
    pairs = zip((slide.label for slide in deck.slides), ids, strict=True)
    for label, group in groupby(pairs, key=lambda pair: pair[0]):
        guid = f"{{{str(uuid4()).upper()}}}"
        section = etree.SubElement(sections, f"{{{P14}}}section", name=label, id=guid)
        members = etree.SubElement(section, f"{{{P14}}}sldIdLst")
        for _, slide_id in group:
            etree.SubElement(members, f"{{{P14}}}sldId", id=slide_id)


# --- Markdown ---


def to_markdown(deck: Deck) -> str:
    """En rubrik per bild, och anteckningarna som citat under."""
    parts = []
    for slide in deck.slides:
        parts.append(f"## {one_line(slide.title)}")
        parts += [block_to_markdown(block) for block in slide.blocks]
        if slide.notes:
            lines = ["Anteckningar:", "", *slide.notes.splitlines()]
            parts.append("\n".join(f"> {escape(line)}  " if line else ">" for line in lines))
        parts.append(f"*{slide.label}. {slide.footer}*")
    return "\n\n".join(parts) + "\n"


def block_to_markdown(block: Block) -> str:
    if isinstance(block, TextBlock):
        return "\n".join(escape(line) for line in block.text.splitlines())
    if isinstance(block, ListBlock):
        return "\n".join(f"- {one_line(item)}" for item in block.items)
    if isinstance(block, MapBlock):
        sections: list[str] = []
        actors = {actor.id: actor.name for actor in block.actors}
        if block.tokens:
            rows = [
                [
                    token.label + ("" if token.confirmed else " (dold)"),
                    actors.get(token.actor_id, "Neutral"),
                    zone_name(block.zones, token.x, token.y) if block.zones else "Fri placering",
                ]
                for token in block.tokens
            ]
            table = [["Markör", "Aktör", "Plats"], ["---", "---", "---"], *rows]
            sections.append(
                "\n".join(f"| {' | '.join(table_cell(cell) for cell in line)} |" for line in table)
            )
        if block.annotations:
            items = [
                f"- {ANNOTATION_NAMES.get(item.kind, item.kind)}"
                + (f": {one_line(item.label)}" if item.label else "")
                + f" (drag {item.created_turn})"
                for item in block.annotations
            ]
            sections.append("**Ritningar på kartan:**\n\n" + "\n".join(items))
        return "\n\n".join(sections)
    if isinstance(block, ChartBlock):
        columns = ["Indikator", *block.categories]
        rows = [[item.name, *(str(value) for value in item.values)] for item in block.series]
    else:
        columns, rows = block.columns, block.rows
    lines = [columns, ["---"] * len(columns), *rows]
    return "\n".join(f"| {' | '.join(table_cell(cell) for cell in line)} |" for line in lines)


def escape(line: str) -> str:
    """Spelarnas text får inte bli en rubrik, en lista eller HTML."""
    return re.sub(r"^(\s*)([#>*+-])", r"\1\\\2", line).replace("<", "&lt;")


def one_line(text: str) -> str:
    return " ".join(text.split()).replace("<", "&lt;")


def table_cell(text: str) -> str:
    return "<br>".join(one_line(line) for line in text.split("\n")).replace("|", "\\|")
