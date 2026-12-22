# agy
"""Ritar slutkartan (bakgrund, zoner, taktiska ritningar och markörer) som bild + redigerbara former i PowerPoint."""

import math
from io import BytesIO
from typing import Any

from lxml import etree
from PIL import Image, ImageDraw, ImageFont
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Pt

from models import MapAnnotation, MapBlock, Token
from zones import Zone

DRAWING = "http://schemas.openxmlformats.org/drawingml/2006/main"
NIGHT = RGBColor(0x05, 0x0A, 0x10)
INK = RGBColor(0xE8, 0xF2, 0xF7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
HEADING_FONT = "Consolas"

BOX_LEFT = 60.0
BOX_WIDTH = 1160.0
BOX_HEIGHT = 532.0


def px(value: float) -> Emu:
    return Emu(round(value * 9525))


def rgb(hex_color: str) -> RGBColor:
    cleaned = hex_color.lstrip("#").upper()
    return RGBColor.from_string(cleaned if len(cleaned) == 6 else "62E0E6")


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in ("consolab.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def hex_polygon(zone: Zone, w: int, h: int) -> list[tuple[float, float]]:
    x1, x2 = (zone.left / 100.0) * w, (zone.right / 100.0) * w
    y1, y2 = (zone.top / 100.0) * h, (zone.bottom / 100.0) * h
    zw, mid_y = x2 - x1, (y1 + y2) / 2.0
    return [
        (x1 + zw * 0.25, y1),
        (x1 + zw * 0.75, y1),
        (x2, mid_y),
        (x1 + zw * 0.75, y2),
        (x1 + zw * 0.25, y2),
        (x1, mid_y),
    ]


def draw_grid_overlay(image: Image.Image, zones: list[Zone], overlay: str) -> Image.Image:
    """Ritar rutnät eller hexagonnät (A1–H6) med skarpa etiketter ovanpå kartbilden."""
    base = image.convert("RGBA")
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    w, h = base.size
    font = load_font(max(12, round(min(w, h) * 0.024)))
    stroke = (98, 224, 230, 165)
    is_hex = overlay == "hex"
    for zone in zones:
        if is_hex:
            pts = hex_polygon(zone, w, h)
            draw.polygon(pts, outline=stroke, width=max(1, round(w / 500)))
            tx, ty = (zone.left + zone.right) / 200.0 * w, (zone.top / 100.0) * h + 6
            anchor = "mt"
        else:
            x1, y1 = (zone.left / 100.0) * w, (zone.top / 100.0) * h
            x2, y2 = (zone.right / 100.0) * w, (zone.bottom / 100.0) * h
            draw.rectangle((x1, y1, x2, y2), outline=stroke, width=max(1, round(w / 500)))
            tx, ty = x1 + 6, y1 + 5
            anchor = "lt"
        draw.text(
            (tx, ty),
            zone.name,
            fill=(232, 242, 247, 235),
            font=font,
            anchor=anchor,
            stroke_width=2,
            stroke_fill=(6, 18, 29, 240),
        )
    return Image.alpha_composite(base, layer)


def render_builtin_backdrop(template: str, zones: list[Zone]) -> Image.Image:
    """Ritar en stilren mörk kartbakgrund (1000×800) som speglar spelets inbyggda kartmallar."""
    w, h = 1000, 800
    img = Image.new("RGBA", (w, h), (11, 22, 34, 255))
    draw = ImageDraw.Draw(img)

    # Diskret taktiskt bakgrundsrutnät
    for x in range(0, w + 1, 50):
        draw.line((x, 0, x, h), fill=(19, 38, 56, 255), width=1)
    for y in range(0, h + 1, 50):
        draw.line((0, y, w, y), fill=(19, 38, 56, 255), width=1)

    land_fill = (22, 52, 68, 255)
    land_edge = (98, 224, 230, 190)
    water = (12, 30, 44, 255)

    if template == "island":
        draw.ellipse((150, 95, 815, 720), fill=land_fill, outline=land_edge, width=3)
        draw.ellipse((890, 260, 1080, 620), fill=land_fill, outline=land_edge, width=2)
        draw.line((805, 425, 905, 425), fill=(232, 242, 247, 220), width=6)
    elif template == "coast":
        # Havet ligger till vänster (sea) och inlandet till höger (inland), som i CoastSvg.jsx.
        shore = [
            (350, 0),
            (355, 200),
            (365, 300),
            (440, 360),
            (440, 440),
            (362, 505),
            (350, 680),
            (345, 800),
        ]
        draw.polygon(
            shore + [(w, h), (w, 0)],
            fill=land_fill,
            outline=land_edge,
        )
        draw.line(shore, fill=land_edge, width=3)
    elif template == "city":
        draw.rounded_rectangle((70, 65, 930, 735), radius=26, fill=land_fill, outline=land_edge, width=3)
        draw.rectangle((610, 40, 675, 760), fill=water, outline=land_edge, width=2)
        draw.line((585, 400, 700, 400), fill=(232, 242, 247, 220), width=6)
    elif template == "border":
        draw.rectangle((70, 60, 930, 740), fill=land_fill, outline=land_edge, width=2)
        for y in range(70, 735, 28):
            draw.line((500, y, 500, min(y + 14, 735)), fill=land_edge, width=3)
        draw.rectangle((470, 385, 530, 415), fill=(11, 22, 34, 255), outline=(232, 242, 247, 220), width=2)
    elif template in ("blank", "hex"):
        return draw_grid_overlay(img, zones, template)

    # Zoner och namn för ö, kust, stad, gräns och rutnät
    font = load_font(22)
    for zone in zones:
        x1, y1 = (zone.left / 100.0) * w, (zone.top / 100.0) * h
        x2, y2 = (zone.right / 100.0) * w, (zone.bottom / 100.0) * h
        if template == "grid":
            draw.rectangle((x1 + 6, y1 + 6, x2 - 6, y2 - 6), fill=land_fill, outline=land_edge, width=2)
        else:
            draw.rectangle((x1, y1, x2, y2), outline=(98, 224, 230, 75), width=1)
        cx = (x1 + x2) / 2.0
        ty = y1 + 26 if template == "grid" else (y1 + y2) / 2.0 - 22
        draw.text(
            (cx, max(24, min(h - 24, ty))),
            zone.name,
            fill=(232, 242, 247, 240),
            font=font,
            anchor="mm",
            stroke_width=3,
            stroke_fill=(6, 18, 29, 240),
        )

    draw.rectangle((1, 1, w - 2, h - 2), outline=(36, 64, 90, 255), width=2)
    return img


def build_backdrop_png(block: MapBlock, map_images: dict[str, bytes] | None) -> tuple[bytes, float]:
    if block.map_image_id and map_images and block.map_image_id in map_images:
        img = Image.open(BytesIO(map_images[block.map_image_id])).convert("RGBA")
        if block.map_overlay in ("blank", "hex") and block.zones:
            img = draw_grid_overlay(img, block.zones, block.map_overlay)
    else:
        img = render_builtin_backdrop(block.map_template, block.zones)
    buf = BytesIO()
    img.convert("RGB").save(buf, format="PNG")
    return buf.getvalue(), img.width / img.height


def set_fill_alpha(shape: Any, alpha_percent: int) -> None:
    """Sätter transparens på en PowerPoint-forms fyllning (0–100 %)."""
    srgb = shape._element.find(f".//{{{DRAWING}}}solidFill/{{{DRAWING}}}srgbClr")
    if srgb is not None:
        alpha = etree.SubElement(srgb, f"{{{DRAWING}}}alpha")
        alpha.set("val", str(alpha_percent * 1000))


def add_line(
    page: Any,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: RGBColor,
    width_pt: float = 2.5,
    dashed: bool = False,
    arrow_end: bool = False,
) -> None:
    conn = page.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, px(x1), px(y1), px(x2), px(y2))
    conn.line.color.rgb = color
    conn.line.width = Pt(width_pt)
    if dashed:
        conn.line.dash_style = MSO_LINE.DASH
    conn.shadow.inherit = False
    if arrow_end:
        ln = conn._element.find(f".//{{{DRAWING}}}ln")
        if ln is not None:
            end = etree.SubElement(ln, f"{{{DRAWING}}}tailEnd")
            end.set("type", "triangle")
            end.set("w", "med")
            end.set("len", "med")


def add_badge(
    page: Any,
    cx: float,
    cy: float,
    text: str,
    border: RGBColor,
    dashed: bool = False,
    align_left: bool = False,
) -> None:
    w = max(56.0, min(210.0, len(text) * 7.4 + 18.0))
    h = 22.0
    left = cx if align_left else cx - w / 2.0
    top = cy - h / 2.0
    box = page.shapes.add_shape(MSO_SHAPE.RECTANGLE, px(left), px(top), px(w), px(h))
    box.fill.solid()
    box.fill.fore_color.rgb = NIGHT
    box.line.color.rgb = border
    box.line.width = Pt(1.25)
    if dashed:
        box.line.dash_style = MSO_LINE.DASH
    box.shadow.inherit = False
    tf = box.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = px(6)
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT if align_left else PP_ALIGN.CENTER
    run = p.add_run()
    run.text = text
    run.font.size = Pt(10)
    run.font.name = HEADING_FONT
    run.font.bold = True
    run.font.color.rgb = INK


def draw_annotation_shape(
    page: Any,
    item: MapAnnotation,
    map_x: float,
    map_y: float,
    map_w: float,
    map_h: float,
) -> None:
    x1 = map_x + (item.x1 / 100.0) * map_w
    y1 = map_y + (item.y1 / 100.0) * map_h
    x2 = map_x + (item.x2 / 100.0) * map_w
    y2 = map_y + (item.y2 / 100.0) * map_h
    color = rgb(item.color)

    if item.kind == "arrow":
        add_line(page, x1, y1, x2, y2, color, width_pt=3.0, arrow_end=True)
        lx, ly = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    elif item.kind == "line":
        add_line(page, x1, y1, x2, y2, color, width_pt=3.0, dashed=True)
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy)
        if dist > 4:
            tx, ty = (-dy / dist) * 10.0, (dx / dist) * 10.0
            add_line(page, x1 - tx, y1 - ty, x1 + tx, y1 + ty, color, width_pt=2.5)
            add_line(page, x2 - tx, y2 - ty, x2 + tx, y2 + ty, color, width_pt=2.5)
        lx, ly = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    elif item.kind == "circle":
        r = max(12.0, math.hypot(x2 - x1, y2 - y1))
        oval = page.shapes.add_shape(
            MSO_SHAPE.OVAL, px(x1 - r), px(y1 - r), px(r * 2.0), px(r * 2.0)
        )
        oval.fill.solid()
        oval.fill.fore_color.rgb = color
        set_fill_alpha(oval, 18)
        oval.line.color.rgb = color
        oval.line.width = Pt(2.5)
        oval.line.dash_style = MSO_LINE.DASH
        oval.shadow.inherit = False
        lx, ly = x1, max(map_y + 14.0, y1 - r - 12.0)
    else:  # cross
        s = 9.0
        add_line(page, x1 - s, y1 - s, x1 + s, y1 + s, color, width_pt=3.2)
        add_line(page, x1 + s, y1 - s, x1 - s, y1 + s, color, width_pt=3.2)
        lx, ly = x1, min(map_y + map_h - 14.0, y1 + 22.0)

    if item.label:
        add_badge(page, lx, ly, item.label, color)


def draw_token_shape(
    page: Any,
    token: Token,
    actor_color: str | None,
    map_x: float,
    map_y: float,
    map_w: float,
    map_h: float,
) -> None:
    tx = map_x + (token.x / 100.0) * map_w
    ty = map_y + (token.y / 100.0) * map_h
    fill_color = rgb(actor_color) if actor_color else NIGHT
    border_color = rgb(actor_color) if actor_color else INK

    diamond = page.shapes.add_shape(MSO_SHAPE.DIAMOND, px(tx - 7), px(ty - 7), px(14), px(14))
    diamond.fill.solid()
    diamond.fill.fore_color.rgb = fill_color
    diamond.line.color.rgb = WHITE
    diamond.line.width = Pt(1.5)
    diamond.shadow.inherit = False

    w = max(56.0, min(210.0, len(token.label) * 7.4 + 18.0))
    if token.x > 74:
        add_badge(page, tx - 11 - w, ty, token.label, border_color, dashed=not token.confirmed, align_left=True)
    else:
        add_badge(page, tx + 11, ty, token.label, border_color, dashed=not token.confirmed, align_left=True)


def draw_map_slide(
    page: Any, block: MapBlock, top: float, map_images: dict[str, bytes] | None = None
) -> None:
    """Ritar kartans bakgrundsbild och lägger taktiska ritningar + markörer som redigerbara former ovanpå."""
    png_bytes, ratio = build_backdrop_png(block, map_images)
    max_h = max(200.0, 650.0 - top)
    if BOX_WIDTH / max_h > ratio:
        map_h = max_h
        map_w = map_h * ratio
    else:
        map_w = BOX_WIDTH
        map_h = map_w / ratio
    map_x = BOX_LEFT + (BOX_WIDTH - map_w) / 2.0
    map_y = top + (max_h - map_h) / 2.0

    page.shapes.add_picture(BytesIO(png_bytes), px(map_x), px(map_y), width=px(map_w), height=px(map_h))

    # Ritningar ligger alltid under markörerna, precis som i appen.
    for annotation in block.annotations:
        draw_annotation_shape(page, annotation, map_x, map_y, map_w, map_h)

    actor_colors = {actor.id: actor.color for actor in block.actors}
    for token in block.tokens:
        draw_token_shape(
            page, token, actor_colors.get(token.actor_id), map_x, map_y, map_w, map_h
        )
