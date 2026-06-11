from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .models import DraftBundle, RepoCandidate
from .utils import clean_markdown_inline, ensure_dir, truncate_text


CARD_WIDTH = 1400
CARD_HEIGHT = 1000
MARGIN = 72


def render_card(repo: RepoCandidate, draft: DraftBundle, output_path: Path) -> Path:
    ensure_dir(output_path.parent)
    image = Image.new("RGB", (CARD_WIDTH, CARD_HEIGHT), "#F7F9FC")
    draw = ImageDraw.Draw(image)
    fonts = _load_fonts()

    draw.rounded_rectangle((40, 40, CARD_WIDTH - 40, CARD_HEIGHT - 40), radius=28, fill="#FFFFFF", outline="#D8DEE8", width=2)
    draw.text((MARGIN, 76), "GitHub Trending", fill="#57606A", font=fonts["label"])
    draw.text((MARGIN, 126), repo.name, fill="#111827", font=fonts["title"])
    draw.text((MARGIN, 204), repo.repo, fill="#2563EB", font=fonts["subtitle"])

    stats_y = 280
    _pill(draw, (MARGIN, stats_y), f"Stars {repo.stars:,}", fonts["pill"])
    _pill(draw, (MARGIN + 230, stats_y), f"Forks {repo.forks:,}", fonts["pill"])
    if repo.stars_today:
        _pill(draw, (MARGIN + 460, stats_y), f"Today +{repo.stars_today:,}", fonts["pill"])
    if repo.language:
        _pill(draw, (MARGIN + 740, stats_y), repo.language, fonts["pill"])

    desc = truncate_text(repo.description or draft.title, 120)
    _wrapped_text(draw, desc, (MARGIN, 370), max_width=1180, font=fonts["body"], fill="#1F2937", line_gap=12, max_lines=3)

    table_top = 520
    draw.rounded_rectangle((MARGIN, table_top, CARD_WIDTH - MARGIN, 870), radius=18, fill="#F9FAFB", outline="#E5E7EB", width=2)
    draw.text((MARGIN + 28, table_top + 26), "为什么值得看", fill="#111827", font=fonts["section"])
    y = table_top + 92
    bullets = [clean_markdown_inline(item) for item in (draft.bullets or repo.score_reasons)]
    for item in bullets[:4]:
        if y > 810:
            break
        draw.ellipse((MARGIN + 34, y + 12, MARGIN + 46, y + 24), fill="#2563EB")
        y = _wrapped_text(draw, truncate_text(item, 86), (MARGIN + 64, y), max_width=1080, font=fonts["small"], fill="#374151", line_gap=8, max_lines=2)
        y += 18

    footer = repo.url
    draw.text((MARGIN, 912), footer, fill="#2563EB", font=fonts["footer"])
    image.save(output_path)
    return output_path


def _load_fonts() -> dict[str, ImageFont.FreeTypeFont | ImageFont.ImageFont]:
    candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
    ]
    font_path = next((path for path in candidates if Path(path).exists()), None)
    if not font_path:
        default = ImageFont.load_default()
        return {key: default for key in ["label", "title", "subtitle", "pill", "body", "section", "small", "footer"]}
    return {
        "label": ImageFont.truetype(font_path, 30),
        "title": ImageFont.truetype(font_path, 70),
        "subtitle": ImageFont.truetype(font_path, 34),
        "pill": ImageFont.truetype(font_path, 26),
        "body": ImageFont.truetype(font_path, 42),
        "section": ImageFont.truetype(font_path, 34),
        "small": ImageFont.truetype(font_path, 31),
        "footer": ImageFont.truetype(font_path, 28),
    }


def _pill(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font: ImageFont.ImageFont) -> None:
    x, y = xy
    box = draw.textbbox((x, y), text, font=font)
    width = box[2] - box[0] + 42
    height = box[3] - box[1] + 24
    draw.rounded_rectangle((x, y, x + width, y + height), radius=height // 2, fill="#EFF6FF", outline="#BFDBFE")
    draw.text((x + 21, y + 10), text, fill="#1D4ED8", font=font)


def _wrapped_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    xy: tuple[int, int],
    max_width: int,
    font: ImageFont.ImageFont,
    fill: str,
    line_gap: int,
    max_lines: int | None = None,
) -> int:
    x, y = xy
    line = ""
    lines = 0
    for token in _wrap_tokens(text):
        candidate = line + token
        if draw.textlength(candidate, font=font) <= max_width:
            line = candidate
            continue
        if max_lines is not None and lines >= max_lines - 1:
            draw.text((x, y), _fit_ellipsis(draw, line, max_width, font), fill=fill, font=font)
            return y + _line_height(font) + line_gap
        if line:
            draw.text((x, y), line.rstrip(), fill=fill, font=font)
            lines += 1
            y += _line_height(font) + line_gap
            line = token.lstrip()
        else:
            fitted, rest = _split_long_token(draw, token, max_width, font)
            draw.text((x, y), fitted, fill=fill, font=font)
            lines += 1
            y += _line_height(font) + line_gap
            line = rest
    if line:
        draw.text((x, y), line, fill=fill, font=font)
        y += _line_height(font) + line_gap
    return y


def _line_height(font: ImageFont.ImageFont) -> int:
    bbox = font.getbbox("国")
    return bbox[3] - bbox[1]


def _wrap_tokens(text: str) -> list[str]:
    import re

    return re.findall(r"[\u4e00-\u9fff]|[^\u4e00-\u9fff\s]+|\s+", text)


def _split_long_token(
    draw: ImageDraw.ImageDraw,
    token: str,
    max_width: int,
    font: ImageFont.ImageFont,
) -> tuple[str, str]:
    fitted = ""
    for char in token:
        if draw.textlength(fitted + char, font=font) > max_width:
            return fitted, token[len(fitted) :]
        fitted += char
    return fitted, ""


def _fit_ellipsis(draw: ImageDraw.ImageDraw, text: str, max_width: int, font: ImageFont.ImageFont) -> str:
    text = text.rstrip()
    while text and draw.textlength(text + "…", font=font) > max_width:
        text = text[:-1].rstrip()
    return text + "…"
