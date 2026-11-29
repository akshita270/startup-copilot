"""
PDF Generator - StartupAI
Generates a clean, professional multi-page PDF startup brief
from all agent outputs using reportlab.
"""
import asyncio
from pathlib import Path
from typing import Optional

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white, black
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT

# ── Unicode > ASCII sanitizer ─────────────────────────────────────────────────

_REPLACEMENTS = [
    ("-", "-"),   # em dash
    ("–", "-"),   # en dash
    ("•", "*"),   # bullet
    (">", ">"),   # right arrow
    ("←", "<"),   # left arrow
    (".", "."),   # middle dot
    ("×", "x"),   # multiplication sign
    ("’", "'"),   # right single quote
    ("‘", "'"),   # left single quote
    ("“", '"'),   # left double quote
    ("”", '"'),   # right double quote
    ("…", "..."), # ellipsis
    ("*", "*"),   # star
    ("✓", "v"),   # check mark
    ("®", "(R)"), # registered
    ("™", "(TM)"),# trademark
]

# Strip any char above U+00FF (covers all emojis and exotic unicode)
def _sanitize(text: str) -> str:
    if not isinstance(text, str):
        text = str(text)
    for src, dst in _REPLACEMENTS:
        text = text.replace(src, dst)
    return "".join(c if ord(c) <= 0x00FF else "" for c in text)


# ── Colour palette ────────────────────────────────────────────────────────────
C_BG        = HexColor("#0A0A0F")
C_CARD      = HexColor("#16161F")
C_ACCENT    = HexColor("#7C3AED")
C_CYAN      = HexColor("#06B6D4")
C_WHITE     = HexColor("#FFFFFF")
C_LIGHT     = HexColor("#F1F0FF")
C_MUTED     = HexColor("#A8A4C0")
C_BORDER    = HexColor("#2A2A3A")
C_SUCCESS   = HexColor("#10B981")
C_WARNING   = HexColor("#F59E0B")
C_ERROR     = HexColor("#EF4444")
C_DARK_PURPLE = HexColor("#1A0A3E")

OUTPUT_DIR = Path("/tmp/pdf_output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PAGE_W, PAGE_H = A4
MARGIN = 20 * mm


# ── Style helpers ─────────────────────────────────────────────────────────────

def make_styles():
    base = getSampleStyleSheet()

    styles = {
        "cover_title": ParagraphStyle(
            "cover_title",
            fontName="Helvetica-Bold",
            fontSize=36,
            textColor=C_WHITE,
            leading=44,
            spaceAfter=8,
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub",
            fontName="Helvetica",
            fontSize=14,
            textColor=C_MUTED,
            leading=20,
            spaceAfter=4,
        ),
        "section_heading": ParagraphStyle(
            "section_heading",
            fontName="Helvetica-Bold",
            fontSize=18,
            textColor=C_ACCENT,
            leading=24,
            spaceBefore=16,
            spaceAfter=8,
        ),
        "sub_heading": ParagraphStyle(
            "sub_heading",
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=C_LIGHT,
            leading=16,
            spaceBefore=8,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "body",
            fontName="Helvetica",
            fontSize=10,
            textColor=C_MUTED,
            leading=16,
            spaceAfter=6,
        ),
        "body_light": ParagraphStyle(
            "body_light",
            fontName="Helvetica",
            fontSize=10,
            textColor=C_LIGHT,
            leading=16,
            spaceAfter=4,
        ),
        "label": ParagraphStyle(
            "label",
            fontName="Helvetica-Bold",
            fontSize=8,
            textColor=C_MUTED,
            leading=12,
            spaceAfter=2,
            letterSpacing=1,
        ),
        "metric_value": ParagraphStyle(
            "metric_value",
            fontName="Helvetica-Bold",
            fontSize=22,
            textColor=C_ACCENT,
            leading=28,
            spaceAfter=2,
        ),
        "bullet": ParagraphStyle(
            "bullet",
            fontName="Helvetica",
            fontSize=10,
            textColor=C_MUTED,
            leading=16,
            leftIndent=12,
            spaceAfter=3,
            bulletIndent=0,
            bulletFontName="Helvetica",
            bulletFontSize=10,
            bulletColor=C_ACCENT,
        ),
        "tag": ParagraphStyle(
            "tag",
            fontName="Helvetica-Bold",
            fontSize=9,
            textColor=C_CYAN,
            leading=12,
            spaceAfter=2,
        ),
        "page_num": ParagraphStyle(
            "page_num",
            fontName="Helvetica",
            fontSize=9,
            textColor=C_MUTED,
            leading=12,
            alignment=TA_RIGHT,
        ),
        "slide_num": ParagraphStyle(
            "slide_num",
            fontName="Helvetica-Bold",
            fontSize=28,
            textColor=C_ACCENT,
            leading=34,
        ),
        "slide_title": ParagraphStyle(
            "slide_title",
            fontName="Helvetica-Bold",
            fontSize=16,
            textColor=C_LIGHT,
            leading=22,
            spaceAfter=6,
        ),
        "notes": ParagraphStyle(
            "notes",
            fontName="Helvetica-Oblique",
            fontSize=9,
            textColor=C_MUTED,
            leading=14,
            spaceAfter=4,
        ),
    }
    return styles


def dark_background(canvas, doc):
    """Draw dark background on every page."""
    canvas.saveState()
    canvas.setFillColor(C_BG)
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    # Bottom accent bar
    canvas.setFillColor(C_ACCENT)
    canvas.rect(0, 0, PAGE_W, 3, fill=1, stroke=0)

    # Page number top-right
    canvas.setFillColor(C_MUTED)
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - 12 * mm,
                           f"Page {doc.page}")
    canvas.restoreState()


def hr(color=C_BORDER, thickness=0.5):
    return HRFlowable(
        width="100%",
        thickness=thickness,
        color=color,
        spaceAfter=8,
        spaceBefore=4,
    )


def spacer(h=8):
    return Spacer(1, h * mm)


def card_table(rows, col_widths, style_extra=None):
    """Build a dark-card styled table."""
    base_style = [
        ("BACKGROUND", (0, 0), (-1, -1), C_CARD),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [C_CARD, HexColor("#1C1C28")]),
        ("TEXTCOLOR", (0, 0), (-1, -1), C_LIGHT),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("LEADING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.3, C_BORDER),
        ("ROUNDEDCORNERS", [4, 4, 4, 4]),
    ]
    if style_extra:
        base_style.extend(style_extra)
    t = Table(rows, colWidths=col_widths)
    t.setStyle(TableStyle(base_style))
    return t


# ── Section builders ──────────────────────────────────────────────────────────

def build_cover(idea: dict, synthesis: dict, styles: dict) -> list:
    elems = []
    one_pager = synthesis.get("one_pager", {}) if synthesis else {}

    elems.append(spacer(20))

    # Accent line
    elems.append(HRFlowable(width="100%", thickness=3, color=C_ACCENT,
                             spaceAfter=16, spaceBefore=0))

    elems.append(Paragraph(_sanitize(idea.get("name", "Startup Blueprint")), styles["cover_title"]))
    elems.append(Paragraph(
        _sanitize(one_pager.get("headline", idea.get("tagline", ""))), styles["cover_sub"]
    ))
    elems.append(spacer(6))
    elems.append(Paragraph(
        f'Domain: {_sanitize(idea.get("category", "Tech"))}  .  Generated by StartupAI',
        styles["label"]
    ))
    elems.append(spacer(10))
    elems.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER,
                             spaceAfter=12, spaceBefore=0))

    # Executive summary
    exec_summary = synthesis.get("executive_summary", "") if synthesis else ""
    if exec_summary:
        elems.append(Paragraph("EXECUTIVE SUMMARY", styles["label"]))
        elems.append(Paragraph(_sanitize(exec_summary), styles["body_light"]))

    elems.append(PageBreak())
    return elems


def build_market_section(market: dict, styles: dict) -> list:
    if not market:
        return []
    elems = []
    elems.append(Paragraph("Market Research", styles["section_heading"]))
    elems.append(hr(C_ACCENT, 1))

    # TAM / SAM / SOM cards
    tam = market.get("tam", {})
    sam = market.get("sam", {})
    som = market.get("som", {})

    usable_w = PAGE_W - 2 * MARGIN
    col_w = usable_w / 3

    rows = [[
        Paragraph(f'<font color="#7C3AED"><b>{tam.get("value","-")}</b></font><br/>'
                  f'<font size="8" color="#A8A4C0">TAM</font>', styles["body_light"]),
        Paragraph(f'<font color="#06B6D4"><b>{sam.get("value","-")}</b></font><br/>'
                  f'<font size="8" color="#A8A4C0">SAM</font>', styles["body_light"]),
        Paragraph(f'<font color="#10B981"><b>{som.get("value","-")}</b></font><br/>'
                  f'<font size="8" color="#A8A4C0">SOM</font>', styles["body_light"]),
    ]]
    elems.append(card_table(rows, [col_w, col_w, col_w]))
    elems.append(spacer(4))

    # Opportunity summary
    opp = market.get("opportunity_summary", "")
    if opp:
        elems.append(Paragraph("MARKET OPPORTUNITY", styles["label"]))
        elems.append(Paragraph(_sanitize(opp), styles["body"]))
        elems.append(spacer(2))

    # Trends
    trends = market.get("market_trends", [])
    if trends:
        elems.append(Paragraph("KEY MARKET TRENDS", styles["label"]))
        trend_rows = []
        for t in trends:
            impact = t.get("impact", "")
            impact_color = "#EF4444" if impact == "High" else "#F59E0B" if impact == "Medium" else "#10B981"
            trend_rows.append([
                Paragraph(f'<b>{t.get("trend","")}</b>', styles["body_light"]),
                Paragraph(t.get("description", ""), styles["body"]),
                Paragraph(f'<font color="{impact_color}"><b>{impact}</b></font>', styles["body_light"]),
            ])
        elems.append(card_table(trend_rows,
                                [usable_w * 0.25, usable_w * 0.6, usable_w * 0.15]))
        elems.append(spacer(4))

    # Pain points
    pain_points = market.get("pain_points", [])
    if pain_points:
        elems.append(Paragraph("KEY PAIN POINTS", styles["label"]))
        for p in pain_points:
            sev = p.get("severity", "")
            sev_color = "#EF4444" if sev == "High" else "#F59E0B"
            elems.append(Paragraph(
                f'<font color="{sev_color}">*</font>  <b>{p.get("point","")}</b>  '
                f'<font size="9" color="#A8A4C0">- {p.get("current_solution","")}</font>',
                styles["bullet"]
            ))

    elems.append(PageBreak())
    return elems


def build_competitor_section(competitor: dict, styles: dict) -> list:
    if not competitor:
        return []
    elems = []
    elems.append(Paragraph("Competitor Analysis", styles["section_heading"]))
    elems.append(hr(C_CYAN, 1))

    usable_w = PAGE_W - 2 * MARGIN

    # Positioning
    pos = competitor.get("positioning_recommendation", {})
    if pos:
        elems.append(Paragraph("RECOMMENDED POSITIONING", styles["label"]))
        elems.append(Paragraph(
            f'<font color="#8B5CF6"><b>{pos.get("strategy","")}</b></font>  -  {pos.get("rationale","")}',
            styles["body_light"]
        ))
        diffs = pos.get("key_differentiators", [])
        if diffs:
            elems.append(Paragraph(
                "  .  ".join(f'<font color="#06B6D4">{d}</font>' for d in diffs),
                styles["tag"]
            ))
        elems.append(spacer(3))

    # Competitors table
    comps = competitor.get("competitors", [])
    if comps:
        elems.append(Paragraph("COMPETITOR LANDSCAPE", styles["label"]))
        header = [
            Paragraph("<b>Company</b>", styles["sub_heading"]),
            Paragraph("<b>Pricing</b>", styles["sub_heading"]),
            Paragraph("<b>Strengths</b>", styles["sub_heading"]),
            Paragraph("<b>Weaknesses</b>", styles["sub_heading"]),
        ]
        rows = [header]
        for c in comps:
            strengths = "\n".join(f"• {s}" for s in c.get("strengths", [])[:2])
            weaknesses = "\n".join(f"• {w}" for w in c.get("weaknesses", [])[:2])
            rows.append([
                Paragraph(f'<b>{c.get("name","")}</b><br/>'
                          f'<font size="8" color="#A8A4C0">{c.get("funding","")}</font>',
                          styles["body_light"]),
                Paragraph(c.get("pricing", "-"), styles["body"]),
                Paragraph(strengths, styles["body"]),
                Paragraph(weaknesses, styles["body"]),
            ])
        elems.append(card_table(
            rows,
            [usable_w * 0.22, usable_w * 0.18, usable_w * 0.30, usable_w * 0.30],
            style_extra=[
                ("BACKGROUND", (0, 0), (-1, 0), C_ACCENT),
                ("TEXTCOLOR", (0, 0), (-1, 0), C_WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]
        ))

    # Gap
    gap = competitor.get("competitive_gap", {})
    if gap:
        elems.append(spacer(4))
        elems.append(Paragraph("MARKET GAP", styles["label"]))
        elems.append(Paragraph(_sanitize(gap.get("description", "")), styles["body"]))
        for g in gap.get("gap_areas", []):
            elems.append(Paragraph(f">  {g}", styles["bullet"]))

    elems.append(PageBreak())
    return elems


def build_revenue_section(revenue: dict, styles: dict) -> list:
    if not revenue:
        return []
    elems = []
    elems.append(Paragraph("Revenue Model", styles["section_heading"]))
    elems.append(hr(C_WARNING, 1))

    usable_w = PAGE_W - 2 * MARGIN

    # Recommendation
    rec = revenue.get("recommended_model", "")
    rationale = revenue.get("recommendation_rationale", "")
    if rec:
        elems.append(Paragraph(
            f'Recommended: <font color="#F59E0B"><b>{rec}</b></font>',
            styles["sub_heading"]
        ))
        if rationale:
            elems.append(Paragraph(_sanitize(rationale), styles["body"]))
        elems.append(spacer(3))

    # Revenue models
    models = revenue.get("models", [])
    for m in models:
        is_rec = m.get("name", "") == rec
        name_color = "#F59E0B" if is_rec else "#F1F0FF"
        elems.append(Paragraph(
            f'<font color="{name_color}"><b>{m.get("name","")}</b></font>'
            + (' * Recommended' if is_rec else ''),
            styles["sub_heading"]
        ))
        elems.append(Paragraph(_sanitize(m.get("description", "")), styles["body"]))

        # Tiers
        tiers = m.get("pricing_example", {}).get("tiers", [])
        if tiers:
            tier_rows = [[
                Paragraph("<b>Tier</b>", styles["label"]),
                Paragraph("<b>Price</b>", styles["label"]),
                Paragraph("<b>Features</b>", styles["label"]),
            ]]
            for t in tiers:
                feats = ", ".join(t.get("features", [])[:3])
                tier_rows.append([
                    Paragraph(t.get("tier", ""), styles["body_light"]),
                    Paragraph(f'<b>{t.get("price","")}</b>', styles["body_light"]),
                    Paragraph(feats, styles["body"]),
                ])
            elems.append(card_table(
                tier_rows,
                [usable_w * 0.2, usable_w * 0.15, usable_w * 0.65],
                style_extra=[
                    ("BACKGROUND", (0, 0), (-1, 0), C_DARK_PURPLE),
                    ("TEXTCOLOR", (0, 0), (-1, 0), C_MUTED),
                ]
            ))
        elems.append(spacer(3))

    # Revenue projections
    proj = revenue.get("revenue_projections", {})
    unit = revenue.get("unit_economics", {})
    if proj or unit:
        elems.append(Paragraph("PROJECTIONS & UNIT ECONOMICS", styles["label"]))
        proj_rows = [[
            Paragraph("<b>Year</b>", styles["label"]),
            Paragraph("<b>Customers</b>", styles["label"]),
            Paragraph("<b>MRR</b>", styles["label"]),
            Paragraph("<b>ARR</b>", styles["label"]),
        ]]
        for yr_key, yr_label in [("year1", "Year 1"), ("year2", "Year 2"), ("year3", "Year 3")]:
            d = proj.get(yr_key, {})
            proj_rows.append([
                Paragraph(yr_label, styles["body_light"]),
                Paragraph(str(d.get("customers", "-")), styles["body"]),
                Paragraph(d.get("mrr", "-"), styles["body"]),
                Paragraph(f'<b>{d.get("arr","-")}</b>', styles["body_light"]),
            ])
        elems.append(card_table(proj_rows, [usable_w * 0.15] * 4))

        if unit:
            elems.append(spacer(3))
            econ_row = [[
                Paragraph(f'CAC: <b>{unit.get("cac_estimate","-")}</b>', styles["body_light"]),
                Paragraph(f'LTV: <b>{unit.get("ltv_estimate","-")}</b>', styles["body_light"]),
                Paragraph(f'LTV:CAC: <b>{unit.get("ltv_cac_ratio","-")}</b>', styles["body_light"]),
                Paragraph(f'Payback: <b>{unit.get("payback_period","-")}</b>', styles["body_light"]),
            ]]
            elems.append(card_table(econ_row, [usable_w / 4] * 4))

    elems.append(PageBreak())
    return elems


def build_mvp_section(mvp: dict, styles: dict) -> list:
    if not mvp:
        return []
    elems = []
    elems.append(Paragraph("MVP Plan", styles["section_heading"]))
    elems.append(hr(C_SUCCESS, 1))

    usable_w = PAGE_W - 2 * MARGIN

    # Core features
    features = mvp.get("core_features_v1", [])
    if features:
        elems.append(Paragraph("V1 CORE FEATURES", styles["label"]))
        feat_rows = [[
            Paragraph("<b>Feature</b>", styles["label"]),
            Paragraph("<b>Description</b>", styles["label"]),
            Paragraph("<b>Priority</b>", styles["label"]),
        ]]
        for f in features:
            prio_color = "#EF4444" if f.get("priority") == "Must Have" else "#F59E0B"
            feat_rows.append([
                Paragraph(f'<b>{f.get("feature","")}</b>', styles["body_light"]),
                Paragraph(f.get("description", ""), styles["body"]),
                Paragraph(
                    f'<font color="{prio_color}"><b>{f.get("priority","")}</b></font>',
                    styles["body"]
                ),
            ])
        elems.append(card_table(
            feat_rows,
            [usable_w * 0.25, usable_w * 0.55, usable_w * 0.20],
            style_extra=[
                ("BACKGROUND", (0, 0), (-1, 0), C_DARK_PURPLE),
            ]
        ))
        elems.append(spacer(4))

    # Tech stack
    tech = mvp.get("tech_stack", {})
    if tech:
        elems.append(Paragraph("RECOMMENDED TECH STACK", styles["label"]))
        tech_rows = []
        for layer, val in tech.items():
            if isinstance(val, dict):
                tech_rows.append([
                    Paragraph(layer.replace("_", " ").upper(), styles["label"]),
                    Paragraph(f'<font color="#06B6D4"><b>{val.get("technology","")}</b></font>',
                              styles["body_light"]),
                    Paragraph(val.get("reason", ""), styles["body"]),
                ])
        if tech_rows:
            elems.append(card_table(
                tech_rows,
                [usable_w * 0.18, usable_w * 0.22, usable_w * 0.60]
            ))
        elems.append(spacer(4))

    # Timeline
    timeline = mvp.get("timeline", [])
    if timeline:
        elems.append(Paragraph("12-WEEK TIMELINE", styles["label"]))
        for t in timeline:
            deliverables = "  .  ".join(t.get("deliverables", []))
            elems.append(Paragraph(
                f'<font color="#7C3AED"><b>{t.get("week","")}</b></font>  '
                f'<b>{t.get("milestone","")}</b>  '
                f'<font size="9" color="#A8A4C0">{deliverables}</font>',
                styles["body_light"]
            ))

    # Team roles
    roles = mvp.get("team_roles", [])
    if roles:
        elems.append(spacer(3))
        elems.append(Paragraph("TEAM ROLES NEEDED", styles["label"]))
        role_rows = []
        for r in roles:
            resp = ", ".join(r.get("responsibilities", [])[:2])
            role_rows.append([
                Paragraph(f'<b>{r.get("role","")}</b>', styles["body_light"]),
                Paragraph(
                    f'<font color="#06B6D4">{r.get("type","")}</font>',
                    styles["body"]
                ),
                Paragraph(resp, styles["body"]),
            ])
        elems.append(card_table(
            role_rows,
            [usable_w * 0.30, usable_w * 0.20, usable_w * 0.50]
        ))

    elems.append(PageBreak())
    return elems


def build_synthesis_section(synthesis: dict, styles: dict) -> list:
    if not synthesis:
        return []
    elems = []
    elems.append(Paragraph("Startup Brief", styles["section_heading"]))
    elems.append(hr(C_ACCENT, 1))

    usable_w = PAGE_W - 2 * MARGIN

    one_pager = synthesis.get("one_pager", {})
    if one_pager:
        sections = [
            ("THE PROBLEM",    one_pager.get("the_problem", "")),
            ("THE SOLUTION",   one_pager.get("the_solution", "")),
            ("WHY NOW",        one_pager.get("why_now", "")),
            ("BUSINESS MODEL", one_pager.get("business_model", "")),
            ("TRACTION GOAL",  one_pager.get("traction_goal", "")),
            ("THE ASK",        one_pager.get("ask", "")),
        ]
        for label, text in sections:
            if text:
                rows = [[
                    Paragraph(label, styles["label"]),
                    Paragraph(text, styles["body_light"]),
                ]]
                elems.append(card_table(rows, [usable_w * 0.22, usable_w * 0.78]))
                elems.append(spacer(2))

    # Startup score
    score = synthesis.get("startup_score", {})
    if score:
        elems.append(spacer(4))
        elems.append(Paragraph("STARTUP SCORE", styles["label"]))
        overall = score.get("overall", 0)
        score_color = "#10B981" if overall >= 80 else "#F59E0B" if overall >= 60 else "#EF4444"
        dims = [
            ("Market Opportunity",  score.get("market_opportunity", 0)),
            ("Execution Difficulty", score.get("execution_difficulty", 0)),
            ("Competitive Moat",    score.get("competitive_moat", 0)),
            ("Revenue Potential",   score.get("revenue_potential", 0)),
        ]
        score_rows = [[
            Paragraph(
                f'<font color="{score_color}" size="28"><b>{overall}</b></font>'
                f'<font color="#A8A4C0" size="12">/100</font>',
                styles["body_light"]
            ),
            Paragraph(
                "<br/>".join(
                    f'<b>{d[0]}:</b> <font color="{("#10B981" if d[1]>=80 else "#F59E0B" if d[1]>=60 else "#EF4444")}">{d[1]}</font>'
                    for d in dims
                ),
                styles["body"]
            ),
            Paragraph(_sanitize(score.get("commentary", "")), styles["body"]),
        ]]
        elems.append(card_table(score_rows, [usable_w * 0.18, usable_w * 0.32, usable_w * 0.50]))
        elems.append(spacer(4))

    # Next steps
    next_steps = synthesis.get("next_steps", [])
    if next_steps:
        elems.append(Paragraph("NEXT STEPS", styles["label"]))
        for i, s in enumerate(next_steps, 1):
            prio_color = "#EF4444" if s.get("priority") == "Immediate" else "#F59E0B" if s.get("priority") == "Short-term" else "#10B981"
            elems.append(Paragraph(
                f'<font color="{prio_color}"><b>{i}.</b></font>  {s.get("step","")}  '
                f'<font size="9" color="#A8A4C0">({s.get("priority","")} . {s.get("owner","")})</font>',
                styles["bullet"]
            ))

    elems.append(PageBreak())
    return elems


def build_pitch_section(pitch: dict, styles: dict) -> list:
    if not pitch:
        return []
    elems = []
    elems.append(Paragraph("Pitch Deck Outline", styles["section_heading"]))
    elems.append(hr(HexColor("#EC4899"), 1))

    usable_w = PAGE_W - 2 * MARGIN
    slides = pitch.get("slides", [])

    LAYOUT_COLORS = {
        "cover":    "#7C3AED",
        "content":  "#06B6D4",
        "metrics":  "#10B981",
        "table":    "#F59E0B",
        "timeline": "#8B5CF6",
        "team":     "#EC4899",
        "cta":      "#EF4444",
    }

    for slide in slides:
        num    = slide.get("slide_number", "")
        title  = slide.get("title", "")
        layout = slide.get("layout", "content")
        points = slide.get("key_points", [])
        notes  = slide.get("speaker_notes", "")
        color  = LAYOUT_COLORS.get(layout, "#7C3AED")

        slide_rows = [[
            Paragraph(
                f'<font color="{color}"><b>{str(num).zfill(2)}</b></font>',
                styles["slide_num"]
            ),
            [
                Paragraph(f'<b>{title}</b>', styles["slide_title"]),
                Paragraph(
                    "  .  ".join(str(p) for p in points[:3]),
                    styles["body"]
                ),
                Paragraph(
                    f'<i><font color="#A8A4C0"> {notes}</font></i>' if notes else "",
                    styles["notes"]
                ),
            ],
        ]]
        elems.append(card_table(
            slide_rows,
            [usable_w * 0.10, usable_w * 0.90]
        ))
        elems.append(spacer(2))

    return elems


# ── Main generator ────────────────────────────────────────────────────────────

async def generate_pdf(
    agent_outputs: dict,
    selected_idea: dict,
    run_id: str,
) -> str:
    """
    Generates a complete startup brief PDF and returns the file path.
    """
    def _build():
        out_path = OUTPUT_DIR / f"startup_brief_{run_id}.pdf"
        doc = SimpleDocTemplate(
            str(out_path),
            pagesize=A4,
            leftMargin=MARGIN,
            rightMargin=MARGIN,
            topMargin=MARGIN + 5 * mm,
            bottomMargin=MARGIN,
        )

        styles  = make_styles()
        story   = []

        market     = agent_outputs.get("market_research", {})
        competitor = agent_outputs.get("competitor", {})
        revenue    = agent_outputs.get("revenue_model", {})
        mvp        = agent_outputs.get("mvp_plan", {})
        synthesis  = agent_outputs.get("synthesis", {})
        pitch      = agent_outputs.get("pitch_deck", {})

        story += build_cover(selected_idea, synthesis, styles)
        story += build_market_section(market, styles)
        story += build_competitor_section(competitor, styles)
        story += build_revenue_section(revenue, styles)
        story += build_mvp_section(mvp, styles)
        story += build_synthesis_section(synthesis, styles)
        story += build_pitch_section(pitch, styles)

        doc.build(story, onFirstPage=dark_background, onLaterPages=dark_background)
        return str(out_path)

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _build)
