"""
Generates the 15-Minute Capstone Presentation & Live Tool Demo Walkthrough (.pptx)
using the exact Nimble Obsidian Charcoal (#0C0D0F) + Electric Yellow (#F4E626) +
Inter Medium / Inter / Cascadia Mono theme.

Covers:
1. Problem Statement
2. What We Figured Out Can Be Done (Key Discoveries)
3. System Architecture
4. Real Case Resolutions with Examples (Splits, Dividends, Company Links, DB Audits)
5. What Is Inside the Platform (6-Tab Steward UI)
6. Step-by-Step Platform Demonstration Walkthrough with Real Examples
"""

from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls

ASSETS_DIR = Path("data/output/ppt_assets")
OUT_PPTX = Path("Corporate_Action_Integrity_15Min_Presentation.pptx")

# Palette matching reference theme
BG_DARK = RGBColor(0x0C, 0x0D, 0x0F)
CARD_BG = RGBColor(0x14, 0x16, 0x1D)
CARD_HEADER = RGBColor(0x1B, 0x1E, 0x28)
CARD_BORDER = RGBColor(0x2A, 0x2E, 0x3B)
YELLOW = RGBColor(0xF4, 0xE6, 0x26)
WHITE = RGBColor(0xF8, 0xFA, 0xFC)
MUTED = RGBColor(0x9C, 0xA3, 0xAF)
DIM_GRAY = RGBColor(0x6B, 0x72, 0x80)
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
        sp_tree = slide.shapes._spTree
        sp_tree.remove(pic._element)
        sp_tree.insert(2, pic._element)


def apply_tracking(run, spc_val: int):
    if spc_val != 0:
        run._r.get_or_add_rPr().set("spc", str(spc_val))


def add_slide_num(slide, num: int, time_tag: str = ""):
    if time_tag:
        tb_t = slide.shapes.add_textbox(Inches(0.65), Inches(6.96), Inches(4.5), Inches(0.32))
        p_t = tb_t.text_frame.paragraphs[0]
        r_t = p_t.add_run()
        r_t.text = time_tag
        r_t.font.name = FONT_MONO
        r_t.font.size = Pt(10)
        r_t.font.color.rgb = DIM_GRAY

    tb = slide.shapes.add_textbox(Inches(12.3), Inches(6.95), Inches(0.75), Inches(0.35))
    p = tb.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r = p.add_run()
    r.text = str(num)
    r.font.name = FONT_SANS
    r.font.size = Pt(11)
    r.font.color.rgb = DIM_GRAY


def add_badge(slide, x, y, text, w=2.55):
    add_rect(slide, x, y, w, 0.34, fill_color=YELLOW, border_color=None)
    add_text(slide, x, y, w, 0.34, text, size=10.5, color=BLACK, bold=True,
             font=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)


def add_title(slide, text: str, top=0.45, size=31, align=PP_ALIGN.CENTER):
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(top), Inches(12.233), Inches(0.72))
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


def add_text(slide, x, y, w, h, text, size=14, color=WHITE, bold=False, font=FONT_SANS,
             align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, tracking=0, line_spacing=1.15):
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
    p.line_spacing = line_spacing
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
# 12 SLIDES FOR 15-MINUTE PRESENTATION + STEP-BY-STEP LIVE TOOL DEMO
# =========================================================================

def slide_01_cover(prs: Presentation):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_bg_image(s, ASSETS_DIR / "bg_stripes_bottom.png")

    add_badge(s, 0.88, 1.35, "15-MIN WALKTHROUGH & TOOL DEMO", w=3.25)

    tb = s.shapes.add_textbox(Inches(0.85), Inches(2.05), Inches(11.5), Inches(2.1))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.line_spacing = 1.02
    r1 = p1.add_run()
    r1.text = "Corporate Action Integrity"
    r1.font.name = FONT_HERO
    r1.font.size = Pt(52)
    r1.font.color.rgb = WHITE
    apply_tracking(r1, -150)

    p2 = tf.add_paragraph()
    p2.line_spacing = 1.02
    r2 = p2.add_run()
    r2.text = "& Historical Repair"
    r2.font.name = FONT_HERO
    r2.font.size = Pt(52)
    r2.font.color.rgb = YELLOW
    apply_tracking(r2, -150)

    add_text(
        s, 0.85, 4.08, 11.0, 0.6,
        "Problem statement, temporal SEC architecture, case resolutions, and live platform demo",
        size=19, color=MUTED, tracking=-20
    )

    add_rect(s, 0.88, 5.75, 0.055, 0.62, fill_color=YELLOW, border_color=None)
    add_text(s, 1.08, 5.72, 7.5, 0.35, "Ayon Roy & Yining", size=15, color=WHITE, bold=True)
    add_text(s, 1.08, 6.02, 7.5, 0.35, "Columbia University Capstone  |  Sponsor: Intrinio", size=13, color=MUTED)
    add_slide_num(s, 1, "00:00  ·  overview")


def slide_02_problem_statement(prs: Presentation):
    """Section 1: Problem Statement (5 Failure Modes + Scale of 14,187 Flagged Cases)."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Problem statement: noisy flags corrupt market data", top=0.45)

    # Top context box
    add_rect(s, 0.85, 1.32, 11.63, 0.92, fill_color=CARD_BG, border_color=CARD_BORDER)
    add_rect(s, 0.85, 1.32, 0.06, 0.92, fill_color=YELLOW, border_color=None)
    add_text(
        s, 1.10, 1.38, 11.2, 0.80,
        "Why it matters: Unrecorded stock splits create fake 50% overnight crashes in backtests, while naive fixes link "
        "old tickers to the wrong modern company. Intrinio's lake spans 20 Parquet files (39,520 securities) and 14,187 raw flags.",
        size=13.5, color=WHITE, valign=MSO_ANCHOR.MIDDLE
    )

    # 3 Raw Flag Buckets -> 5 Core Failure Cards
    buckets = [
        ("7,746 Missing Company Links", "76% wrong links via today's SEC ticker\n(e.g. Carolina Trust -> Instacart)\n+ invented 'com_cik_...' foreign keys", ORANGE),
        ("5,939 Split-Like Price Moves", "75% noise: 684 flash bounces,\n1,838 sub-$1 penny ticks, 860 oscillations\n(MARA) & 29 existing nearby splits", ORANGE),
        ("502 Dividends & Renames", "Special cash payouts (ASFI $5.30)\nmistaken for 2:1 splits; stale SEC\nformerNames past rename / merger dates", YELLOW),
    ]

    xs = [0.85, 4.82, 8.79]
    for x, (hdr, desc, accent) in zip(xs, buckets):
        add_rect(s, x, 2.52, 3.68, 2.45, fill_color=CARD_BG, border_color=CARD_BORDER)
        add_rect(s, x, 2.52, 3.68, 0.05, fill_color=accent, border_color=None)
        add_text(s, x + 0.22, 2.75, 3.24, 0.45, hdr, size=15.5, color=WHITE, bold=True)
        add_text(s, x + 0.22, 3.30, 3.24, 1.45, desc, size=12.5, color=MUTED, font=FONT_MONO, line_spacing=1.25)

    # Bottom Problem Summary Bar
    add_rect(s, 0.85, 5.28, 11.63, 1.30, fill_color=CARD_BG, border_color=CARD_BORDER, dashed=True)
    add_text(
        s, 1.05, 5.38, 11.23, 0.35,
        "Additional Governance Failure: Audit Bloat (281 of 519 legacy 'patches' had old_value == new_value)",
        size=13.5, color=YELLOW, bold=True
    )
    add_text(
        s, 1.05, 5.80, 11.23, 0.65,
        "Goal: Turn coarse anomaly alerts into deterministic, high-precision repairs backed by historical trading dates and official SEC filings.",
        size=13.5, color=MUTED
    )
    add_slide_num(s, 2, "00:30 - 02:30  ·  problem statement")


def slide_03_what_we_figured_out(prs: Presentation):
    """Section 2: What We Figured Out Can Be Done — 3 Key Discoveries."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "What we figured out: treat actions as temporal regimes", top=0.45)
    add_text(
        s, 0.85, 1.22, 11.63, 0.40,
        "Three structural rules replace fragile single-day heuristics across millions of price bars",
        size=14, color=MUTED, align=PP_ALIGN.CENTER
    )

    cards = [
        ("1", "20d Price Persistence", "3,522 -> 877 splits",
         "True splits permanently reset the price level over [t+1..t+21]. Rejects sub-$1 penny ticks (1,838), flash bounces (234), "
         "drift (853), MARA oscillations (860), dividend drops (33) & +/-5d duplicates (29)."),
        ("2", "SEC formerNames + Dates", "41 -> 3,993 CIKs",
         "Harvesting all 995k SEC entities + formerNames [from..to] lets us align historical trading spans [min..max]. Recovers delisted "
         "issuers & blocks 252 ticker-reuse / wrong-era collisions."),
        ("3", "DB Audit & Clean Fixes", "6,520 DB flags audited",
         "Cross-checking Intrinio's 19,441 CIKs against SEC formerNames flags 172 stale names & 833 M&A/CIK mismatches, while separating "
         "real mutations (old != new) from 9,273 no-change checks."),
    ]

    xs = [0.85, 4.82, 8.79]
    for x, (num, title, stat, body) in zip(xs, cards):
        add_rect(s, x, 1.85, 3.68, 4.75, fill_color=CARD_BG, border_color=CARD_BORDER)
        add_rect(s, x, 1.85, 3.68, 0.05, fill_color=YELLOW, border_color=None)
        add_text(s, x + 0.24, 2.02, 0.8, 0.72, num, size=38, color=YELLOW, bold=True)
        add_text(s, x + 0.24, 2.82, 3.24, 0.42, title, size=16.5, color=WHITE, bold=True)
        add_rect(s, x + 0.24, 3.38, 3.20, 0.42, fill_color=CARD_HEADER, border_color=YELLOW, border_pt=0.8)
        add_text(s, x + 0.24, 3.38, 3.20, 0.42, stat, size=12.5, color=YELLOW, bold=True,
                 font=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_text(s, x + 0.24, 3.98, 3.20, 2.40, body, size=13, color=MUTED, line_spacing=1.22)

    add_slide_num(s, 3, "02:30 - 04:30  ·  what can be done")


def slide_04_architecture(prs: Presentation):
    """Section 3: End-to-End Architecture."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Architecture: columnar scanning, SEC timelines & RDS", top=0.45)

    def node(x, y, w, h, tag, sub_tag, title, body, highlight=False, dashed=False):
        border = YELLOW if highlight else (DIM_GRAY if dashed else CARD_BORDER)
        add_rect(s, x, y, w, h, fill_color=CARD_BG, border_color=border,
                 border_pt=1.5 if highlight else 1.0, dashed=dashed)
        add_text(s, x + 0.12, y + 0.08, w * 0.5, 0.25, tag, size=10.5, color=YELLOW, bold=True, font=FONT_MONO)
        add_text(s, x + w * 0.42, y + 0.08, w * 0.52, 0.25, sub_tag, size=10.5, color=DIM_GRAY, font=FONT_MONO, align=PP_ALIGN.RIGHT)
        add_text(s, x + 0.12, y + 0.36, w - 0.24, 0.35, title, size=13.5, color=WHITE, bold=True)
        add_text(s, x + 0.12, y + 0.72, w - 0.24, h - 0.80, body, size=11.5, color=MUTED)

    # Col 1: Raw Data & Candidates
    node(0.65, 1.85, 2.35, 1.65, "LAKE", "20 parquet", "Price History", "39,520 securities\n1987 - 2026 OHLCV\n14,053 unique CIKs")
    node(0.65, 3.85, 2.35, 1.40, "SEC BULK", "995k CIKs", "EDGAR Archive", "submissions.zip + REST\n1.06M formerNames rows")

    add_line(s, 3.00, 2.50, 3.45, 2.30, color=DIM_GRAY)
    add_line(s, 3.00, 2.95, 3.45, 4.10, color=DIM_GRAY)
    add_line(s, 3.00, 4.55, 3.45, 4.45, color=DIM_GRAY)

    # Col 2: Detectors & Auditors
    node(3.45, 1.65, 2.55, 1.35, "SPLITS", "Polars 2.1s", "Persistence Engine", "median[t+1:t+21]\n+/-5d & dividend checks")
    node(3.45, 3.45, 2.55, 1.35, "ENTITY", "date + name", "Temporal Resolver", "Aligns [min..max] dates\n>=0.75 / 0.90 sim gate")
    node(3.45, 5.15, 2.55, 1.35, "DB AUDIT", "19,441 CIKs", "Rename/Merger Audit", "Flags 172 stale names\n& 833 M&A mismatches", dashed=True)

    add_line(s, 4.72, 4.80, 4.72, 5.15, color=DIM_GRAY, dashed=True)
    add_line(s, 6.00, 2.32, 6.45, 3.15, color=DIM_GRAY)
    add_line(s, 6.00, 4.12, 6.45, 3.55, color=DIM_GRAY)
    add_line(s, 6.00, 5.80, 6.45, 3.90, color=DIM_GRAY, dashed=True)

    # Col 3: PostgreSQL RDS
    node(6.45, 2.55, 2.65, 1.95, "AWS RDS", "columbia.*", "PostgreSQL Staging",
         "flagged_candidates (14k)\nproposed_fixes (14k)\nsec_cik_former_names\nsec_rename_merger_audit")
    add_line(s, 9.10, 3.15, 9.55, 2.70, color=DIM_GRAY)
    add_line(s, 9.10, 3.75, 9.55, 4.65, color=DIM_GRAY)

    # Col 4: Steward Platform & Patch ETL
    node(9.55, 1.85, 3.10, 1.55, "PLATFORM", "Streamlit UI", "6-Tab Steward Tool",
         "Live RDS + SEC 8-K mining\nM&A + Audit + Export", highlight=True)
    node(9.55, 3.90, 3.10, 1.55, "PATCH ETL", "apply_patches", "Lake Patch Engine",
         "ADJ_FACTOR backward math\nSplit continuity check\ncolumbia.applied_patches")

    add_text(s, 6.45, 6.10, 6.20, 0.40,
             "──  verified production path     ---  DB cross-check audit path",
             size=11.5, color=DIM_GRAY, font=FONT_MONO)
    add_slide_num(s, 4, "04:30 - 06:30  ·  architecture")


def slide_05_examples_splits_divs(prs: Presentation):
    """Section 4A: How We Resolved Split & Dividend Cases with Real Examples."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Case resolutions: splits, ticks & special dividends", top=0.45)

    # Top chart: GIL vs MARA dark
    chart_path = ASSETS_DIR / "chart_gil_vs_mara_dark.png"
    if chart_path.exists():
        s.shapes.add_picture(str(chart_path), Inches(0.85), Inches(1.22), width=Inches(11.63))

    # Bottom 4 real example cards
    examples = [
        ("GIL · 2007-05-25", "Shifted Split Caught",
         "$68.45 -> $34.54 held at ~$35.\n+/-5d check caught inverted 0.5\non 2007-05-29 -> verified_no_change"),
        ("MARA · 2012", "Tick Noise Suppressed",
         "Alternated $0.51 <-> $1.00.\nFiltered via <$1 floor & oscillation\ngate -> 0 false splits proposed"),
        ("ASFI · 2018-03-01", "Dividend Offset Verified",
         "$9.80 -> $4.85 drop explained by\n$5.30 cash payout (P_t-1 - Div).\nForm 8-K verified -> no split"),
        ("TTF · 2015-01-16", "Closed-End Distribution",
         "$2.809 payout (30.1% of close)\nvalidated as normal fund capital\ndistribution -> no mutation"),
    ]

    for i, (tk, sub, desc) in enumerate(examples):
        x = 0.85 + i * 2.95
        add_rect(s, x, 5.25, 2.78, 1.48, fill_color=CARD_BG, border_color=CARD_BORDER)
        add_text(s, x + 0.14, 5.33, 2.50, 0.25, tk, size=10.5, color=YELLOW, bold=True, font=FONT_MONO)
        add_text(s, x + 0.14, 5.58, 2.50, 0.28, sub, size=13, color=WHITE, bold=True)
        add_text(s, x + 0.14, 5.90, 2.50, 0.78, desc, size=10.5, color=MUTED, line_spacing=1.12)

    add_slide_num(s, 5, "06:30 - 08:30  ·  resolved split & dividend examples")


def slide_06_examples_companies_audit(prs: Presentation):
    """Section 4B: How We Resolved Company Links & DB Rename/Merger Audits."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Case resolutions: temporal company links & DB audits", top=0.45)

    panels = [
        ("Recovered Historical CIKs (3,993)", "matched by SEC timeline + name", [
            ("PAR · 3par Inc", "1988..2017 -> CIK 0001408501 (1.00)"),
            ("RA · Reckson Associates", "2006..2007 -> CIK 0000930548 (1.00)"),
            ("SUN · Sunoco, Inc.", "2006..2016 -> CIK 0000095304 (1.00)"),
            ("REX · Virexx Medical", "1987..2017 -> CIK 0001275011 (1.00)"),
            ("IDEV · Indevus Pharma", "formerName 2002..2009 -> 0000854222"),
        ]),
        ("Blocked Collisions & OTCs (3,753)", "ticker reuse & wrong eras stopped", [
            ("CART · Carolina Trust", "2016..2019 != Maplebear (sim 0.07)"),
            ("AINEF · Polaris Ltd", "!= Polaris Industries (date mismatch)"),
            ("Sunoco Inc vs LP", "structural entity guard blocked"),
            ("APTFF · AP Thailand", "1 pink-sheet day -> foreign_otc"),
            ("Unregistered OTCs", "3,501 preserved clean w/o fake IDs"),
        ]),
        ("Intrinio DB Cross-Check (19,441)", "6,520 discrepancies in RDS", [
            ("172 stale former names", "ATSR (Asia Travel->Square Chain)"),
            ("ADK stale name", "Adcare -> Regional Health (2013)"),
            ("833 CIK/name mismatches", "SPDV vs ETF Series; PRSRU SPAC"),
            ("3,948 active @ rename", "SEC rename occurred mid-trading"),
            ("12,893 verified clean", "944 historical + 11,949 current"),
        ]),
    ]

    xs = [0.75, 4.82, 8.89]
    for x, (hdr, sub, rows) in zip(xs, panels):
        add_rect(s, x, 1.45, 3.70, 5.20, fill_color=CARD_BG, border_color=CARD_BORDER)
        add_rect(s, x, 1.45, 3.70, 0.65, fill_color=CARD_HEADER, border_color=CARD_BORDER)
        add_rect(s, x, 1.45, 3.70, 0.045, fill_color=YELLOW, border_color=None)
        add_text(s, x + 0.16, 1.50, 3.38, 0.30, hdr, size=13, color=WHITE, bold=True)
        add_text(s, x + 0.16, 1.78, 3.38, 0.26, sub, size=10.5, color=YELLOW, font=FONT_MONO)

        for idx, (lbl, val) in enumerate(rows):
            yy = 2.25 + idx * 0.86
            if idx > 0:
                add_line(s, x + 0.16, yy - 0.06, x + 3.54, yy - 0.06, color=CARD_BORDER, width_pt=0.6)
            add_text(s, x + 0.16, yy, 3.38, 0.30, lbl, size=12, color=WHITE, bold=True, font=FONT_MONO)
            add_text(s, x + 0.16, yy + 0.32, 3.38, 0.38, val, size=11.5, color=MUTED)

    add_slide_num(s, 6, "08:30 - 10:30  ·  resolved entity & DB audit examples")


def slide_07_inside_the_tool(prs: Presentation):
    """Section 5: What Is Inside the Platform (Sidebar + 5 KPIs + 6 Tabs)."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Inside the tool: 6-tab Streamlit steward platform", top=0.45)

    # Top bar: Live Endpoint + Sidebar Controls
    add_rect(s, 0.85, 1.30, 11.63, 0.72, fill_color=CARD_BG, border_color=YELLOW, border_pt=1.2)
    add_text(
        s, 1.05, 1.33, 11.23, 0.66,
        "Dual-Mode Backend: AWS RDS PostgreSQL (Live) or Local JSON/Parquet  |  "
        "Sidebar: Event Type, Review Status, Confidence Slider (>=0.85), Ticker Search  |  "
        "5 Live KPIs: Loaded, Plausible Splits, Verified No-Change, Approved, Pending",
        size=11.5, color=WHITE, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE
    )

    tabs = [
        ("TAB 1", "Review Queue & SEC Miner",
         "Inspect proposed fix JSON, click 'Mine SEC Filing Text (8-K/6-K/10-Q)' to save verbatim quotes to RDS, Approve/Reject."),
        ("TAB 2", "M&A & Inactivation",
         "Mine Item 2.01 & Form 25 delistings (ATVI, TWTR, CELG) for cash/stock/CVR terms & push fixes directly to RDS."),
        ("TAB 3", "Stress-Test Benchmarks",
         "Displays live programmatic verdicts from benchmark_verdicts.json alongside GIL, MARA, CART, ASFI, TTF, REX, APTFF."),
        ("TAB 4", "Statistical Overview",
         "Interactive charts tracking event-type and verdict distributions across all 14,187 flagged anomalies."),
        ("TAB 5", "Dataset Patch & Export",
         "Executes approved mutations (old != new), patches Parquet ADJ_FACTOR, verifies 0% cliff jumps, downloads CSV/JSON."),
        ("TAB 6", "SEC formerNames Audit",
         "Lookup any CIK timeline (e.g. META 0001326801) & filter 6,520 rename/merger discrepancies in AWS RDS."),
    ]

    for i, (tnum, tname, tdesc) in enumerate(tabs):
        col = i % 3
        row = i // 3
        x = 0.85 + col * 3.96
        y = 2.28 + row * 2.15
        add_rect(s, x, y, 3.70, 1.92, fill_color=CARD_BG, border_color=CARD_BORDER)
        add_rect(s, x, y, 3.70, 0.04, fill_color=YELLOW if i in (0, 4, 5) else DIM_GRAY, border_color=None)
        add_text(s, x + 0.18, y + 0.14, 3.34, 0.28, tnum, size=11, color=YELLOW, bold=True, font=FONT_MONO)
        add_text(s, x + 0.18, y + 0.44, 3.34, 0.35, tname, size=15.5, color=WHITE, bold=True)
        add_text(s, x + 0.18, y + 0.86, 3.34, 0.96, tdesc, size=12, color=MUTED, line_spacing=1.2)

    add_slide_num(s, 7, "10:30 - 11:30  ·  platform capabilities")


def slide_08_demo_steps_1_2(prs: Presentation):
    """Section 6A: Step-by-Step Tool Demo — Steps 1 & 2 (Launch, Filter & SEC Evidence)."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Tool demo (steps 1-2): triage & 1-click SEC mining", top=0.45)

    steps = [
        ("1", "STEP 1 · LAUNCH, CONNECT & FILTER", "localhost:8501  ·  Sidebar + Top KPIs",
         [
             "1. Start dashboard: streamlit run dashboard/app.py",
             "2. Select 'AWS RDS PostgreSQL (Live)' in Sidebar.",
             "3. Inspect Top KPIs: 877 Plausible Splits vs 9,273 Verified No-Change.",
             "4. Filter Event Type ('split' / 'company_association') or Search Ticker (e.g. 'ASFI' or 'PAR').",
         ],
         "Example output for PAR (3par Inc): CIK=0001408501 | conf=1.00 | action='create' | status='approved'"),
        ("2", "STEP 2 · INSPECT & MINE SEC 8-K EVIDENCE", "Tab 1 · Review Queue",
         [
             "1. Pick any case in 'Select Fix to Inspect' dropdown.",
             "2. Review raw JSON snapshot & auto-generated rationale.",
             "3. Click button: 'Mine SEC Filing Text (Form 8-K / 6-K / 10-Q)'.",
             "4. Tool fetches SEC submissions, extracts verbatim quote + URL, saves to AWS RDS -> click 'Approve Fix'.",
         ],
         "Example output for ASFI (2018-03-01): 8-K Acc 0001437749-18-001713 confirms $5.30 special dividend -> No split"),
    ]

    xs = [0.85, 6.82]
    for x, (num, stitle, ssub, bullets, ex_txt) in zip(xs, steps):
        add_rect(s, x, 1.40, 5.66, 5.20, fill_color=CARD_BG, border_color=CARD_BORDER)
        add_rect(s, x, 1.40, 5.66, 0.65, fill_color=CARD_HEADER, border_color=CARD_BORDER)
        add_rect(s, x, 1.40, 5.66, 0.045, fill_color=YELLOW, border_color=None)

        # Square yellow number badge
        add_rect(s, x + 0.16, 1.54, 0.36, 0.36, fill_color=YELLOW, border_color=None)
        add_text(s, x + 0.16, 1.54, 0.36, 0.36, num, size=14, color=BLACK, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_text(s, x + 0.64, 1.48, 4.9, 0.28, stitle, size=11.5, color=WHITE, bold=True, font=FONT_MONO)
        add_text(s, x + 0.64, 1.74, 4.9, 0.26, ssub, size=10.5, color=YELLOW, font=FONT_MONO)

        for idx, b in enumerate(bullets):
            add_text(s, x + 0.24, 2.24 + idx * 0.72, 5.18, 0.65, b, size=13, color=WHITE, line_spacing=1.18)

        # Bottom Example Result Box
        add_rect(s, x + 0.22, 5.28, 5.22, 1.12, fill_color=BG_DARK, border_color=YELLOW, border_pt=0.9)
        add_text(s, x + 0.34, 5.36, 4.98, 0.96, ex_txt, size=11.5, color=YELLOW, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE)

    add_slide_num(s, 8, "11:30 - 12:30  ·  live demo steps 1 & 2")


def slide_09_demo_steps_3_4(prs: Presentation):
    """Section 6B: Step-by-Step Tool Demo — Steps 3 & 4 (M&A Terms + SEC formerNames DB Audit)."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Tool demo (steps 3-4): M&A terms & formerNames DB audit", top=0.45)

    steps = [
        ("3", "STEP 3 · EXTRACT M&A & INACTIVATION TERMS", "Tab 2 · M&A Terms Extractor",
         [
             "1. Pick preset 'ATVI (Activision Blizzard / Microsoft)' or enter any CIK.",
             "2. Click 'Mine M&A Terms from SEC EDGAR'.",
             "3. Platform parses Form 8-K Item 2.01 & Form 25: Acquirer, Deal Type, Cash/Stock Ratio, Effective Date.",
             "4. Click 'Push Proposed M&A Fix to AWS RDS' to queue repair.",
         ],
         "ATVI Result: Acquirer=MSFT | All Cash=$95.00/sh | Effective=2023-10-13 | Structured Fix queued"),
        ("4", "STEP 4 · AUDIT RENAMES & MERGERS ACROSS DB", "Tab 6 · SEC formerNames & Audit",
         [
             "1. Enter CIK '0001326801' (META) -> Click 'Fetch CIK Name Timeline'.",
             "2. See exact SEC interval: Facebook Inc (2005-05-06..2021-10-27) -> Meta Platforms.",
             "3. Filter DB Cross-Check dropdown by 'missing_rename_stale_name' (172) or 'cik_name_mismatch' (833).",
             "4. Click 'Download Rename/Merger Audit Discrepancies (CSV)'.",
         ],
         "DB Audit Example: ATSR still 'Asia Travel Corp' past 2016 rename to 'Square Chain Corp.'"),
    ]

    xs = [0.85, 6.82]
    for x, (num, stitle, ssub, bullets, ex_txt) in zip(xs, steps):
        add_rect(s, x, 1.40, 5.66, 5.20, fill_color=CARD_BG, border_color=CARD_BORDER)
        add_rect(s, x, 1.40, 5.66, 0.65, fill_color=CARD_HEADER, border_color=CARD_BORDER)
        add_rect(s, x, 1.40, 5.66, 0.045, fill_color=YELLOW, border_color=None)

        add_rect(s, x + 0.16, 1.54, 0.36, 0.36, fill_color=YELLOW, border_color=None)
        add_text(s, x + 0.16, 1.54, 0.36, 0.36, num, size=14, color=BLACK, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_text(s, x + 0.64, 1.48, 4.9, 0.28, stitle, size=11.5, color=WHITE, bold=True, font=FONT_MONO)
        add_text(s, x + 0.64, 1.74, 4.9, 0.26, ssub, size=10.5, color=YELLOW, font=FONT_MONO)

        for idx, b in enumerate(bullets):
            add_text(s, x + 0.24, 2.24 + idx * 0.72, 5.18, 0.65, b, size=13, color=WHITE, line_spacing=1.18)

        add_rect(s, x + 0.22, 5.28, 5.22, 1.12, fill_color=BG_DARK, border_color=YELLOW, border_pt=0.9)
        add_text(s, x + 0.34, 5.36, 4.98, 0.96, ex_txt, size=11.5, color=YELLOW, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE)

    add_slide_num(s, 9, "12:30 - 13:30  ·  live demo steps 3 & 4")


def slide_10_demo_steps_5_6(prs: Presentation):
    """Section 6C: Step-by-Step Tool Demo — Steps 5 & 6 (Patch Execution, Continuity & Exports)."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Tool demo (steps 5-6): patch Parquet lake & verify continuity", top=0.45)

    # Left: Step 5 Card
    add_rect(s, 0.85, 1.40, 5.66, 5.20, fill_color=CARD_BG, border_color=CARD_BORDER)
    add_rect(s, 0.85, 1.40, 5.66, 0.65, fill_color=CARD_HEADER, border_color=CARD_BORDER)
    add_rect(s, 0.85, 1.40, 5.66, 0.045, fill_color=YELLOW, border_color=None)
    add_rect(s, 1.01, 1.54, 0.36, 0.36, fill_color=YELLOW, border_color=None)
    add_text(s, 1.01, 1.54, 0.36, 0.36, "5", size=14, color=BLACK, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_text(s, 1.49, 1.48, 4.9, 0.28, "STEP 5 · APPLY APPROVED MUTATIONS", size=11.5, color=WHITE, bold=True, font=FONT_MONO)
    add_text(s, 1.49, 1.74, 4.9, 0.26, "Tab 5 · Automated Dataset Patching", size=10.5, color=YELLOW, font=FONT_MONO)

    step5_items = [
        "1. Filter automatically picks only genuine mutations:\n   status = 'approved' AND old IS DISTINCT FROM new",
        "2. Toggle 'Patch physical Parquet lake files' (+ optional Dry Run).",
        "3. Click 'Execute Patch Pipeline' -> recalculates SPLIT_RATIO, backwards ADJ_FACTOR, ADJ_CLOSE, and CIK links.",
        "4. Writes patched files safely to data/patched_parquet/.",
    ]
    for idx, b in enumerate(step5_items):
        add_text(s, 1.09, 2.24 + idx * 0.92, 5.18, 0.85, b, size=12.5, color=WHITE, line_spacing=1.18)

    # Right: Step 6 Card
    add_rect(s, 6.82, 1.40, 5.66, 5.20, fill_color=CARD_BG, border_color=CARD_BORDER)
    add_rect(s, 6.82, 1.40, 5.66, 0.65, fill_color=CARD_HEADER, border_color=CARD_BORDER)
    add_rect(s, 6.82, 1.40, 5.66, 0.045, fill_color=YELLOW, border_color=None)
    add_rect(s, 6.98, 1.54, 0.36, 0.36, fill_color=YELLOW, border_color=None)
    add_text(s, 6.98, 1.54, 0.36, 0.36, "6", size=14, color=BLACK, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_text(s, 7.46, 1.48, 4.9, 0.28, "STEP 6 · CONTINUITY PROOF & EXPORTS", size=11.5, color=WHITE, bold=True, font=FONT_MONO)
    add_text(s, 7.46, 1.74, 4.9, 0.26, "Verification & Downstream Payload", size=10.5, color=YELLOW, font=FONT_MONO)

    add_text(s, 7.06, 2.24, 5.18, 1.10,
             "Before-and-after Split Continuity Check verifies the adjusted price cliff disappears (< 25% threshold, e.g. 0.0% jump post-patch), "
             "and logs an immutable row to columbia.applied_patches.",
             size=12.5, color=WHITE, line_spacing=1.2)

    add_rect(s, 7.06, 3.55, 5.18, 1.65, fill_color=BG_DARK, border_color=CARD_BORDER)
    add_text(s, 7.20, 3.65, 4.90, 1.45,
             "# Example Continuity Proof (2:1 Split Patch)\n"
             "Day t-1 raw close:  $100.00 -> adj: $50.00 (factor 0.5)\n"
             "Day t   raw close:   $50.00 -> adj: $50.00 (ratio  2.0)\n"
             "adjusted_price_jump_pct = 0.0%   [verified = True]",
             size=11, color=YELLOW, font=FONT_MONO, line_spacing=1.25)

    add_text(s, 7.06, 5.42, 5.18, 0.95,
             "1-Click Downloads Ready for Intrinio Ingestion:\n"
             "· Approved Fixes (CSV / JSON)   · Applied Patches Audit Log (JSON)",
             size=12.5, color=MUTED, font=FONT_MONO, line_spacing=1.25)

    add_slide_num(s, 10, "13:30 - 14:15  ·  live demo steps 5 & 6")


def slide_11_results_summary(prs: Presentation):
    """Section 7A: Before vs After Metrics & Hatched Lift Chart."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_title(s, "Measurable impact across 14,187 cases & 19,441 CIKs", top=0.45)

    chart_path = ASSETS_DIR / "chart_lift_bars.png"
    if chart_path.exists():
        s.shapes.add_picture(str(chart_path), Inches(1.75), Inches(1.20), width=Inches(9.83))

    # 4 Summary Stat Pills at Bottom
    stats = [
        ("877", "plausible missed splits\n(vs 3,522 raw; ~908 bench)"),
        ("3,993", "historical CIKs recovered\n(134 via formerNames)"),
        ("252", "ticker-reuse & wrong-era\ncollisions blocked"),
        ("23 / 23", "unit tests passing (100%)\n2.11s full Parquet scan"),
    ]
    for i, (big, lbl) in enumerate(stats):
        x = 0.85 + i * 2.95
        add_rect(s, x, 5.65, 2.78, 1.12, fill_color=CARD_BG, border_color=CARD_BORDER)
        add_text(s, x + 0.16, 5.71, 2.46, 0.46, big, size=23, color=YELLOW, bold=True, font=FONT_MONO)
        add_text(s, x + 0.16, 6.18, 2.46, 0.50, lbl, size=11, color=MUTED)

    add_slide_num(s, 11, "14:15 - 14:45  ·  validation & metrics")


def slide_12_closing(prs: Presentation):
    """Section 7B: Closing & Live Demo Launchpad."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_solid_bg(s)
    add_bg_image(s, ASSETS_DIR / "bg_stripes_bottom.png")

    add_text(s, 1.0, 1.95, 11.333, 1.05, "Questions & Live Demo", size=50, color=WHITE,
             font=FONT_HERO, align=PP_ALIGN.CENTER, tracking=-140)
    add_text(
        s, 0.8, 3.12, 11.733, 0.65,
        "Switching to live walkthrough on AWS RDS + Streamlit Steward Cockpit",
        size=18, color=MUTED, align=PP_ALIGN.CENTER
    )

    add_rect(s, 1.75, 4.35, 5.05, 0.72, fill_color=YELLOW, border_color=None)
    add_text(
        s, 1.75, 4.35, 5.05, 0.72,
        "github.com/intrinio/columbia-corporate-actions",
        size=13, color=BLACK, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    add_rect(s, 7.10, 4.35, 4.45, 0.72, fill_color=BG_DARK, border_color=YELLOW, border_pt=1.5)
    add_text(
        s, 7.10, 4.35, 4.45, 0.72,
        "Live Tool · http://localhost:8501",
        size=13.5, color=WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
    )

    add_text(s, 1.65, 5.20, 5.25, 0.35, "mirror: github.com/iAyon/corporate-action-integrity-repair",
             size=10.5, color=MUTED, font=FONT_MONO, align=PP_ALIGN.CENTER)
    add_text(s, 7.10, 5.20, 4.45, 0.35, "23/23 unit tests passing · commit be0397b",
             size=10.5, color=MUTED, font=FONT_MONO, align=PP_ALIGN.CENTER)
    add_slide_num(s, 12, "14:45 - 15:00  ·  closing")


def main():
    prs = new_deck()
    slide_01_cover(prs)
    slide_02_problem_statement(prs)
    slide_03_what_we_figured_out(prs)
    slide_04_architecture(prs)
    slide_05_examples_splits_divs(prs)
    slide_06_examples_companies_audit(prs)
    slide_07_inside_the_tool(prs)
    slide_08_demo_steps_1_2(prs)
    slide_09_demo_steps_3_4(prs)
    slide_10_demo_steps_5_6(prs)
    slide_11_results_summary(prs)
    slide_12_closing(prs)

    prs.save(OUT_PPTX)
    print(f"Successfully generated 12-slide 15-min PPTX: {OUT_PPTX.resolve()}")


if __name__ == "__main__":
    main()
