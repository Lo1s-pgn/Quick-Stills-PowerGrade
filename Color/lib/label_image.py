"""Render label thumbnails: white text on black background."""

from __future__ import annotations

import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Customize thumbnail look here (RGB 0–255 for colors)
BACKGROUND_COLOR = (0, 0, 0)
TEXT_COLOR = (255, 255, 255)
FONT_PATHS = [
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
]
PADDING_RATIO = 0.08


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_PATHS:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _line_spacing(font: ImageFont.ImageFont) -> int:
    return max(4, int(getattr(font, "size", 24) * 0.15))


def _text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> tuple[int, int]:
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    return right - left, bottom - top


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    max_width: int,
) -> list[str]:
    words = text.split()
    if not words:
        return [""]

    lines: list[str] = []
    current: list[str] = []
    for word in words:
        trial = " ".join([*current, word]) if current else word
        if _text_size(draw, trial, font)[0] <= max_width:
            current.append(word)
            continue
        if current:
            lines.append(" ".join(current))
            current = [word]
        else:
            lines.extend(textwrap.wrap(word, width=max(1, len(word) // 2)) or [word])
    if current:
        lines.append(" ".join(current))
    return lines


def _block_size(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.ImageFont,
) -> tuple[int, int]:
    spacing = _line_spacing(font)
    max_w = 0
    total_h = 0
    for index, line in enumerate(lines):
        w, h = _text_size(draw, line, font)
        max_w = max(max_w, w)
        total_h += h
        if index < len(lines) - 1:
            total_h += spacing
    return max_w, total_h


def render_label_png(text: str, width: int, height: int, out_path: str | Path) -> None:
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    pad_x = int(width * PADDING_RATIO)
    pad_y = int(height * PADDING_RATIO)
    max_w = max(1, width - pad_x * 2)
    max_h = max(1, height - pad_y * 2)
    display_text = (text or "").strip() or "Untitled"

    lo, hi = 8, max(8, min(max_w, max_h))
    best_font = _load_font(lo)
    best_lines = [display_text]
    while lo <= hi:
        mid = (lo + hi) // 2
        font = _load_font(mid)
        lines = _wrap_text(probe, display_text, font, max_w)
        block_w, block_h = _block_size(probe, lines, font)
        if block_w <= max_w and block_h <= max_h:
            best_font, best_lines = font, lines
            lo = mid + 1
        else:
            hi = mid - 1

    image = Image.new("RGB", (width, height), BACKGROUND_COLOR)
    draw = ImageDraw.Draw(image)
    _, block_h = _block_size(draw, best_lines, best_font)
    y = (height - block_h) // 2
    spacing = _line_spacing(best_font)
    for index, line in enumerate(best_lines):
        line_w, line_h = _text_size(draw, line, best_font)
        draw.text(((width - line_w) // 2, y), line, fill=TEXT_COLOR, font=best_font)
        y += line_h + (spacing if index < len(best_lines) - 1 else 0)

    image.save(out_path, format="PNG")
