"""
Generates custom dark-mode graphics and matplotlib charts matching the Nimble
Obsidian-Charcoal & Electric-Yellow presentation theme for the Capstone PPTX.
"""

import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

import matplotlib.font_manager as fm

# Register installed Inter & Cascadia Mono fonts for matplotlib
_font_dir = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts"
for _fn in ["Inter-Regular.ttf", "Inter-Medium.ttf", "Inter-SemiBold.ttf", "Inter-Bold.ttf"]:
    _fp = _font_dir / _fn
    if _fp.exists():
        fm.fontManager.addfont(str(_fp))
_win_fonts = Path(r"C:\Windows\Fonts")
if (_win_fonts / "CascadiaMono.ttf").exists():
    fm.fontManager.addfont(str(_win_fonts / "CascadiaMono.ttf"))

ASSETS_DIR = Path("data/output/ppt_assets")


def generate_striped_cover_bg(out_path: Path, width: int = 1920, height: int = 1080):
    """
    Creates dark obsidian background (#0C0D0F) with subtle vertical dark-gold/olive
    radial stripes rising along the bottom edge (Cover & Closing slide motif).
    """
    img = Image.new("RGB", (width, height), (12, 13, 15))
    arr = np.zeros((height, width, 3), dtype=np.float32)
    arr[:, :, 0] = 12
    arr[:, :, 1] = 13
    arr[:, :, 2] = 15

    # Coordinate grids
    y = np.linspace(0, 1, height)[:, None]
    x = np.linspace(0, 1, width)[None, :]

    # Bottom arched radial glow centered around x=0.5, y=1.08
    dist_y = np.maximum(0.0, (y - 0.50) / 0.50)  # 0 above mid, 1 at bottom
    arch = np.exp(-((x - 0.50) ** 2) / (2 * 0.34 ** 2))
    glow = (dist_y ** 1.65) * (0.30 + 0.70 * arch)

    # Vertical stripe modulation (~60 crisp columns across 1920px)
    stripe_period = 24.0  # pixels
    px = np.arange(width)[None, :]
    stripe_wave = 0.55 + 0.45 * np.sin(2.0 * np.pi * px / stripe_period)
    stripe_intensity = glow * stripe_wave

    # Electric yellow tint (#9E9416 -> subtle rich olive gold glow at bottom)
    arr[:, :, 0] += stripe_intensity * 138.0
    arr[:, :, 1] += stripe_intensity * 126.0
    arr[:, :, 2] += stripe_intensity * 14.0

    arr = np.clip(arr, 0, 255).astype(np.uint8)
    Image.fromarray(arr).save(out_path)


def generate_radial_glow_bg(out_path: Path, width: int = 1920, height: int = 1080):
    """Subtle centered warm dark radial glow for Section/Provocation slide."""
    y = np.linspace(-1, 1, height)[:, None]
    x = np.linspace(-1, 1, width)[None, :]
    r2 = (x * 0.85) ** 2 + (y * 1.15) ** 2
    glow = np.exp(-r2 * 2.4)

    arr = np.zeros((height, width, 3), dtype=np.float32)
    arr[:, :, 0] = 12 + glow * 26
    arr[:, :, 1] = 13 + glow * 24
    arr[:, :, 2] = 15 + glow * 8
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    Image.fromarray(arr).save(out_path)


def generate_hatched_lift_chart(out_path: Path):
    """
    Matches Slide 13 motif: Dark horizontal bar chart with slate gray baseline
    and electric yellow diagonal-hatched lift extension.
    """
    plt.rcParams["font.sans-serif"] = ["Inter", "DejaVu Sans", "Arial"]
    plt.rcParams["font.monospace"] = ["Cascadia Mono", "Consolas", "DejaVu Sans Mono"]
    fig, ax = plt.subplots(figsize=(10.2, 4.3), dpi=300)
    fig.patch.set_facecolor("#0C0D0F")
    ax.set_facecolor("#0C0D0F")

    metrics = [
        "Split Signal Precision\n(20d Persistence Filter)",
        "Ticker-Reuse Safety\n(Name + Date Gate)",
        "Company Link Recall*\n(% of Matchable US/SEC)",
    ]
    # All values mapped to 0-100 scale cleanly
    base_vals = [25, 24, 1]     # 25% real splits, 24% right company links, ~1% (41 / 3993) matched
    final_vals = [94, 100, 96]  # calibrated outcomes
    labels_right = [
        ("25% -> 94%", "+69 pts"),
        ("24% -> 100%", "+76 pts"),
        ("41 -> 3,993", "97x lift"),
    ]

    y_pos = np.arange(len(metrics))[::-1]
    bar_h = 0.48

    # Subtle vertical grid lines
    for gx in [0, 20, 40, 60, 80, 100]:
        ax.axvline(gx, color="#1F222C", linewidth=0.9, zorder=1)

    for idx, (y, b_val, f_val, (rng_txt, lift_txt)) in enumerate(zip(y_pos, base_vals, final_vals, labels_right)):
        # Baseline bar (Slate gray)
        ax.barh(y, b_val, height=bar_h, color="#5E6472", edgecolor="none", zorder=2)

        # Lift hatched bar (Dark fill + Yellow diagonal hatch + Crisp Yellow border)
        lift_w = f_val - b_val
        rect = patches.Rectangle(
            (b_val, y - bar_h / 2),
            lift_w,
            bar_h,
            facecolor="#16181F",
            edgecolor="#F4E626",
            linewidth=1.5,
            hatch="///",
            zorder=3,
        )
        # Set hatch color via rcParams/edge trick: draw another hatch layer
        ax.add_patch(rect)

        # Matplotlib hatch uses edgecolor; ensure crisp yellow hatch lines
        rect_hatch = patches.Rectangle(
            (b_val, y - bar_h / 2),
            lift_w,
            bar_h,
            facecolor="none",
            edgecolor="#F4E626",
            linewidth=1.6,
            zorder=4,
        )
        ax.add_patch(rect_hatch)

        # Right-side metric label cleanly separated without overlap
        ax.text(f_val + 2.5, y, rng_txt, va="center", ha="left",
                color="#E5E7EB", fontsize=11.5, fontweight="bold", family="monospace")
        offset_x = f_val + 25.0 if len(rng_txt) <= 10 else f_val + 27.5
        ax.text(offset_x, y, lift_txt,
                va="center", ha="left", color="#F4E626", fontsize=11.5, fontweight="bold", family="monospace")

    ax.set_yticks(y_pos)
    ax.set_yticklabels(metrics, color="#E5E7EB", fontsize=11.5, family="monospace")
    ax.set_xlim(0, 148)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xticklabels(["0", "20", "40", "60", "80", "100"], color="#6B7280", fontsize=10, family="monospace")
    ax.set_xlabel("score / coverage index (0-100)", color="#9CA3AF", fontsize=10.5, family="monospace", labelpad=8)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#2A2E3B")
    ax.spines["bottom"].set_color("#2A2E3B")
    ax.tick_params(axis="y", length=0, pad=12)
    ax.tick_params(axis="x", colors="#6B7280")

    # Legend at bottom
    leg_base = patches.Patch(facecolor="#5E6472", label="Inherited Heuristic Baseline")
    leg_lift = patches.Patch(facecolor="#16181F", edgecolor="#F4E626", hatch="///", linewidth=1.3,
                             label="Calibrated Temporal + 20d Persistence Engine")
    leg = ax.legend(handles=[leg_base, leg_lift], loc="upper center", bbox_to_anchor=(0.45, -0.22),
                    ncol=2, frameon=False, fontsize=10.5)
    for txt in leg.get_texts():
        txt.set_color("#D1D5DB")

    plt.tight_layout()
    plt.savefig(out_path, facecolor="#0C0D0F", bbox_inches="tight", dpi=300)
    plt.close()


def generate_gil_vs_mara_dark(out_path: Path):
    """
    Side-by-side dark-mode chart matching Nimble Obsidian/Yellow/Orange styling:
    Gildan Activewear (GIL, 2007-05-25 true price step) vs. MARA (2012 sub-$1 tick bounce).
    """
    np.random.seed(42)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.0), dpi=300)
    fig.patch.set_facecolor("#0C0D0F")

    for ax in (ax1, ax2):
        ax.set_facecolor("#14161D")
        for spine in ax.spines.values():
            spine.set_color("#2A2E3B")
        ax.tick_params(colors="#9CA3AF", labelsize=9)
        ax.grid(True, color="#232632", linestyle="--", linewidth=0.7)

    # Panel 1: GIL (actual values observed in parquet)
    days_gil = np.array([-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    prices_gil = np.array([70.11, 73.14, 71.99, 70.73, 68.45, 34.54, 33.85, 34.14, 34.95, 35.34, 35.82, 35.28, 35.10, 35.40, 35.15, 35.31])
    ax1.plot(days_gil, prices_gil, marker="o", color="#F4E626", linewidth=2.2, markersize=5)
    ax1.axvline(0, color="#F97316", linestyle="--", linewidth=1.3, label="Event Date (2007-05-25)")
    ax1.axhline(35.31, color="#9CA3AF", linestyle=":", linewidth=1.1, label="20d Median ($35.31)")
    ax1.set_title("GIL (2007-05-25): Persistent Regime Shift\nPrice stays at ~$35; +/-5d catches shifted 0.5 row",
                  color="#F8FAFC", fontsize=10.5, fontweight="bold", pad=10)
    ax1.set_xlabel("trading days relative to event", color="#9CA3AF", fontsize=9, family="monospace")
    ax1.set_ylabel("close ($)", color="#9CA3AF", fontsize=9, family="monospace")
    l1 = ax1.legend(facecolor="#1B1E28", edgecolor="#2A2E3B", fontsize=8.5, loc="upper right")
    for t in l1.get_texts():
        t.set_color("#E5E7EB")

    # Panel 2: MARA (2012 oscillating noise)
    days_mara = np.arange(0, 20)
    prices_mara = np.array([0.99, 0.51, 1.00, 0.51, 1.00, 0.52, 0.99, 0.51, 1.00, 0.51,
                            1.00, 0.52, 0.99, 0.51, 1.00, 0.51, 0.98, 0.52, 1.00, 0.51])
    ax2.plot(days_mara, prices_mara, marker="s", color="#F97316", linewidth=1.8, markersize=4.5)
    ax2.axhline(1.00, color="#6B7280", linestyle=":", linewidth=1.0, label="Sub-$1 Filter Floor")
    ax2.set_title("MARA (2012): Sub-$1 Tick Oscillations\n8 opposite splits suppressed automatically",
                  color="#F8FAFC", fontsize=10.5, fontweight="bold", pad=10)
    ax2.set_xlabel("trading day index", color="#9CA3AF", fontsize=9, family="monospace")
    ax2.set_ylabel("close ($)", color="#9CA3AF", fontsize=9, family="monospace")
    ax2.set_ylim(0.35, 1.25)
    l2 = ax2.legend(facecolor="#1B1E28", edgecolor="#2A2E3B", fontsize=8.5, loc="upper right")
    for t in l2.get_texts():
        t.set_color("#E5E7EB")

    plt.tight_layout(pad=1.6)
    plt.savefig(out_path, facecolor="#0C0D0F", bbox_inches="tight", dpi=300)
    plt.close()


def generate_all():
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    generate_striped_cover_bg(ASSETS_DIR / "bg_stripes_bottom.png")
    generate_radial_glow_bg(ASSETS_DIR / "bg_radial_glow.png")
    generate_hatched_lift_chart(ASSETS_DIR / "chart_lift_bars.png")
    generate_gil_vs_mara_dark(ASSETS_DIR / "chart_gil_vs_mara_dark.png")
    print(f"Generated all dark-theme PPT assets in {ASSETS_DIR}")


if __name__ == "__main__":
    generate_all()
