from __future__ import annotations

from collections import defaultdict
from datetime import date
from io import BytesIO
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageFont, features

from src.config import (
    FONT_DIR,
    IRAN_TIMEZONE,
    LOGO_CACHE_DIR,
    MAX_MATCHES_PER_PAGE,
    OUTPUT_DIR,
    POSTER_WIDTH,
)
from src.formatters import final_score, kickoff_label, persian_digits

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
except ImportError:  # Tests and fallback environments can still render Latin labels.
    arabic_reshaper = None
    get_display = None


BRAND_LOGO_PATH = Path(__file__).resolve().parent / "assets" / "hooshball_logo.jpg"
CHANNEL_URL = "T.me/Hooshball"

BACKGROUND = "#0B1220"
PANEL = "#121D2E"
PANEL_ALT = "#172438"
TEXT = "#F4F7FB"
MUTED = "#A9B6C8"
ACCENT = "#42C7A5"
LINE = "#26364B"

_FONT_DOWNLOAD_ATTEMPTED: set[str] = set()

FONT_URLS = {
    "regular": "https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/fonts/ttf/Vazirmatn-Regular.ttf",
    "bold": "https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/fonts/ttf/Vazirmatn-Bold.ttf",
}


def _has_raqm() -> bool:
    """Whether Pillow can shape and lay out Arabic/Persian text natively."""
    try:
        return features.check_feature("raqm")
    except (AttributeError, ValueError):
        return False


def _shape(text: str) -> str:
    # Without libraqm, use the explicit reshaping + bidi fallback.
    if _has_raqm() or arabic_reshaper is None or get_display is None:
        return text
    return get_display(arabic_reshaper.reshape(text))


def _ensure_font_file(weight: str) -> Path | None:
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    path = FONT_DIR / f"Vazirmatn-{weight.title()}.ttf"
    if path.exists() and path.stat().st_size > 20_000:
        return path
    if weight in _FONT_DOWNLOAD_ATTEMPTED:
        return None
    _FONT_DOWNLOAD_ATTEMPTED.add(weight)
    try:
        response = requests.get(FONT_URLS[weight], timeout=20)
        response.raise_for_status()
        if len(response.content) < 20_000:
            return None
        path.write_bytes(response.content)
        return path
    except (requests.RequestException, OSError) as exc:
        print(f"[RENDER] Persian font download failed ({weight}): {exc}")
        return None


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = _ensure_font_file("bold" if bold else "regular")
    if path:
        try:
            layout = ImageFont.Layout.RAQM if _has_raqm() else ImageFont.Layout.BASIC
            return ImageFont.truetype(str(path), size=size, layout_engine=layout)
        except OSError:
            pass
    # DejaVu Sans is present on GitHub's Ubuntu runners; it is a fallback only.
    fallback = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    try:
        layout = ImageFont.Layout.RAQM if _has_raqm() else ImageFont.Layout.BASIC
        return ImageFont.truetype(fallback, size=size, layout_engine=layout)
    except OSError:
        return ImageFont.load_default()


def _draw_fa(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    font: ImageFont.ImageFont,
    fill: str,
    anchor: str = "mm",
) -> None:
    value = str(text)
    if _has_raqm():
        draw.text(
            xy, value, font=font, fill=fill, anchor=anchor,
            direction="rtl", language="fa",
        )
    else:
        draw.text(xy, _shape(value), font=font, fill=fill, anchor=anchor)


def _fit_font(draw: ImageDraw.ImageDraw, text: str, max_width: int, base_size: int = 25) -> ImageFont.ImageFont:
    size = base_size
    while size > 11:
        candidate = _font(size, bold=True)
        if draw.textbbox((0, 0), text, font=candidate)[2] <= max_width:
            return candidate
        size -= 1
    return _font(11, bold=True)


def _team_logo(url: str | None, team_id: Any, size: int = 132) -> Image.Image | None:
    if not url:
        return None
    LOGO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    safe_id = str(team_id or "unknown").replace("/", "_")
    path = LOGO_CACHE_DIR / f"{safe_id}.png"
    if not path.exists():
        try:
            response = requests.get(url, timeout=12, headers={"User-Agent": "Mozilla/5.0"})
            response.raise_for_status()
            if not response.content:
                return None
            path.write_bytes(response.content)
        except (requests.RequestException, OSError) as exc:
            print(f"[RENDER] Team logo unavailable ({safe_id}): {exc}")
            return None
    try:
        with Image.open(path) as source:
            logo = source.convert("RGBA")
            logo.thumbnail((size, size), Image.Resampling.LANCZOS)
            return logo
    except OSError:
        path.unlink(missing_ok=True)
        return None


def _paste_team(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    team: dict[str, Any],
    *,
    side: str,
    center_y: int,
    card_left: int,
    card_right: int,
    logo_size: int,
    scale: float,
) -> None:
    name = str(team.get("name") or "Unknown")
    logo = _team_logo(team.get("logo"), team.get("id"), size=logo_size)

    # Move larger logos closer to the outer edge so team names keep enough room.
    logo_inset = 132 - int(max(0, logo_size - 132) * 0.36)
    if side == "home":
        logo_center_x = card_right - logo_inset
        logo_x = logo_center_x - logo_size // 2
        name_x = logo_x - int(16 * scale)
        anchor = "rm"
        max_width = name_x - (POSTER_WIDTH // 2 + int(50 * scale))
    else:
        logo_center_x = card_left + logo_inset
        logo_x = logo_center_x - logo_size // 2
        name_x = logo_x + logo_size + int(16 * scale)
        anchor = "lm"
        max_width = POSTER_WIDTH // 2 - int(50 * scale) - name_x
    max_width = max(110, int(max_width))

    if logo:
        logo_y = center_y - logo.height // 2
        canvas.paste(logo, (logo_x, logo_y), logo)
    else:
        radius = max(24, logo_size // 2 - 4)
        draw.ellipse(
            (
                logo_center_x - radius,
                center_y - radius,
                logo_center_x + radius,
                center_y + radius,
            ),
            fill="#263A52",
        )
        initials = name[:1].upper() if name else "?"
        draw.text(
            (logo_center_x, center_y),
            initials,
            font=_font(int(34 * scale), bold=True),
            fill=TEXT,
            anchor="mm",
        )

    base_size = int(33 * scale)
    words = name.split()
    best_wrap: tuple[str, str, int] | None = None

    # On tall cards, use two balanced lines for long club names instead of
    # shrinking the name until it becomes smaller than on a compact card.
    if scale >= 1.2 and len(words) > 1:
        minimum_size = max(18, int(base_size * 0.74))
        for split_at in range(1, len(words)):
            first = " ".join(words[:split_at])
            second = " ".join(words[split_at:])
            for candidate_size in range(base_size, minimum_size - 1, -1):
                candidate_font = _font(candidate_size, bold=True)
                first_width = draw.textbbox((0, 0), first, font=candidate_font)[2]
                second_width = draw.textbbox((0, 0), second, font=candidate_font)[2]
                if first_width <= max_width and second_width <= max_width:
                    if best_wrap is None or candidate_size > best_wrap[2]:
                        best_wrap = (first, second, candidate_size)
                    break

    if best_wrap:
        first, second, font_size = best_wrap
        team_font = _font(font_size, bold=True)
        line_offset = int(font_size * 0.56)
        draw.text(
            (name_x, center_y - line_offset),
            first,
            font=team_font,
            fill=TEXT,
            anchor=anchor,
        )
        draw.text(
            (name_x, center_y + line_offset),
            second,
            font=team_font,
            fill=TEXT,
            anchor=anchor,
        )
    else:
        team_font = _fit_font(draw, name, max_width, base_size)
        draw.text((name_x, center_y), name, font=team_font, fill=TEXT, anchor=anchor)


def _match_card(
    canvas: Image.Image,
    item: dict[str, Any],
    kind: str,
    y: int,
    *,
    height: int,
    margin: int,
    scale: float,
) -> int:
    draw = ImageDraw.Draw(canvas)
    x0, x1 = margin, POSTER_WIDTH - margin
    draw.rounded_rectangle(
        (x0, y, x1, y + height),
        radius=max(16, int(20 * min(scale, 1.3))),
        fill=PANEL,
        outline=LINE,
        width=2,
    )
    center_y = y + height // 2
    logo_size = int(132 * scale)
    teams = item.get("teams") or {}
    _paste_team(
        canvas,
        draw,
        teams.get("home") or {},
        side="home",
        center_y=center_y,
        card_left=x0,
        card_right=x1,
        logo_size=logo_size,
        scale=scale,
    )
    _paste_team(
        canvas,
        draw,
        teams.get("away") or {},
        side="away",
        center_y=center_y,
        card_left=x0,
        card_right=x1,
        logo_size=logo_size,
        scale=scale,
    )

    center_x = POSTER_WIDTH // 2
    if kind == "fixtures":
        label = kickoff_label(item)
        _draw_fa(
            draw,
            (center_x, center_y),
            label,
            _font(int(31 * scale), bold=True),
            ACCENT,
        )
    else:
        score, note = final_score(item)
        score_y = center_y - (int(8 * scale) if note else 0)
        _draw_fa(
            draw,
            (center_x, score_y),
            score,
            _font(int(34 * scale), bold=True),
            ACCENT,
        )
        if note:
            _draw_fa(
                draw,
                (center_x, center_y + int(42 * scale)),
                note,
                _font(max(15, int(17 * scale))),
                MUTED,
            )

    league = item.get("league") or {}
    round_name = league.get("round")
    if round_name:
        round_font = _fit_font(
            draw,
            str(round_name),
            POSTER_WIDTH - 220,
            max(12, int(13 * scale)),
        )
        draw.text(
            (center_x, y + height - int(28 * scale)),
            str(round_name),
            font=round_font,
            fill=MUTED,
            anchor="mm",
        )
    return y + height


def _group_chunks(items: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    if not items:
        return []
    page_count = (len(items) + MAX_MATCHES_PER_PAGE - 1) // MAX_MATCHES_PER_PAGE
    base_size, remainder = divmod(len(items), page_count)
    pages: list[list[dict[str, Any]]] = []
    start = 0
    for page_index in range(page_count):
        page_size = base_size + (1 if page_index < remainder else 0)
        pages.append(items[start : start + page_size])
        start += page_size
    return pages


def render_report(
    items: list[dict[str, Any]],
    *,
    kind: str,
    report_date: date,
    output_dir: Path | None = None,
) -> list[Path]:
    if kind not in {"fixtures", "results"}:
        raise ValueError(f"Unsupported report kind: {kind}")
    if not items:
        return []

    out_dir = output_dir or OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    pages = _group_chunks(items)
    outputs: list[Path] = []

    # Every page has the same height. The available content area is divided
    # evenly between match cards, so fewer matches get taller cards and more
    # matches get shorter cards without changing the poster dimensions.
    header_height = 205
    group_header_height = 62
    footer_space = 112
    target_poster_height = 3000
    match_gap = 10
    group_gap = 8

    for page_index, page_items in enumerate(pages, start=1):
        grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for item in page_items:
            league = item.get("league") or {}
            grouped[
                (
                    str(league.get("name") or "Unknown competition"),
                    str(league.get("country") or ""),
                )
            ].append(item)

        title = (
            "مسابقات ۲۴ ساعت آینده"
            if kind == "fixtures"
            else "نتایج مسابقات روز گذشته"
        )

        match_gaps = max(0, len(page_items) - 1) * match_gap
        group_gaps = max(0, len(grouped) - 1) * group_gap
        non_card_height = (
            header_height
            + len(grouped) * group_header_height
            + match_gaps
            + group_gaps
            + footer_space
        )

        available_card_height = target_poster_height - non_card_height
        card_height, extra_card_pixels = divmod(
            available_card_height, len(page_items)
        )

        # Keep the visual scale within sensible limits even when a page has
        # very few matches; the cards themselves still consume all available
        # vertical space and the poster dimensions remain fixed.
        scale = max(0.85, min(1.55, 1.0 + (card_height - 180) / 200 * 0.55))
        width_growth = (scale - 1.0) / 0.55
        card_margin = 48 - round(24 * width_growth)

        poster_height = target_poster_height
        canvas = Image.new("RGB", (POSTER_WIDTH, poster_height), BACKGROUND)
        draw = ImageDraw.Draw(canvas)

        draw.rounded_rectangle(
            (48, 42, POSTER_WIDTH - 48, 186),
            radius=28,
            fill=PANEL_ALT,
            outline=LINE,
            width=2,
        )
        try:
            with Image.open(BRAND_LOGO_PATH) as source_logo:
                brand = source_logo.convert("RGBA")
                brand.thumbnail((116, 116), Image.Resampling.LANCZOS)
                mask = Image.new("L", brand.size, 0)
                ImageDraw.Draw(mask).ellipse(
                    (0, 0, brand.width - 1, brand.height - 1), fill=255
                )
                brand.putalpha(mask)
                canvas.paste(brand, (70, 56), brand)
        except (OSError, ValueError) as exc:
            print(f"[RENDER] Channel logo unavailable: {exc}")

        draw.rounded_rectangle(
            (
                POSTER_WIDTH // 2 + 65,
                63,
                POSTER_WIDTH // 2 + 149,
                70,
            ),
            radius=4,
            fill=ACCENT,
        )
        _draw_fa(
            draw,
            (POSTER_WIDTH // 2 + 105, 118),
            title,
            _font(41, bold=True),
            TEXT,
        )

        y = header_height
        match_index = 0
        for group_index, ((league_name, country), matches) in enumerate(grouped.items()):
            label = f"{league_name}  |  {country}" if country else league_name
            draw.rounded_rectangle(
                (card_margin, y, POSTER_WIDTH - card_margin, y + 50),
                radius=14,
                fill="#1C2B40",
            )
            draw.rounded_rectangle(
                (POSTER_WIDTH - card_margin - 16, y + 10, POSTER_WIDTH - card_margin - 9, y + 40),
                radius=3,
                fill=ACCENT,
            )
            draw.text(
                (POSTER_WIDTH - card_margin - 34, y + 25),
                label,
                font=_fit_font(draw, label, POSTER_WIDTH - 180, 22),
                fill=TEXT,
                anchor="rm",
            )
            y += group_header_height

            for item in matches:
                current_card_height = card_height + (
                    1 if match_index < extra_card_pixels else 0
                )
                y = _match_card(
                    canvas,
                    item,
                    kind,
                    y,
                    height=current_card_height,
                    margin=card_margin,
                    scale=scale,
                )
                match_index += 1
                if match_index < len(page_items):
                    y = int(round(y + match_gap))

            if group_index < len(grouped) - 1:
                y += group_gap

        footer_y = poster_height - 76
        draw.line(
            (
                POSTER_WIDTH // 2 - 150,
                footer_y,
                POSTER_WIDTH // 2 + 150,
                footer_y,
            ),
            fill=LINE,
            width=2,
        )
        draw.rounded_rectangle(
            (
                POSTER_WIDTH // 2 - 6,
                footer_y - 3,
                POSTER_WIDTH // 2 + 6,
                footer_y + 3,
            ),
            radius=3,
            fill=ACCENT,
        )
        draw.text(
            (POSTER_WIDTH // 2, poster_height - 38),
            CHANNEL_URL,
            font=_font(24, bold=True),
            fill=ACCENT,
            anchor="mm",
        )

        suffix = f"_page{page_index}" if len(pages) > 1 else ""
        out_path = out_dir / f"{kind}_{report_date.isoformat()}{suffix}.png"
        canvas.save(out_path, format="PNG", optimize=True)
        outputs.append(out_path)
        print(f"[RENDER] Wrote {out_path}")

    return outputs
