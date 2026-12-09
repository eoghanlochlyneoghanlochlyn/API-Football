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

    # Fixed poster dimensions for every page, whether it contains 6 or 12 matches.
    poster_height = 3000
    header_height = 205
    group_header_height = 62
    card_height = 160
    footer_space = 112
    group_gap = 10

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

        group_gaps = max(0, len(grouped) - 1) * group_gap
        fixed_content_height = (
            header_height
            + len(grouped) * group_header_height
            + len(page_items) * card_height
            + group_gaps
            + footer_space
        )

        # Distribute all remaining vertical space between match cards.
        remaining_space = max(0, poster_height - fixed_content_height)
        match_gap = (
            remaining_space / (len(page_items) - 1)
            if len(page_items) > 1
            else 0
        )

        canvas = Image.new(
            "RGB",
            (POSTER_WIDTH, poster_height),
            BACKGROUND,
        )
        draw = ImageDraw.Draw(canvas)

        draw.rounded_rectangle(
            (48, 42, POSTER_WIDTH - 48, 186),
            radius=28,
            fill=PANEL_ALT,
            outline=LINE,
            width=2,
        )

        # Integrate the channel emblem into the poster header as a native brand element.
        try:
            with Image.open(BRAND_LOGO_PATH) as source_logo:
                brand = source_logo.convert("RGBA")
                brand.thumbnail((116, 116), Image.Resampling.LANCZOS)
                mask = Image.new("L", brand.size, 0)
                ImageDraw.Draw(mask).ellipse(
                    (0, 0, brand.width - 1, brand.height - 1),
                    fill=255,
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
                (48, y, POSTER_WIDTH - 48, y + 50),
                radius=14,
                fill="#1C2B40",
            )
            draw.rounded_rectangle(
                (POSTER_WIDTH - 64, y + 10, POSTER_WIDTH - 57, y + 40),
                radius=3,
                fill=ACCENT,
            )
            draw.text(
                (POSTER_WIDTH - 82, y + 25),
                label,
                font=_fit_font(draw, label, POSTER_WIDTH - 180, 22),
                fill=TEXT,
                anchor="rm",
            )

            y += group_header_height

            for item in matches:
                y = _match_card(canvas, item, kind, y)
                match_index += 1

                # The same calculated spacing is used between all match cards.
                if match_index < len(page_items):
                    y += match_gap

            # Keep a small separation between competition groups.
            if group_index < len(grouped) - 1:
                y += group_gap

        # A consistent footer appears on every page, including multi-page reports.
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
