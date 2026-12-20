"""Render monochrome editorial SVG components for GitHub Profile README."""

from __future__ import annotations

import base64
from datetime import datetime
from html import escape
import json
from pathlib import Path
import textwrap
from typing import Any

from profile_stats import fetch_github_stats

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT_DIR / "data" / "profile.json"
PORTRAIT_PATH = ROOT_DIR / "assets" / "portrait.txt"
FONT_DIR = ROOT_DIR / "fonts" / "InstrumentSerif"
OUTPUT_DIR = ROOT_DIR / "assets" / "generated"

PALETTE = {
    "card_bg": "#FAFAFA",
    "project_bg": "#F8F9FA",
    "border": "#E4E4E7",
    "primary": "#111111",
    "charcoal": "#27272A",
    "secondary": "#71717A",
    "muted": "#52525B",
    "heatmap": ["#F4F4F5", "#D4D4D8", "#A1A1AA", "#52525B", "#18181B"],
}

FONT_SANS = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif"
FONT_SERIF = "'Instrument Serif', Georgia, serif"
FONT_MONO = "'JetBrains Mono', 'Courier New', monospace"


def load_font_face_css() -> str:
    """Load local Instrument Serif TTF files as base64 @font-face CSS rules."""
    rules: list[str] = []
    variants = [
        ("InstrumentSerif-Regular.ttf", "normal"),
        ("InstrumentSerif-Italic.ttf", "italic"),
    ]
    for filename, style in variants:
        font_path = FONT_DIR / filename
        if font_path.exists():
            encoded = base64.b64encode(font_path.read_bytes()).decode("ascii")
            rules.append(
                f"""
@font-face {{
  font-family: 'Instrument Serif';
  font-style: {style};
  font-weight: 400;
  src: url(data:font/ttf;base64,{encoded}) format('truetype');
}}"""
            )
    return "\n".join(rules)


def build_svg_style(font_css: str, animated: bool) -> str:
    """Return shared <style> block for SVGs, with optional subtle animations."""
    anim_css = ""
    if animated:
        anim_css = """
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(4px); }
  to { opacity: 1; transform: translateY(0); }
}
.anim-fade {
  animation: fadeIn 0.6s ease-out both;
}
.anim-bar {
  animation: fadeIn 0.7s ease-out both;
}
"""
    return f"<style>{font_css}\n{anim_css}</style>"


def wrap_svg_lines(
    text: str,
    width: int,
    x: int,
    start_y: int,
    line_height: int,
    fill: str,
    font_size: int = 13,
    font_family: str = FONT_SANS,
) -> str:
    """Wrap text into multiple SVG <text> elements."""
    lines = textwrap.wrap(text, width=width)
    elements: list[str] = []
    for idx, line in enumerate(lines):
        y = start_y + idx * line_height
        elements.append(
            f'<text x="{x}" y="{y}" fill="{fill}" font-family="{font_family}" '
            f'font-size="{font_size}">{escape(line)}</text>'
        )
    return "\n  ".join(elements)


def render_hero(
    profile: dict[str, Any],
    portrait_lines: list[str],
    font_css: str,
    animated: bool,
) -> str:
    """Render hero.svg with editorial typography and ASCII portrait."""
    width, height = 900, 290
    style = build_svg_style(font_css, animated)
    cls = ' class="anim-fade"' if animated else ""

    badge = escape(profile.get("badge", "AI & SOFTWARE DEVELOPER"))
    first_name = escape(profile["name"]["first"])
    last_name = escape(profile["name"]["last"])
    tagline = escape(profile.get("tagline", ""))
    location = escape(profile.get("location", ""))
    website_label = escape(profile.get("website", {}).get("label", ""))

    # Render ASCII portrait lines
    ascii_elements: list[str] = []
    start_y = 44
    line_step = 10.5
    for idx, line in enumerate(portrait_lines[:22]):
        y = start_y + idx * line_step
        ascii_elements.append(
            f'<text x="560" y="{y:.1f}" fill="{PALETTE["charcoal"]}" '
            f'font-family="{FONT_MONO}" font-size="9.5" xml:space="preserve">'
            f"{escape(line)}</text>"
        )
    ascii_block = "\n    ".join(ascii_elements)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none">
  {style}
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="16" fill="{PALETTE['card_bg']}" stroke="{PALETTE['border']}"/>
  <g{cls}>
    <circle cx="42" cy="40" r="4" fill="{PALETTE['primary']}"/>
    <text x="54" y="44" fill="{PALETTE['muted']}" font-family="{FONT_SANS}" font-size="11" font-weight="600" letter-spacing="1.2">{badge}</text>

    <text x="38" y="108" fill="{PALETTE['primary']}" font-family="{FONT_SANS}" font-size="48" font-weight="700" letter-spacing="-1">{first_name}</text>
    <text x="38" y="160" fill="{PALETTE['muted']}" font-family="{FONT_SERIF}" font-style="italic" font-size="56">{last_name}</text>

    <text x="38" y="202" fill="{PALETTE['primary']}" font-family="{FONT_SANS}" font-size="16" font-weight="500">{tagline}</text>
    <text x="38" y="226" fill="{PALETTE['secondary']}" font-family="{FONT_SANS}" font-size="14">{location}</text>
    <text x="38" y="256" fill="{PALETTE['primary']}" font-family="{FONT_SANS}" font-size="13" font-weight="600" text-decoration="underline">{website_label}</text>

    {ascii_block}
  </g>
</svg>
"""


def render_heatmap(
    profile: dict[str, Any],
    stats: dict[str, Any],
    font_css: str,
    animated: bool,
) -> str:
    """Render 52-week monochrome contribution heatmap."""
    width, height = 900, 224
    style = build_svg_style(font_css, animated)
    cls = ' class="anim-fade"' if animated else ""

    hm_cfg = profile.get("heatmap", {})
    title_prefix = escape(hm_cfg.get("title_prefix", "Every day,"))
    title_accent = escape(hm_cfg.get("title_accent", "in monochrome"))
    footer_label = escape(hm_cfg.get("footer_label", "REFRESHED DAILY"))

    weeks = stats.get("weeks", [])[-52:]
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }

    cell_size = 12
    gap = 4
    origin_x = 38
    origin_y = 66

    cells: list[str] = []
    month_labels: list[str] = []
    seen_months: set[tuple[int, int]] = set()

    for w_idx, week in enumerate(weeks):
        x = origin_x + w_idx * (cell_size + gap)
        days = week.get("contributionDays", [])
        for d_idx, day in enumerate(days):
            y = origin_y + d_idx * (cell_size + gap)
            raw_level = day.get("contributionLevel", "NONE")
            lvl = level_map.get(raw_level, 0)
            color = PALETTE["heatmap"][lvl]
            cells.append(
                f'<rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" '
                f'rx="3" fill="{color}"/>'
            )
            if d_idx == 0 and day.get("date"):
                dt = datetime.strptime(day["date"], "%Y-%m-%d")
                ym = (dt.year, dt.month)
                if ym not in seen_months and len(seen_months) < 12:
                    seen_months.add(ym)
                    month_labels.append(
                        f'<text x="{x}" y="192" fill="{PALETTE["secondary"]}" '
                        f'font-family="{FONT_SANS}" font-size="11">{dt.strftime("%b")}</text>'
                    )

    legend_swatches: list[str] = []
    legend_x_start = 740
    for idx, color in enumerate(PALETTE["heatmap"]):
        lx = legend_x_start + idx * 15
        legend_swatches.append(
            f'<rect x="{lx}" y="201" width="11" height="11" rx="2" fill="{color}"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none">
  {style}
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="16" fill="{PALETTE['card_bg']}" stroke="{PALETTE['border']}"/>
  <g{cls}>
    <text x="38" y="44" fill="{PALETTE['primary']}" font-family="{FONT_SERIF}" font-size="28">{title_prefix} <tspan fill="{PALETTE['muted']}" font-style="italic">{title_accent}</tspan></text>
    {"".join(cells)}
    {"".join(month_labels)}
    <circle cx="42" cy="207" r="3.5" fill="{PALETTE['primary']}"/>
    <text x="52" y="211" fill="{PALETTE['secondary']}" font-family="{FONT_SANS}" font-size="10" font-weight="600" letter-spacing="0.8">{footer_label}</text>
    <text x="708" y="211" fill="{PALETTE['secondary']}" font-family="{FONT_SANS}" font-size="10">Less</text>
    {"".join(legend_swatches)}
    <text x="822" y="211" fill="{PALETTE['secondary']}" font-family="{FONT_SANS}" font-size="10">More</text>
  </g>
</svg>
"""


def render_stats(
    profile: dict[str, Any],
    stats: dict[str, Any],
    font_css: str,
    animated: bool,
) -> str:
    """Render monthly bar chart and contribution streak metrics."""
    width, height = 900, 290
    style = build_svg_style(font_css, animated)
    cls = ' class="anim-bar"' if animated else ""

    eyebrow = escape(profile.get("stats", {}).get("eyebrow", "THE LAST 12 MONTHS ON GITHUB"))
    total = stats.get("total_contributions", 0)
    current_streak = stats.get("current_streak", 0)
    best_streak = stats.get("best_streak", 0)
    active_days = stats.get("active_days", 0)
    total_days = stats.get("total_days", 365)
    busiest_day = stats.get("busiest_day", 0)
    monthly = stats.get("monthly", [])

    max_count = max((m["count"] for m in monthly), default=1) or 1
    chart_base_y = 244
    max_bar_h = 104
    bar_w = 34
    bar_gap = 12
    chart_x = 38

    bars: list[str] = []
    for idx, month in enumerate(monthly):
        x = chart_x + idx * (bar_w + bar_gap)
        bar_h = max(4, round((month["count"] / max_count) * max_bar_h)) if month["count"] > 0 else 2
        y = chart_base_y - bar_h

        if month.get("is_peak"):
            fill = PALETTE["primary"]
        elif month.get("is_current"):
            fill = "#A1A1AA"
        else:
            fill = PALETTE["charcoal"]

        bars.append(
            f'<rect x="{x}" y="{y}" width="{bar_w}" height="{bar_h}" rx="4" fill="{fill}"{cls}/>'
        )
        if month.get("is_peak"):
            bars.append(
                f'<text x="{x + bar_w / 2}" y="{y - 6}" text-anchor="middle" '
                f'fill="{PALETTE["primary"]}" font-family="{FONT_SANS}" font-size="11" font-weight="700">{month["count"]}</text>'
            )
        bars.append(
            f'<text x="{x + bar_w / 2}" y="{chart_base_y + 18}" text-anchor="middle" '
            f'fill="{PALETTE["secondary"]}" font-family="{FONT_SANS}" font-size="11">{escape(month["label"])}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none">
  {style}
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="16" fill="{PALETTE['card_bg']}" stroke="{PALETTE['border']}"/>
  <g>
    <text x="38" y="42" fill="{PALETTE['secondary']}" font-family="{FONT_SANS}" font-size="11" font-weight="600" letter-spacing="1">{eyebrow}</text>
    <text x="38" y="88" fill="{PALETTE['primary']}" font-family="{FONT_SANS}" font-size="38" font-weight="700">{total} <tspan fill="{PALETTE['muted']}" font-family="{FONT_SERIF}" font-style="italic" font-weight="400" font-size="40">contributions</tspan></text>

    {"".join(bars)}

    <text x="630" y="64" fill="{PALETTE['primary']}" font-family="{FONT_SANS}" font-size="26" font-weight="700">{current_streak} <tspan font-family="{FONT_SERIF}" font-style="italic" font-weight="400">days</tspan></text>
    <text x="630" y="84" fill="{PALETTE['secondary']}" font-family="{FONT_SANS}" font-size="12">Current streak · Best {best_streak} days</text>
    <line x1="630" y1="104" x2="862" y2="104" stroke="{PALETTE['border']}"/>

    <text x="630" y="144" fill="{PALETTE['primary']}" font-family="{FONT_SANS}" font-size="26" font-weight="700">{active_days} <tspan fill="{PALETTE['secondary']}" font-weight="400">/ {total_days}</tspan></text>
    <text x="630" y="164" fill="{PALETTE['secondary']}" font-family="{FONT_SANS}" font-size="12">Days with contributions</text>
    <line x1="630" y1="184" x2="862" y2="184" stroke="{PALETTE['border']}"/>

    <text x="630" y="224" fill="{PALETTE['primary']}" font-family="{FONT_SANS}" font-size="26" font-weight="700">{busiest_day}</text>
    <text x="630" y="244" fill="{PALETTE['secondary']}" font-family="{FONT_SANS}" font-size="12">Contributions on the busiest day</text>
  </g>
</svg>
"""


def render_category_card(
    category: dict[str, Any],
    cat_stats: dict[str, Any],
    font_css: str,
    animated: bool,
) -> str:
    """Render one monochrome category card SVG."""
    width, height = 288, 182
    style = build_svg_style(font_css, animated)
    cls = ' class="anim-fade"' if animated else ""

    count = cat_stats.get("count", 0)
    lang_count = cat_stats.get("lang_count", 0)
    desc = category["description_template"].format(count=count, lang_count=lang_count)
    bg = category["bg_color"]
    fg = category["text_color"]
    muted = category["muted_color"]
    border_attr = f' stroke="{PALETTE["border"]}"' if bg.upper() == "#E4E4E7" else ""

    desc_svg = wrap_svg_lines(
        desc,
        width=32,
        x=24,
        start_y=130,
        line_height=18,
        fill=muted,
        font_size=12,
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none">
  {style}
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="{bg}"{border_attr}/>
  <g{cls}>
    <text x="24" y="34" fill="{muted}" font-family="{FONT_SANS}" font-size="11" font-weight="600" letter-spacing="1.1">{escape(category["label"])}</text>
    <text x="256" y="34" text-anchor="end" fill="{fg}" font-family="{FONT_SANS}" font-size="15">→</text>
    <text x="24" y="92" fill="{fg}" font-family="{FONT_SANS}" font-size="36" font-weight="700">{count} <tspan font-family="{FONT_SERIF}" font-style="italic" font-weight="400" font-size="38">repos</tspan></text>
    {desc_svg}
  </g>
</svg>
"""


def render_project_card(
    project: dict[str, Any],
    font_css: str,
    animated: bool,
) -> str:
    """Render one featured project card SVG."""
    width, height = 288, 162
    style = build_svg_style(font_css, animated)
    cls = ' class="anim-fade"' if animated else ""

    desc_svg = wrap_svg_lines(
        project["description"],
        width=33,
        x=22,
        start_y=64,
        line_height=17,
        fill=PALETTE["muted"],
        font_size=12,
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none">
  {style}
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="{PALETTE['project_bg']}" stroke="{PALETTE['border']}"/>
  <g{cls}>
    <circle cx="26" cy="33" r="4" fill="{project['dot_color']}"/>
    <text x="38" y="38" fill="{PALETTE['primary']}" font-family="{FONT_SANS}" font-size="15" font-weight="700">{escape(project['name'])}</text>
    {desc_svg}
    <text x="22" y="138" fill="{PALETTE['secondary']}" font-family="{FONT_SANS}" font-size="11" font-weight="500">{escape(project['stack'])}</text>
  </g>
</svg>
"""


def generate_all_svgs() -> list[Path]:
    """Generate both animated and static SVG assets from profile.json and GitHub stats."""
    profile = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    portrait_lines = (
        PORTRAIT_PATH.read_text(encoding="utf-8").splitlines()
        if PORTRAIT_PATH.exists()
        else []
    )
    font_css = load_font_face_css()
    stats = fetch_github_stats(
        username=profile["username"],
        categories=profile.get("categories", []),
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    for animated, suffix in [(True, ""), (False, "-static")]:
        files = {
            f"hero{suffix}.svg": render_hero(profile, portrait_lines, font_css, animated),
            f"heatmap{suffix}.svg": render_heatmap(profile, stats, font_css, animated),
            f"stats{suffix}.svg": render_stats(profile, stats, font_css, animated),
        }
        for category in profile.get("categories", []):
            cat_id = category["id"]
            cat_stats = stats["repos"]["categories"].get(cat_id, {"count": 0, "lang_count": 0})
            files[f"card-{cat_id}{suffix}.svg"] = render_category_card(
                category, cat_stats, font_css, animated
            )
        for project in profile.get("featured_projects", []):
            proj_id = project["id"]
            files[f"project-{proj_id}{suffix}.svg"] = render_project_card(
                project, font_css, animated
            )

        for filename, content in files.items():
            out_path = OUTPUT_DIR / filename
            out_path.write_text(content, encoding="utf-8")
            written.append(out_path)

    return written


if __name__ == "__main__":
    generated = generate_all_svgs()
    print(f"Generated {len(generated)} SVG files in {OUTPUT_DIR}")
