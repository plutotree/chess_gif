"""
Render a preview sheet of every installed piece theme.

Usage
-----
    python examples/piece_themes.py [out.png]     # default: ./piece_themes.png

Each cell shows the back rank and pawns of both sides (an 8x4 strip of the
starting position) drawn with chess_gif's own renderer, so it is exactly what
GIFMaker produces for that theme. Themes whose piece files are incomplete are
listed as unusable instead of being drawn.
"""
import os
import sys
from importlib import resources

import chess
from PIL import Image, ImageDraw, ImageFont

from chess_gif.constants import BROWN_YELLOW_THEME
from chess_gif.create_frame import ChessImage, PIECE_FILES

SIDE = 36          # pixels per square
COLS = 4           # themes per row
PAD = 14           # padding around each cell
LABEL_H = 26       # height of the theme-name label
BG = (250, 250, 248)


def missing_piece_files(theme_dir):
    return [f"{piece}.svg" for piece in PIECE_FILES if not (theme_dir / f"{piece}.svg").is_file()]


def theme_strip(theme):
    """8x4 strip: black back rank + pawns on top, white pawns + back rank below."""
    board_img = ChessImage(colors=BROWN_YELLOW_THEME, side=SIDE, piece_theme=theme)
    img = board_img.create_board_image(chess.Board())
    w = 8 * SIDE
    top = img.crop((0, 0, w, 2 * SIDE))
    bottom = img.crop((0, 6 * SIDE, w, 8 * SIDE))
    strip = Image.new("RGB", (w, 4 * SIDE))
    strip.paste(top, (0, 0))
    strip.paste(bottom, (0, 2 * SIDE))
    return strip


def main(argv):
    out_path = argv[0] if argv else "piece_themes.png"
    piece_root = resources.files("chess_gif") / "data" / "piece"
    themes = sorted(d.name for d in piece_root.iterdir() if d.is_dir())

    cells = []
    for theme in themes:
        missing = missing_piece_files(piece_root / theme)
        if missing:
            cells.append((theme, None, f"unusable: {len(missing)} of {len(PIECE_FILES)} piece files missing"))
            continue
        # Rendered one theme at a time: ChessImage rasterizes the piece PNGs
        # into a shared directory, so a theme must be fully drawn before the
        # next one starts.
        cells.append((theme, theme_strip(theme), ""))

    strip_w, strip_h = 8 * SIDE, 4 * SIDE
    cell_w, cell_h = strip_w + 2 * PAD, strip_h + LABEL_H + 2 * PAD
    rows = -(-len(cells) // COLS)
    sheet = Image.new("RGB", (COLS * cell_w, rows * cell_h), BG)
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=18)
    small = ImageFont.load_default(size=13)

    for i, (theme, strip, note) in enumerate(cells):
        x, y = (i % COLS) * cell_w, (i // COLS) * cell_h
        box = (x + PAD, y + PAD, x + PAD + strip_w, y + PAD + strip_h)
        draw.rectangle((box[0] - 1, box[1] - 1, box[2], box[3]), outline=(200, 200, 200))
        color = (40, 40, 40)
        if strip is None:
            draw.rectangle(box, fill=(235, 235, 235))
            draw.text((x + cell_w // 2, y + PAD + strip_h // 2), note, fill=(150, 60, 60),
                      font=small, anchor="mm")
            color = (150, 60, 60)
        else:
            sheet.paste(strip, box[:2])
        draw.text((x + cell_w // 2, y + PAD + strip_h + LABEL_H // 2), theme,
                  fill=color, font=font, anchor="mm")

    sheet.save(out_path)
    print(f"{sum(strip is not None for _, strip, _ in cells)} of {len(cells)} themes drawn -> "
          f"{out_path}  ({sheet.size[0]}x{sheet.size[1]}, {os.path.getsize(out_path) / 1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
