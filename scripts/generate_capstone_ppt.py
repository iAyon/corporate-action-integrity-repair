"""
Generates the Columbia Capstone Final Presentation (.pptx) using the exact
Obsidian Charcoal (#0C0D0F) + Electric Yellow (#F4E626) + Dark Slate Card
design language of the reference Nimble WebRouter presentation deck.
"""

import os
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls

ASSETS_DIR = Path("data/output/ppt_assets")
OUT_PPTX = Path("Corporate_Action_Integrity_Capstone_Presentation.pptx")

# Exact Nimble Deck Palette
BG_DARK = RGBColor(0x0C, 0x0D, 0x0F)
CARD_BG = RGBColor(0x14, 0x16, 0x1D)
CARD_HEADER = RGBColor(0x1B, 0x1E, 0x28)
CARD_BORDER = RGBColor(0x2A, 0x2E, 0x3B)
YELLOW = RGBColor(0xF4, 0xE6, 0x26)
WHITE = RGBColor(0xF8, 0xFA, 0xFC)
MUTED = RGBColor(0x9C, 0xA3, 0xAF)
DIM_GRAY = RGBColor(0x6B, 0x72, 0x80)
SLATE_BAR = RGBColor(0x5E, 0x64, 0x72)
ORANGE = RGBColor(0xF9, 0x73, 0x16)
BLACK = RGBColor(0x0C, 0x0D, 0x0F)

FONT_HERO = "Inter Medium"
FONT_SEMI = "Inter SemiBold"
FONT_SANS = "Inter"
FONT_MONO = "Cascadia Mono"


def new_deck() -> Presentation:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


def set_solid_bg(slide, color=BG_DARK):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_bg_image(slide, img_path: Path):
    if img_path.exists():
        pic = slide.shapes.add_picture(str(img_path), Inches(0), Inches(0), width=Inches(13.333), height=Inches(7.5))
        # Ensure picture sits at index 0
        sp_tree = slide.shapes._spTree
        sp_tree.remove(pic._element)
        sp_tree.insert(2, pic._element)


def add_slide_num(slide, num: int):
    tb = slide.shapes.add_textbox(Inches(12.3), Inches(6.95), Inches(0.75), Inches(0.35))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r = p.add_run()
    r.text = str(num)
    r.font.name = FONT_SANS
    r.font.size = Pt(11)
    r.font.color.rgb = DIM_GRAY


def apply_tracking(run, spc_val: int):
    if spc_val != 0:
        run._r.get_or_add_rPr().set("spc", str(spc_val))


def add_title(slide, text: str, top=0.45, size=32, align=PP_ALIGN.CENTER):
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(top), Inches(12.233), Inches(0.75))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = FONT_HERO
    r.font.size = Pt(size)
    r.font.bold = False
    r.font.color.rgb = WHITE
    apply_tracking(r, -80)
    return tb


def add_rect(slide, x, y, w, h, fill_color=CARD_BG, border_color=CARD_BORDER, border_pt=1.0, dashed=False):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill_color is not None:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
    else:
        shape.fill.background()
    if border_color is not None:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
        if dashed:
            ln = shape.line._get_or_add_ln()
            ln.append(parse_xml(f'<a:prstDash {nsdecls("a")} val="dash"/>'))
    else:
        shape.line.fill.background()
    return shape


def add_text(slide, x, y, w, h, text, size=14, color=WHITE, bold=False, font=FONT_SANS, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, tracking=0):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    use_font = FONT_SEMI if (bold and font == FONT_SANS) else font
    r.font.name = use_font
    r.font.size = Pt(size)
    r.font.bold = False if (use_font in (FONT_HERO, FONT_SEMI)) else bold
    r.font.color.rgb = color
    if tracking:
        apply_tracking(r, tracking)
    return tb


def add_line(slide, x1, y1, x2, y2, color=CARD_BORDER, width_pt=1.2, dashed=False):
    conn = slide.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    conn.line.color.rgb = color
    conn.line.width = Pt(width_pt)
    if dashed:
        ln = conn.line._get_or_add_ln()
        ln.append(parse_xml(f'<a:prstDash {nsdecls("a")} val="dash"/>'))
    return conn


# =========================================================================
# SLIDE BUILDERS (14 Slides Matching Nimble Deck Motifs)
# =========================================================================

def slide_01_cover(prs: Presentation):
    """Page 1 Motif: Vertical yellow-striped bottom glow, 2-tone Hero Title, left yellow bar."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_bg_image(s, ASSETS_DIR / "bg_stripes_bottom.png")

    tb = s.shapes.add_textbox(Inches(0.85), Inches(2.05), Inches(11.5), Inches(2.1))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.line_spacing = 1.02
    r1 = p1.add_run()
    r1.text = "Corporate Action Integrity"
    r1.font.name = FONT_HERO
    r1.font.size = Pt(52)
    r1.font.bold = False
    r1.font.color.rgb = WHITE
    apply_tracking(r1, -150)

    p2 = tf.add_paragraph()
    p2.line_spacing = 1.02
    r2 = p2.add_run()
    r2.text = "& Historical Repair"
    r2.font.name = FONT_HERO
    r2.font.size = Pt(52)
    r2.font.bold = False
    r2.font.color.rgb = YELLOW
    apply_tracking(r2, -150)

    add_text(
        s, 0.85, 4.08, 10.5, 0.6,
        "Filtering market noise and aligning historical SEC timelines for Intrinio",
        size=19, color=MUTED, tracking=-20
    )

    # Bottom-left speaker attribution with crisp vertical yellow bar
    add_rect(s, 0.88, 5.75, 0.055, 0.62, fill_color=YELLOW, border_color=None)
    add_text(s, 1.08, 5.72, 7.5, 0.35, "Ayon Roy & Yining", size=15, color=WHITE, bold=True)
    add_text(s, 1.08, 6.02, 7.5, 0.35, "Columbia University Capstone  |  Sponsor: Intrinio", size=13, color=MUTED)
    add_slide_num(s, 1)


def slide_02_provocation(prs: Presentation):
    """Page 3 Motif: Centered dark radial glow with bold white/yellow punchline."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_bg_image(s, ASSETS_DIR / "bg_radial_glow.png")

    tb = s.shapes.add_textbox(Inches(1.0), Inches(2.45), Inches(11.333), Inches(1.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.line_spacing = 1.05
    r1 = p1.add_run()
    r1.text = "Catching bad corporate actions is"
    r1.font.name = FONT_HERO
    r1.font.size = Pt(46)
    r1.font.bold = False
    r1.font.color.rgb = WHITE
    apply_tracking(r1, -130)

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.line_spacing = 1.05
    r2a = p2.add_run()
    r2a.text = "easy! "
    r2a.font.name = FONT_HERO
    r2a.font.size = Pt(46)
    r2a.font.bold = False
    r2a.font.color.rgb = WHITE
    apply_tracking(r2a, -130)

    r2b = p2.add_run()
    r2b.text = "...right?"
    r2b.font.name = FONT_HERO
    r2b.font.size = Pt(46)
    r2b.font.bold = False
    r2b.font.color.rgb = YELLOW
    apply_tracking(r2b, -130)

    add_text(
        s, 1.5, 4.35, 10.333, 0.6,
        "Let’s break down what happened across 14,187 Intrinio anomaly candidates",
        size=18, color=MUTED, align=PP_ALIGN.CENTER
    )
    add_slide_num(s, 2)


def slide_03_five_failure_modes(prs: Presentation):
    """Page 4 Motif: Yellow top node branching to 5 wireframe failure cards."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Five failure modes distorting financial history", top=0.55)

    # Top hero yellow node
    hero = add_rect(s, 4.86, 1.65, 3.6, 0.72, fill_color=YELLOW, border_color=None)
    add_text(s, 4.86, 1.65, 3.6, 0.72, "Intrinio Price Lake (20 Files)",
             size=16, color=BLACK, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Connector trunk & horizontal bus
    add_line(s, 6.66, 2.37, 6.66, 3.05, color=DIM_GRAY, width_pt=1.0)
    centers = [1.75, 4.20, 6.66, 9.12, 11.58]
    add_line(s, centers[0], 3.05, centers[-1], 3.05, color=DIM_GRAY, width_pt=1.0)

    cards = [
        ("Missed Splits", "Price drops 50% overnight;\nSPLIT_RATIO stays 1.0", "50% cliff"),
        ("Ticker Reuse", "Old delisted ticker mapped\nto modern unrelated company", "76% wrong"),
        ("Penny Noise", "$0.51 <-> $1.00 bounces mimic\nforward & reverse splits", "8 opposite"),
        ("Stale Names", "DB retains SEC formerName\npast rename / M&A date", "172 stale"),
        ("Audit Bloat", "No-op validation checks\ncounted as DB mutations", "281 no-ops"),
    ]

    for idx, (cx, (hdr, desc, badge)) in enumerate(zip(centers, cards)):
        add_line(s, cx, 3.05, cx, 3.55, color=DIM_GRAY, width_pt=1.0)
        # Small yellow square node dot
        add_rect(s, cx - 0.05, 3.50, 0.10, 0.10, fill_color=YELLOW, border_color=None)

        card_x = cx - 1.08
        add_text(s, card_x, 3.72, 2.16, 0.40, hdr, size=18, color=WHITE, bold=True, align=PP_ALIGN.CENTER)

        # Mini dark wireframe box inside
        add_rect(s, card_x, 4.22, 2.16, 1.25, fill_color=CARD_BG, border_color=CARD_BORDER, border_pt=1.0)
        add_rect(s, card_x + 0.14, 4.38, 1.88, 0.34, fill_color=CARD_HEADER, border_color=YELLOW, border_pt=0.8)
        add_text(s, card_x + 0.14, 4.38, 1.88, 0.34, badge, size=12, color=YELLOW, bold=True,
                 font=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_rect(s, card_x + 0.14, 4.86, 1.40, 0.10, fill_color=CARD_BORDER, border_color=None)
        add_rect(s, card_x + 0.14, 5.06, 1.75, 0.10, fill_color=CARD_BORDER, border_color=None)
        add_rect(s, card_x + 0.14, 5.26, 1.05, 0.10, fill_color=CARD_BORDER, border_color=None)

        add_text(s, card_x - 0.05, 5.65, 2.26, 0.8, desc, size=12.5, color=MUTED, align=PP_ALIGN.CENTER)

    add_slide_num(s, 3)


def slide_04_inherited_noise(prs: Presentation):
    """Page 7 Motif: Left failure loop diagram + Right dark terminal with escalating orange bars."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Naive heuristics: false splits, wrong companies", top=0.55)

    # Left feedback loop
    add_rect(s, 1.35, 1.95, 2.6, 0.68, fill_color=YELLOW, border_color=None)
    add_text(s, 1.35, 1.95, 2.6, 0.68, "14,187 Flagged Cases", size=15, color=BLACK, bold=True,
             align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_line(s, 2.65, 2.63, 2.65, 3.15, color=DIM_GRAY, width_pt=1.2)
    add_rect(s, 1.35, 3.15, 2.6, 0.65, fill_color=CARD_BG, border_color=CARD_BORDER)
    add_text(s, 1.35, 3.15, 2.6, 0.65, "ticker_lookup()", size=14, color=WHITE, font=FONT_MONO,
             align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_line(s, 2.65, 3.80, 2.65, 4.30, color=DIM_GRAY, width_pt=1.2)
    add_rect(s, 1.35, 4.30, 2.6, 0.65, fill_color=CARD_BG, border_color=CARD_BORDER)
    add_text(s, 1.35, 4.30, 2.6, 0.65, "1day_ratio_check()", size=14, color=WHITE, font=FONT_MONO,
             align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Loop-back right line
    add_line(s, 3.95, 4.62, 4.35, 4.62, color=DIM_GRAY, width_pt=1.0)
    add_line(s, 4.35, 4.62, 4.35, 2.28, color=DIM_GRAY, width_pt=1.0)
    add_line(s, 4.35, 2.28, 3.95, 2.28, color=DIM_GRAY, width_pt=1.0)
    add_text(s, 4.42, 3.25, 0.85, 0.4, "repeat", size=11, color=DIM_GRAY, font=FONT_MONO)

    add_line(s, 2.65, 4.95, 2.65, 5.55, color=ORANGE, width_pt=1.3, dashed=True)
    add_text(s, 1.15, 5.65, 3.0, 0.45, "Corrupts backtests & links", size=14, color=ORANGE, bold=True,
             font=FONT_MONO, align=PP_ALIGN.CENTER)

    # Right dark terminal box with escalating orange noise bars
    add_rect(s, 5.35, 1.95, 7.15, 4.25, fill_color=CARD_BG, border_color=CARD_BORDER)
    add_rect(s, 5.35, 1.95, 7.15, 0.48, fill_color=CARD_HEADER, border_color=CARD_BORDER)
    add_text(s, 5.55, 1.97, 6.8, 0.44, "baseline diagnostics  ·  sponsor benchmark audit", size=12.5,
             color=MUTED, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE)

    bars = [
        ("01  no_op_audit_bloat", 2.0, RGBColor(0x52, 0x58, 0x66), "281 / 519 (54%)"),
        ("02  bounced_bad_prints", 2.7, RGBColor(0x8A, 0x52, 0x30), "684 flash bounces"),
        ("03  random_price_drift", 3.3, RGBColor(0xB8, 0x58, 0x22), "1,106 drifts"),
        ("04  split_false_alarms", 4.1, ORANGE, "75% split noise"),
        ("05  wrong_ticker_reuse", 4.45, ORANGE, "76% wrong links"),
    ]
    y0 = 2.65
    for idx, (lbl, w_bar, b_col, tag) in enumerate(bars):
        yy = y0 + idx * 0.62
        add_text(s, 5.55, yy, 2.85, 0.35, lbl, size=12, color=MUTED, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE)
        add_rect(s, 8.35, yy + 0.08, w_bar * 0.68, 0.22, fill_color=b_col, border_color=None)
        add_text(s, 8.45 + w_bar * 0.68, yy, 2.2, 0.35, tag, size=11, color=ORANGE if b_col == ORANGE else MUTED,
                 font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE)

    add_text(s, 5.35, 6.32, 7.15, 0.35,
             "Synthetic 'com_cik_...' keys also failed foreign-key validation",
             size=12.5, color=DIM_GRAY, font=FONT_MONO, align=PP_ALIGN.RIGHT)
    add_slide_num(s, 4)


def slide_05_without_vs_with(prs: Presentation):
    """Page 11 Motif: Without a temporal engine vs. With our calibrated engine (code cards)."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Guess with heuristics, or verify temporally", top=0.50)

    # Left Column Header
    add_text(s, 0.85, 1.55, 5.6, 0.4, "Without temporal & persistence checks", size=16, color=WHITE, bold=True)

    left_cards = [
        ("split_heuristic", "naive ratio check",
         'if 0.42 <= (close / prev_close) <= 0.58:\n    propose("2:1 split")  # fires on flashes & <$1'),
        ("company_lookup", "today's SEC tickers only",
         'cik = sec_current_tickers.get(ticker)\n# 76% error on recycled tickers (CART->Instacart)'),
        ("audit_logger", "bloat counter",
         'applied += 1  # even when old_val == new_val'),
    ]
    for i, (tag_l, tag_r, code_txt) in enumerate(left_cards):
        yy = 2.02 + i * 1.58
        add_rect(s, 0.85, yy, 5.65, 1.40, fill_color=CARD_BG, border_color=CARD_BORDER)
        add_rect(s, 0.85, yy, 5.65, 0.36, fill_color=CARD_HEADER, border_color=CARD_BORDER)
        add_text(s, 0.98, yy, 2.5, 0.36, tag_l, size=11.5, color=WHITE, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE)
        add_text(s, 3.6, yy, 2.75, 0.36, tag_r, size=11, color=DIM_GRAY, font=FONT_MONO, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)
        add_text(s, 0.98, yy + 0.44, 5.4, 0.90, code_txt, size=11, color=MUTED, font=FONT_MONO)

    # Right Column Header
    add_text(s, 6.85, 1.55, 5.6, 0.4, "With Calibrated Integrity Engine", size=16, color=WHITE, bold=True)
    add_rect(s, 6.85, 2.02, 5.65, 3.72, fill_color=CARD_BG, border_color=CARD_BORDER)
    add_rect(s, 6.85, 2.02, 5.65, 0.38, fill_color=CARD_HEADER, border_color=CARD_BORDER)
    # Iconic Yellow 2pt Top Border
    add_rect(s, 6.85, 2.02, 5.65, 0.045, fill_color=YELLOW, border_color=None)
    add_text(s, 6.98, 2.04, 2.8, 0.36, "candidate_resolver.py", size=11.5, color=WHITE, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE)
    add_text(s, 9.6, 2.04, 2.75, 0.36, "v1.2 · calibrated", size=11, color=YELLOW, font=FONT_MONO, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)

    right_code = (
        "# 1. Splits: 20d post-event median horizon\n"
        "held = abs(median(close[t+1:t+21]) - close) <= 0.20*close\n"
        "reject if price < $1.00 or +/-5d split or div_offset\n\n"
        "# 2. Companies: SEC formerNames + trading dates\n"
        "match = verify_temporal_entity_match(\n"
        "    db_name, [min_date, max_date], sec_former_names[from..to]\n"
        ")\n\n"
        "# 3. Patching: strict non-noop mutation tracking\n"
        "WHERE action IN ('create','update') AND old IS DISTINCT FROM new"
    )
    add_text(s, 7.0, 2.52, 5.35, 3.1, right_code, size=11, color=WHITE, font=FONT_MONO)
    add_text(s, 6.85, 5.88, 5.65, 0.4, "persistence, formerNames, date overlap -> automatic",
             size=12, color=DIM_GRAY, font=FONT_MONO)
    add_slide_num(s, 5)


def slide_06_benchmark_table(prs: Presentation):
    """Page 12 Motif: Clean dark comparison table comparing Inherited vs Calibrated Engine."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Same data: baseline vs. calibrated engine", top=0.50)

    # Column Headers
    add_text(s, 1.0, 1.65, 4.5, 0.5, "14,187 flagged cases  ·  20 parquet files", size=12, color=DIM_GRAY, font=FONT_MONO)
    add_text(s, 6.2, 1.48, 2.8, 0.65, "Inherited\nHeuristic", size=15, color=MUTED, bold=True)
    add_text(s, 9.4, 1.48, 3.0, 0.65, "Calibrated Engine\n(+ SEC formerNames)", size=15, color=WHITE, bold=True)

    rows = [
        ("plausible missed splits", "3,522", "877  (~908 benchmark)"),
        ("ticker-reuse / era blocks", "0", "252 blocked"),
        ("historical CIKs recovered", "41", "3,993 CIKs"),
        ("no-op audit inflation", "281 / 519", "0 (separated)"),
        ("full-lake scan latency", "timeout (Pandas)", "2.11s (Polars)"),
        ("automated test coverage", "none", "23 / 23 passing"),
    ]

    for i, (metric, before, after) in enumerate(rows):
        yy = 2.25 + i * 0.72
        add_line(s, 1.0, yy, 12.3, yy, color=CARD_BORDER, width_pt=0.8)
        add_text(s, 1.0, yy + 0.14, 4.8, 0.48, metric, size=14, color=MUTED, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE)
        add_text(s, 6.2, yy + 0.08, 2.8, 0.56, before, size=20 if len(before) < 12 else 16,
                 color=DIM_GRAY, bold=True, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE)
        add_text(s, 9.4, yy + 0.08, 3.2, 0.56, after, size=20 if len(after) < 15 else 17,
                 color=YELLOW, bold=True, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE)

    add_line(s, 1.0, 2.25 + len(rows) * 0.72, 12.3, 2.25 + len(rows) * 0.72, color=CARD_BORDER, width_pt=0.8)
    add_text(s, 1.0, 6.72, 11.3, 0.35,
             "Independent sponsor benchmark (~908 missed splits)  ·  39,520 Parquet securities  ·  995,055 SEC entities",
             size=11.5, color=DIM_GRAY, font=FONT_MONO, align=PP_ALIGN.CENTER)
    add_slide_num(s, 6)


def slide_07_hatched_lift(prs: Presentation):
    """Page 13 Motif: Dark horizontal lift chart with diagonal yellow hatching."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Temporal alignment + persistence lifts every metric", top=0.55)
    add_text(s, 1.0, 1.28, 11.333, 0.35, "14,187 flagged anomalies  ·  19,441 DB securities audited",
             size=13, color=MUTED, font=FONT_MONO, align=PP_ALIGN.CENTER)

    chart_path = ASSETS_DIR / "chart_lift_bars.png"
    if chart_path.exists():
        s.shapes.add_picture(str(chart_path), Inches(1.0), Inches(1.85), width=Inches(11.333))

    add_text(s, 1.0, 6.68, 11.333, 0.35,
             "*Recall measured across historical SEC-reporting issuers; 3,501 unsponsored foreign OTCs preserved unlinked.",
             size=11, color=DIM_GRAY, font=FONT_MONO, align=PP_ALIGN.CENTER)
    add_slide_num(s, 7)


def slide_08_methodology_pillars(prs: Presentation):
    """Page 9 Motif: 3 Cards with Yellow top bars + mapping arrows + dashed bottom guardrail strip."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Calibrated rules eliminate false alarms", top=0.50)

    pillars = [
        ("1 · real split or noise?", "20-Day Persistence", [
            ("post median holds", "within 20% [t+1..t+21]"),
            ("penny stock noise", "reject if close < $1.00"),
            ("nearby action", "suppress +/-5d duplicate"),
            ("dividend drop", "excuse P_{t-1}-Div ≈ P_t"),
        ]),
        ("2 · right issuer era?", "Temporal formerNames", [
            ("history interval", "match SEC [from..to]"),
            ("trading dates", "overlap [min..max]"),
            ("name similarity", ">=0.75 (or >=0.90 exact)"),
            ("entity guard", "block LP vs Inc link"),
        ]),
        ("3 · true DB mutation?", "Strict Audit Control", [
            ("patch filter", "action IN create/update"),
            ("no-op filter", "old IS DISTINCT FROM new"),
            ("price continuity", "recalc ADJ_FACTOR back"),
            ("audit table", "columbia.applied_patches"),
        ]),
    ]

    xs = [0.85, 4.82, 8.79]
    for idx, (x, (kicker, heading, rows)) in enumerate(zip(xs, pillars)):
        add_rect(s, x, 1.75, 3.68, 3.95, fill_color=CARD_BG, border_color=CARD_BORDER)
        add_rect(s, x, 1.75, 3.68, 0.045, fill_color=YELLOW, border_color=None)
        add_text(s, x + 0.22, 1.92, 3.24, 0.30, kicker, size=11.5, color=YELLOW, font=FONT_MONO)
        add_text(s, x + 0.22, 2.25, 3.24, 0.45, heading, size=20, color=WHITE, bold=True)

        for r_idx, (lhs, rhs) in enumerate(rows):
            ry = 2.90 + r_idx * 0.65
            add_line(s, x + 0.22, ry, x + 3.46, ry, color=CARD_BORDER, width_pt=0.7)
            tb = s.shapes.add_textbox(Inches(x + 0.22), Inches(ry + 0.08), Inches(3.24), Inches(0.45))
            tf = tb.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            r1 = p.add_run()
            r1.text = f"{lhs} → "
            r1.font.name = FONT_SANS
            r1.font.size = Pt(12.5)
            r1.font.color.rgb = MUTED
            r2 = p.add_run()
            r2.text = rhs
            r2.font.name = FONT_MONO
            r2.font.size = Pt(12)
            r2.font.bold = True
            r2.font.color.rgb = WHITE

        if idx < 2:
            add_text(s, x + 3.68, 3.45, 0.29, 0.4, "→", size=18, color=DIM_GRAY, align=PP_ALIGN.CENTER)

    # Dashed bottom constraint banner
    add_rect(s, 0.85, 6.05, 11.62, 0.62, fill_color=None, border_color=DIM_GRAY, border_pt=1.0, dashed=True)
    add_text(
        s, 0.85, 6.05, 11.62, 0.62,
        "confidence calibration: dynamic empirical score [0.70 .. 0.98] + 23/23 unit tests before any mutation",
        size=13, color=MUTED, font=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )
    add_slide_num(s, 8)


def slide_09_architecture(prs: Presentation):
    """Page 14 Motif: End-to-End routed architecture node diagram."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "The end-to-end integrity repair architecture", top=0.55)

    def node(x, y, w, h, tag, sub_tag, title, body, highlight=False, dashed=False):
        border = YELLOW if highlight else (DIM_GRAY if dashed else CARD_BORDER)
        add_rect(s, x, y, w, h, fill_color=CARD_BG, border_color=border, border_pt=1.5 if highlight else 1.0, dashed=dashed)
        add_text(s, x + 0.12, y + 0.08, w * 0.5, 0.25, tag, size=10.5, color=YELLOW, bold=True, font=FONT_MONO)
        add_text(s, x + w * 0.45, y + 0.08, w * 0.5, 0.25, sub_tag, size=10.5, color=DIM_GRAY, font=FONT_MONO, align=PP_ALIGN.RIGHT)
        add_text(s, x + 0.12, y + 0.36, w - 0.24, 0.35, title, size=13.5, color=WHITE, bold=True)
        add_text(s, x + 0.12, y + 0.72, w - 0.24, h - 0.80, body, size=11.5, color=MUTED)

    # Col 1: Inputs
    node(0.65, 2.25, 2.35, 2.15, "LAKE", "20 parquet", "Price History", "39,520 securities\n1987 - 2026 OHLCV\n14,053 unique CIKs")
    add_line(s, 3.00, 2.90, 3.45, 2.35, color=DIM_GRAY)
    add_line(s, 3.00, 3.65, 3.45, 4.30, color=DIM_GRAY)

    # Col 2: Engines
    node(3.45, 1.75, 2.55, 1.30, "SPLITS", "Polars 2.1s", "20d Persistence", "Evaluates median[t+1:t+21]\nFilters 75% noise -> 877")
    node(3.45, 3.65, 2.55, 1.30, "SEC EDGAR", "995k CIKs", "formerNames Store", "1.06M name intervals\nTrading-date alignment")
    node(3.45, 5.30, 2.55, 1.15, "AUDIT", "19,441 CIKs", "Rename/Merger Check", "6,520 DB discrepancies", dashed=True)

    add_line(s, 6.00, 2.40, 6.45, 3.25, color=DIM_GRAY)
    add_line(s, 6.00, 4.30, 6.45, 3.55, color=DIM_GRAY)

    # Col 3: Staging & Review
    node(6.45, 2.65, 2.60, 1.50, "RDS PG", "columbia.*", "Staging & Fixes", "proposed_fixes (14,187)\nsec_rename_merger_audit")
    add_line(s, 4.72, 4.95, 4.72, 5.30, color=DIM_GRAY, dashed=True)
    add_line(s, 9.05, 3.15, 9.50, 2.80, color=DIM_GRAY)
    add_line(s, 9.05, 3.65, 9.50, 4.55, color=DIM_GRAY)

    # Col 4: Output & UI
    node(9.50, 2.10, 3.15, 1.40, "STEWARD UI", "Streamlit", "6-Tab Review Cockpit", "SEC 8-K mining & M&A\nApprove / Export CSV", highlight=True)
    node(9.50, 3.85, 3.15, 1.40, "PATCH ETL", "apply_patches", "Lake Patch Engine", "ADJ_FACTOR backward recalc\ncolumbia.applied_patches")

    add_text(s, 6.45, 5.65, 6.20, 0.85,
             "──  verified production path     ---  cross-check discrepancy audit",
             size=11.5, color=DIM_GRAY, font=FONT_MONO)
    add_slide_num(s, 9)


def slide_10_gil_vs_mara(prs: Presentation):
    """Dark-theme Split Verification Visual: GIL persistent shift vs MARA tick oscillation."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "20-day persistence vs. tick oscillation noise", top=0.50)

    chart_path = ASSETS_DIR / "chart_gil_vs_mara_dark.png"
    if chart_path.exists():
        s.shapes.add_picture(str(chart_path), Inches(0.85), Inches(1.55), width=Inches(11.63))

    # Bottom Insight Strip
    add_rect(s, 0.85, 5.90, 11.63, 0.85, fill_color=CARD_BG, border_color=YELLOW, border_pt=1.0)
    add_text(
        s, 1.05, 5.95, 11.23, 0.75,
        "Calibration insight: On GIL (2007-05-25), price halved from $68.45 to $34.54 and held at $35.31 median, "
        "while +/-5d check also uncovered a 1-day shifted SPLIT_RATIO=0.5 row on 2007-05-29 — isolating 877 high-conviction leads.",
        size=13, color=WHITE, valign=MSO_ANCHOR.MIDDLE
    )
    add_slide_num(s, 10)


def slide_11_sec_former_names(prs: Presentation):
    """Page 6 Motif: Three-panel dark showcase for SEC formerNames & DB Audit."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "SEC formerNames + trading dates audit DB", top=0.50)

    panels = [
        ("CIK0001326801.json (META)",
         '{\n  "name": "Meta Platforms, Inc.",\n  "formerNames": [{\n    "name": "Facebook Inc",\n    "from": "2005-05-06",\n    "to":   "2021-10-27"\n  }]\n}',
         [
             ("Temporal match (Facebook)", "2012..2021 aligns [from..to]"),
             ("Archive span parsed", "995,055 SEC CIK entities"),
             ("Synced to AWS RDS", "16,539 CIKs / 29,545 names"),
         ]),
        ("Missing Company Recovery",
         '{\n  "recovered_ciks": 3993,\n  "via_former_names": 134,\n  "blocked_reuse": 252\n}',
         [
             ("PAR (3par Inc)", "-> CIK 0001408501 (1.00)"),
             ("RA (Reckson) / SUN / REX", "-> real historical CIKs"),
             ("CART (Carolina Trust)", "-> blocked vs Maplebear"),
         ]),
        ("Intrinio DB Audit (19,441)",
         '{\n  "stale_former_name": 172,\n  "cik_name_mismatch": 833,\n  "during_sec_rename": 3948\n}',
         [
             ("ATSR / ADK (stale name)", "Traded past SEC rename"),
             ("SPDV / PRSRU (mismatch)", "Wrong CIK / SPAC transition"),
             ("Verified clean snapshots", "12,893 aligned cleanly"),
         ]),
    ]

    xs = [0.75, 4.82, 8.89]
    for x, (hdr, code_json, rows) in zip(xs, panels):
        # Top JSON Box
        add_rect(s, x, 1.55, 3.70, 2.30, fill_color=CARD_BG, border_color=CARD_BORDER)
        add_rect(s, x, 1.55, 3.70, 0.40, fill_color=CARD_HEADER, border_color=CARD_BORDER)
        add_rect(s, x, 1.55, 3.70, 0.04, fill_color=YELLOW, border_color=None)
        add_text(s, x + 0.12, 1.57, 3.45, 0.36, hdr, size=11.5, color=WHITE, bold=True, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE)
        add_text(s, x + 0.14, 2.02, 3.42, 1.75, code_json, size=10.5, color=YELLOW, font=FONT_MONO)

        # Bottom Findings Box
        add_rect(s, x, 4.02, 3.70, 2.55, fill_color=CARD_BG, border_color=CARD_BORDER)
        for j, (t_top, t_sub) in enumerate(rows):
            ry = 4.18 + j * 0.78
            add_text(s, x + 0.15, ry, 3.40, 0.30, t_top, size=12, color=WHITE, bold=True, font=FONT_MONO)
            add_text(s, x + 0.15, ry + 0.28, 3.40, 0.36, t_sub, size=11.5, color=MUTED)

    add_slide_num(s, 11)


def slide_12_stress_tests(prs: Presentation):
    """Page 8 Motif: 6-Card Stress-Test Grid + Operational Deliverables Footer."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Stress-tested across edge cases — ready today", top=0.50)

    # Banner
    add_rect(s, 0.85, 1.50, 11.63, 0.72, fill_color=CARD_BG, border_color=YELLOW, border_pt=1.2)
    add_text(s, 0.85, 1.50, 11.63, 0.72,
             "data/output/benchmark_verdicts.json  ·  programmatically generated from AWS RDS",
             size=13, color=YELLOW, bold=True, font=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    grid = [
        ("CART / AAC", "Ticker Reuse Blocked", "Carolina Trust vs Maplebear\nsimilarity 0.07 -> unlinked\n252 collisions prevented"),
        ("AACG (2021-02-04)", "Volatility Spike", "10.5x overnight move\nflagged general_price_volatility\nzero false split created"),
        ("ASFI (2018-03-01)", "Special Dividend", "$5.30 payout explains drop\n($9.80 -> $4.85)\nverified_no_change"),
        ("TTF (2015-01-16)", "Fund Distribution", "$2.81 payout (30.1% close)\nvalid_fund_capital_distribution\nno mutation needed"),
        ("REX (1987..2017)", "Delisted Entity Linked", "Virexx Medical Corp\nmatched SEC CIK 0001275011\nsimilarity 1.00 -> approved"),
        ("APTFF (2026-03-04)", "Foreign Pink Sheet", "AP (Thailand) 1 price day\nforeign_otc_unregistered\ncorrectly left unlinked"),
    ]

    for i, (tk, title, desc) in enumerate(grid):
        col = i % 3
        row = i // 3
        x = 0.85 + col * 3.96
        y = 2.48 + row * 1.98
        add_rect(s, x, y, 3.70, 1.78, fill_color=CARD_BG, border_color=CARD_BORDER)
        add_text(s, x + 0.18, y + 0.14, 3.34, 0.30, tk, size=12, color=YELLOW, bold=True, font=FONT_MONO)
        add_text(s, x + 0.18, y + 0.44, 3.34, 0.35, title, size=15, color=WHITE, bold=True)
        add_text(s, x + 0.18, y + 0.84, 3.34, 0.85, desc, size=12, color=MUTED)

    add_text(s, 0.85, 6.62, 11.63, 0.38,
             "Deliverables live today: calibrated Python pipeline · 6-tab Streamlit cockpit · RDS audit tables · 23/23 passing tests",
             size=12, color=DIM_GRAY, font=FONT_MONO, align=PP_ALIGN.CENTER)
    add_slide_num(s, 12)


def slide_13_lessons_and_phase2(prs: Presentation):
    """Page 17 Motif: Big Yellow Numbers 1, 2, 3 cards with Yellow top bars for Phase 2."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Next semester: legal proof & live guards", top=0.50)

    add_text(
        s, 0.85, 1.38, 11.63, 0.42,
        "Lessons established:  never match on current tickers alone  ·  reject <$1 jumps  ·  separate no-op audits",
        size=13, color=MUTED, font=FONT_MONO, align=PP_ALIGN.CENTER
    )

    cards = [
        ("1", "Automate Form 8-K/6-K\nLegal Verification",
         "Mine SEC filing text for the 877 split candidates & 172 stale renames to hit >=95% zero-touch execution."),
        ("2", "M&A, Spinoff & Rename\nAuto-Patching",
         "Resolve the 833 CIK/name mismatches & 3,948 rename events in sec_rename_merger_audit via Form 25 / DEFM14A."),
        ("3", "Real-Time Nightly\nIngestion Guard",
         "Deploy 20d persistence + dividend-offset rules into Intrinio's daily pipeline before client distribution."),
    ]

    xs = [0.85, 4.82, 8.79]
    for x, (num, title, desc) in zip(xs, cards):
        add_rect(s, x, 2.05, 3.68, 4.25, fill_color=CARD_BG, border_color=CARD_BORDER)
        add_rect(s, x, 2.05, 3.68, 0.05, fill_color=YELLOW, border_color=None)
        add_text(s, x + 0.30, 2.30, 1.0, 0.90, num, size=44, color=YELLOW, bold=True)
        add_text(s, x + 0.30, 3.30, 3.15, 0.85, title, size=18.5, color=WHITE, bold=True)
        add_text(s, x + 0.30, 4.35, 3.10, 1.55, desc, size=14, color=MUTED)

    add_text(s, 0.85, 6.55, 11.63, 0.35,
             "Handed off cleanly: RDS columbia.* schema · 995k SEC Parquet cache · modular codebase & onboarding guide",
             size=11.5, color=DIM_GRAY, font=FONT_MONO, align=PP_ALIGN.CENTER)
    add_slide_num(s, 13)


def slide_14_closing(prs: Presentation):
    """Page 18 Motif: Bottom vertical yellow stripes, Thank You + Solid Yellow CTA + Dark Yellow-Bordered CTA."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_bg_image(s, ASSETS_DIR / "bg_stripes_bottom.png")

    add_text(s, 1.0, 2.05, 11.333, 1.05, "Thank you", size=54, color=WHITE, font=FONT_HERO, align=PP_ALIGN.CENTER, tracking=-150)
    add_text(
        s, 0.8, 3.22, 11.733, 0.65,
        "Eliminating 75% split noise & 76% ticker-reuse errors — built for automated SEC repair",
        size=17, color=MUTED, align=PP_ALIGN.CENTER
    )

    # Left Solid Yellow Button
    add_rect(s, 1.75, 4.45, 5.05, 0.72, fill_color=YELLOW, border_color=None)
    add_text(
        s, 1.75, 4.45, 5.05, 0.72,
        "github.com/intrinio/columbia-corporate-actions",
        size=13, color=BLACK, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    # Right Dark Yellow-Bordered Button
    add_rect(s, 7.10, 4.45, 4.45, 0.72, fill_color=BG_DARK, border_color=YELLOW, border_pt=1.5)
    add_text(
        s, 7.10, 4.45, 4.45, 0.72,
        "Streamlit Cockpit · 6 Tabs Live",
        size=13.5, color=WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    add_text(s, 1.65, 5.30, 5.25, 0.35, "mirror: github.com/iAyon/corporate-action-integrity-repair",
             size=10.5, color=MUTED, font=FONT_MONO, align=PP_ALIGN.CENTER)
    add_text(s, 7.10, 5.30, 4.45, 0.35, "23/23 unit tests passing · commit be0397b",
             size=10.5, color=MUTED, font=FONT_MONO, align=PP_ALIGN.CENTER)
    add_slide_num(s, 14)


def main():
    prs = new_deck()
    slide_01_cover(prs)
    slide_02_provocation(prs)
    slide_03_five_failure_modes(prs)
    slide_04_inherited_noise(prs)
    slide_05_without_vs_with(prs)
    slide_06_benchmark_table(prs)
    slide_07_hatched_lift(prs)
    slide_08_methodology_pillars(prs)
    slide_09_architecture(prs)
    slide_10_gil_vs_mara(prs)
    slide_11_sec_former_names(prs)
    slide_12_stress_tests(prs)
    slide_13_lessons_and_phase2(prs)
    slide_14_closing(prs)

    prs.save(OUT_PPTX)
    print(f"Successfully generated 14-slide PPTX: {OUT_PPTX.resolve()}")


if __name__ == "__main__":
    main()
