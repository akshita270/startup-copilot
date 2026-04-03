"""
Presentation Generator
Converts pitch deck JSON output from the pitch agent into a .pptx file
using python-pptx with a clean dark-theme professional design.
"""
import os
import asyncio
from typing import Optional
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

# ── Colour palette ────────────────────────────────────────────────────────────
C_BG        = RGBColor(0x0A, 0x0A, 0x0F)   # near-black background
C_CARD      = RGBColor(0x16, 0x16, 0x1F)   # card background
C_ACCENT    = RGBColor(0x7C, 0x3A, 0xED)   # purple accent
C_CYAN      = RGBColor(0x06, 0xB6, 0xD4)   # cyan secondary
C_WHITE     = RGBColor(0xFF, 0xFF, 0xFF)
C_LIGHT     = RGBColor(0xF1, 0xF0, 0xFF)
C_MUTED     = RGBColor(0xA8, 0xA4, 0xC0)
C_SUCCESS   = RGBColor(0x10, 0xB9, 0x81)

SLIDE_W = Inches(13.33)
SLIDE_H = Inches(7.5)

OUTPUT_DIR = Path("/tmp/pptx_output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _solid_fill(shape, color: RGBColor):
    fill = shape.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_rect(slide, left, top, width, height, color: RGBColor):
    shape = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        left, top, width, height,
    )
    _solid_fill(shape, color)
    shape.line.fill.background()
    return shape


def _add_textbox(
    slide,
    text: str,
    left, top, width, height,
    font_size: int = 18,
    bold: bool = False,
    color: RGBColor = C_LIGHT,
    align=PP_ALIGN.LEFT,
    italic: bool = False,
) -> None:
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = "Calibri"


def _set_slide_background(slide, color: RGBColor = C_BG):
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_accent_bar(slide, color: RGBColor = C_ACCENT):
    """Add a thin accent bar at the bottom of the slide."""
    _add_rect(slide, Inches(0), SLIDE_H - Inches(0.08), SLIDE_W, Inches(0.08), color)


def _add_slide_number(slide, number: int, total: int = 11):
    _add_textbox(
        slide,
        f"{number} / {total}",
        SLIDE_W - Inches(1.2),
        SLIDE_H - Inches(0.45),
        Inches(1),
        Inches(0.3),
        font_size=11,
        color=C_MUTED,
        align=PP_ALIGN.RIGHT,
    )


# ── Slide builders ────────────────────────────────────────────────────────────

def _build_cover_slide(prs: Presentation, slide_data: dict, startup_name: str, tagline: str):
    layout = prs.slide_layouts[6]  # blank
    slide = prs.slides.add_slide(layout)
    _set_slide_background(slide)

    # Gradient-like left accent bar
    _add_rect(slide, Inches(0), Inches(0), Inches(0.18), SLIDE_H, C_ACCENT)

    # Decorative circle top-right
    circle = slide.shapes.add_shape(
        9,  # oval
        SLIDE_W - Inches(3.5), -Inches(1.5), Inches(5), Inches(5),
    )
    fill = circle.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor(0x1A, 0x0A, 0x3E)
    circle.line.fill.background()

    # Startup name
    _add_textbox(slide, startup_name, Inches(0.6), Inches(2.0), Inches(9), Inches(1.2),
                 font_size=52, bold=True, color=C_WHITE, align=PP_ALIGN.LEFT)

    # Tagline
    _add_textbox(slide, tagline, Inches(0.6), Inches(3.3), Inches(9), Inches(0.7),
                 font_size=22, color=C_MUTED, align=PP_ALIGN.LEFT)

    # Points (contact etc.)
    points = slide_data.get("key_points", [])
    if len(points) > 2:
        _add_textbox(slide, points[2], Inches(0.6), Inches(4.4), Inches(8), Inches(0.5),
                     font_size=14, color=C_CYAN)

    _add_accent_bar(slide, C_ACCENT)
    _add_slide_number(slide, 1)


def _build_content_slide(prs: Presentation, slide_data: dict, slide_num: int):
    layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(layout)
    _set_slide_background(slide)

    title = slide_data.get("title", "")
    points = slide_data.get("key_points", [])
    notes = slide_data.get("speaker_notes", "")

    # Title bar
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(1.15), C_CARD)
    _add_rect(slide, Inches(0), Inches(1.1), SLIDE_W, Inches(0.05), C_ACCENT)
    _add_textbox(slide, title, Inches(0.45), Inches(0.25), Inches(11), Inches(0.75),
                 font_size=30, bold=True, color=C_WHITE)
    _add_textbox(slide, f"{slide_num:02d}", Inches(12.4), Inches(0.25), Inches(0.8), Inches(0.6),
                 font_size=28, bold=True, color=C_ACCENT, align=PP_ALIGN.RIGHT)

    # Bullet points as cards
    start_y = Inches(1.4)
    card_h = Inches(0.82)
    gap = Inches(0.12)
    for i, point in enumerate(points[:5]):
        y = start_y + i * (card_h + gap)
        _add_rect(slide, Inches(0.4), y, SLIDE_W - Inches(0.8), card_h, C_CARD)
        # Bullet dot
        _add_rect(slide, Inches(0.55), y + Inches(0.3), Inches(0.12), Inches(0.12), C_ACCENT)
        _add_textbox(slide, str(point), Inches(0.85), y + Inches(0.1),
                     SLIDE_W - Inches(1.5), Inches(0.65),
                     font_size=17, color=C_LIGHT)

    # Speaker notes
    if notes:
        note_slide = slide.notes_slide
        tf = note_slide.notes_text_frame
        tf.text = notes

    _add_accent_bar(slide, C_CYAN)
    _add_slide_number(slide, slide_num)


def _build_metrics_slide(prs: Presentation, slide_data: dict, slide_num: int):
    layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(layout)
    _set_slide_background(slide)

    title = slide_data.get("title", "")
    points = slide_data.get("key_points", [])
    notes = slide_data.get("speaker_notes", "")

    # Title bar
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(1.15), C_CARD)
    _add_rect(slide, Inches(0), Inches(1.1), SLIDE_W, Inches(0.05), C_CYAN)
    _add_textbox(slide, title, Inches(0.45), Inches(0.25), Inches(11), Inches(0.75),
                 font_size=30, bold=True, color=C_WHITE)

    # Metric cards — up to 3
    card_w = Inches(3.8)
    card_h = Inches(3.2)
    positions = [Inches(0.4), Inches(4.75), Inches(9.1)]

    colors = [C_ACCENT, C_CYAN, C_SUCCESS]

    for i, point in enumerate(points[:3]):
        x = positions[i]
        y = Inches(1.55)

        # Card background
        _add_rect(slide, x, y, card_w, card_h, C_CARD)
        # Top color stripe
        _add_rect(slide, x, y, card_w, Inches(0.18), colors[i % 3])

        # Split point into label : value if ":" present
        if ":" in str(point):
            label, _, value = str(point).partition(":")
        else:
            label = f"Metric {i+1}"
            value = str(point)

        _add_textbox(slide, value.strip(), x + Inches(0.2), y + Inches(0.4),
                     card_w - Inches(0.4), Inches(1.2),
                     font_size=28, bold=True, color=colors[i % 3], align=PP_ALIGN.CENTER)
        _add_textbox(slide, label.strip(), x + Inches(0.2), y + Inches(1.7),
                     card_w - Inches(0.4), Inches(0.5),
                     font_size=14, color=C_MUTED, align=PP_ALIGN.CENTER)

    if notes:
        note_slide = slide.notes_slide
        tf = note_slide.notes_text_frame
        tf.text = notes

    _add_accent_bar(slide)
    _add_slide_number(slide, slide_num)


def _build_table_slide(prs: Presentation, slide_data: dict, slide_num: int):
    """Competitive landscape — simple checklist style."""
    _build_content_slide(prs, slide_data, slide_num)


def _build_timeline_slide(prs: Presentation, slide_data: dict, slide_num: int):
    layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(layout)
    _set_slide_background(slide)

    title = slide_data.get("title", "")
    points = slide_data.get("key_points", [])
    notes = slide_data.get("speaker_notes", "")

    # Title bar
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(1.15), C_CARD)
    _add_rect(slide, Inches(0), Inches(1.1), SLIDE_W, Inches(0.05), C_SUCCESS)
    _add_textbox(slide, title, Inches(0.45), Inches(0.25), Inches(11), Inches(0.75),
                 font_size=30, bold=True, color=C_WHITE)

    # Horizontal timeline bar
    _add_rect(slide, Inches(0.6), Inches(3.9), SLIDE_W - Inches(1.2), Inches(0.06), C_MUTED)

    # Milestone nodes
    node_x_positions = [Inches(1.0), Inches(4.5), Inches(8.0), Inches(11.5)]
    node_colors = [C_ACCENT, C_CYAN, C_SUCCESS, C_ACCENT]

    for i, point in enumerate(points[:4]):
        x = node_x_positions[i] if i < len(node_x_positions) else Inches(1.0 + i * 3.5)
        # Node circle
        circle = slide.shapes.add_shape(9, x - Inches(0.18), Inches(3.72), Inches(0.36), Inches(0.36))
        _solid_fill(circle, node_colors[i % 4])
        circle.line.fill.background()

        # Label above
        _add_textbox(slide, str(point), x - Inches(1.2), Inches(2.5), Inches(2.4), Inches(1.2),
                     font_size=13, color=C_LIGHT, align=PP_ALIGN.CENTER)

        # Step number below
        _add_textbox(slide, f"Step {i+1}", x - Inches(0.6), Inches(4.2), Inches(1.2), Inches(0.4),
                     font_size=12, color=C_MUTED, align=PP_ALIGN.CENTER)

    if notes:
        note_slide = slide.notes_slide
        tf = note_slide.notes_text_frame
        tf.text = notes

    _add_accent_bar(slide, C_SUCCESS)
    _add_slide_number(slide, slide_num)


def _build_team_slide(prs: Presentation, slide_data: dict, slide_num: int):
    _build_content_slide(prs, slide_data, slide_num)


def _build_cta_slide(prs: Presentation, slide_data: dict, slide_num: int, startup_name: str = ""):
    layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(layout)
    _set_slide_background(slide)

    title = slide_data.get("title", "The Ask")
    points = slide_data.get("key_points", [])
    notes = slide_data.get("speaker_notes", "")

    # Full-width gradient-style header
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(2.0), C_ACCENT)
    _add_textbox(slide, title, Inches(0.5), Inches(0.4), Inches(12), Inches(1.1),
                 font_size=38, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

    for i, point in enumerate(points[:4]):
        y = Inches(2.4) + i * Inches(0.95)
        _add_rect(slide, Inches(0.5), y, SLIDE_W - Inches(1.0), Inches(0.78), C_CARD)
        _add_rect(slide, Inches(0.5), y, Inches(0.08), Inches(0.78), C_CYAN)
        _add_textbox(slide, str(point), Inches(0.75), y + Inches(0.1),
                     SLIDE_W - Inches(1.4), Inches(0.6),
                     font_size=18, color=C_LIGHT)

    # CTA text
    _add_textbox(slide, startup_name, Inches(0.5), Inches(6.8), SLIDE_W - Inches(1.0), Inches(0.4),
                 font_size=14, color=C_MUTED, align=PP_ALIGN.CENTER, italic=True)

    if notes:
        note_slide = slide.notes_slide
        tf = note_slide.notes_text_frame
        tf.text = notes

    _add_accent_bar(slide, C_ACCENT)
    _add_slide_number(slide, slide_num)


# ── Main generator ────────────────────────────────────────────────────────────

LAYOUT_BUILDERS = {
    "cover":    _build_cover_slide,
    "content":  _build_content_slide,
    "metrics":  _build_metrics_slide,
    "table":    _build_table_slide,
    "timeline": _build_timeline_slide,
    "team":     _build_team_slide,
    "cta":      _build_cta_slide,
}


async def generate_presentation(
    pitch_data: dict,
    synthesis_data: Optional[dict],
    run_id: str,
) -> str:
    """
    Generates a .pptx file and returns the file path.
    Runs the sync python-pptx work in a thread pool.
    """
    def _build():
        prs = Presentation()
        prs.slide_width  = SLIDE_W
        prs.slide_height = SLIDE_H

        slides = pitch_data.get("slides", [])
        startup_name = pitch_data.get("deck_title", "Startup").split("—")[0].strip()
        tagline = ""

        # Try to get tagline from synthesis
        if synthesis_data:
            tagline = synthesis_data.get("one_pager", {}).get("headline", "")

        total = len(slides)

        for slide_data in slides:
            layout = slide_data.get("layout", "content")
            num = slide_data.get("slide_number", 1)

            if layout == "cover":
                _build_cover_slide(prs, slide_data, startup_name, tagline or slide_data.get("key_points", [""])[0])
            elif layout == "cta":
                _build_cta_slide(prs, slide_data, num, startup_name)
            elif layout == "metrics":
                _build_metrics_slide(prs, slide_data, num)
            elif layout == "timeline":
                _build_timeline_slide(prs, slide_data, num)
            else:
                _build_content_slide(prs, slide_data, num)

        out_path = OUTPUT_DIR / f"pitch_{run_id}.pptx"
        prs.save(str(out_path))
        return str(out_path)

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _build)
