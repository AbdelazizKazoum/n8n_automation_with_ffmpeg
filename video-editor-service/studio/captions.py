"""Measured bilingual captions; word indices remain those of the audio alignment."""
from functools import lru_cache
from PIL import Image, ImageDraw
from art import font
from .renderer import INK, PAPER, GOLD


def words(text):
    return text.replace(" !", " !").replace(" ?", " ?").split(" ")


def wrap(text, size, width, weight="Heavy"):
    """Return lines of (text, original word index), splitting oversized tokens safely."""
    f = font(size, weight)
    lines, line, used = [], [], 0
    for index, token in enumerate(words(text)):
        pieces, piece = [], ""
        for char in token:
            if piece and f.getlength(piece + char) > width:
                pieces.append(piece)
                piece = ""
            piece += char
        pieces.append(piece)
        for part in pieces:
            length = f.getlength(part)
            gap = f.getlength(" ") if line else 0
            if line and used + gap + length > width:
                lines.append(line)
                line, used, gap = [], 0, 0
            line.append((part, index))
            used += gap + length
    return lines + ([line] if line else [])


@lru_cache(128)
def layout(fr, en, width=1728):
    # Preserve a phone-readable floor, rather than scaling a sentence to one line.
    for fs, es in ((74, 62), (70, 60), (68, 58)):
        french, english = wrap(fr, fs, width), wrap(en, es, width, "Medium")
        height = 40 + len(french) * (fs + 12) + 18 + len(english) * (es + 10) + 30
        height = max(286, height)
        if height <= 529:
            return fs, es, french, english, height
    raise ValueError("Caption exceeds the readable bilingual area; split it into matched French/English units")


def draw_lines(d, lines, size, y, width, fill, weight="Heavy", current=-1, highlight=False):
    f = font(size, weight)
    ascent = f.getmetrics()[0]
    gap = f.getlength(" ")
    for line in lines:
        baseline = y + ascent
        length = sum(f.getlength(token) for token, _ in line) + gap * (len(line) - 1)
        x = (width - length) / 2
        for token, index in line:
            active = highlight and index == current
            d.text((x, baseline), token, GOLD if active else fill, font=f, anchor="ls")
            length = f.getlength(token)
            if active:
                d.rounded_rectangle((x, y + size + 3, x + length, y + size + 8), 2, GOLD)
            x += length + gap
        y += size + (12 if weight == "Heavy" else 10)
    return y


@lru_cache(24)
def caption(fr, en, current, reserve=0):
    fs, es, french, english, height = layout(fr, en)
    panel = Image.new("RGB", (1920, max(height, reserve)), INK)
    d = ImageDraw.Draw(panel)
    y = draw_lines(d, french, fs, 40, 1920, PAPER, current=current, highlight=True)
    draw_lines(d, english, es, y + 18, 1920, "#d4e0e6", "Medium")
    return panel
