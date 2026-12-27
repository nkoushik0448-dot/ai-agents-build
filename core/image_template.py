"""Image templates (Pillow). Programmatic only — faces/logo are never
AI-redrawn. Agent 1: logo pasted whole/uncut, aspect preserved, on a
poster card. Agent 2: simple LinkedIn text card.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _font(size: int):
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _wrap(draw, text, font, max_width):
    """Word-wrap by measured pixel width. Never drops a word."""
    lines = []
    for para in text.split("\n"):
        line = ""
        for word in para.split():
            trial = f"{line} {word}".strip()
            if line and draw.textlength(trial, font=font) > max_width:
                lines.append(line)
                line = word
            else:
                line = trial
        if line:
            lines.append(line)
    return lines


def team_poster(headline: str, logo_path: Path, out_path: Path) -> Path:
    """1080x1080 poster; logo whole/uncut at top centre, bold team name."""
    W = H = 1080
    img = Image.new("RGB", (W, H), (10, 61, 145))  # YSRCP blue family
    d = ImageDraw.Draw(img)
    y = 60
    if logo_path and Path(logo_path).exists():
        logo = Image.open(logo_path).convert("RGBA")
        logo.thumbnail((420, 420))  # resize only — never crop
        img.paste(logo, ((W - logo.width) // 2, y), logo)
        y += logo.height + 40
    else:
        d.text((W // 2, y), "[logo file missing]", font=_font(36),
               fill=(255, 255, 255), anchor="ma")
        y += 100
    d.text((W // 2, y), "YS JAGAN 2.0 TEAM CANADA", font=_font(52),
           fill=(255, 255, 255), anchor="ma")
    y += 110
    for line in _wrap(d, headline, _font(44), W - 140):
        d.text((W // 2, y), line, font=_font(44), fill=(255, 235, 180), anchor="ma")
        y += 58
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, quality=92)
    return out_path


def linkedin_card(headline: str, out_path: Path) -> Path:
    """1200x627 LinkedIn card."""
    W, H = 1200, 627
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 14], fill=(10, 102, 194))  # LinkedIn blue bar
    y = 90
    for line in _wrap(d, headline, _font(52), W - 160):
        d.text((80, y), line, font=_font(52), fill=(20, 20, 20))
        y += 68
    d.text((80, H - 90), "Koushik Narala — Guidewire → AI Engineering",
           font=_font(34), fill=(90, 90, 90))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, quality=92)
    return out_path
