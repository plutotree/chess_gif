"""
Read a PGN file and write a GIF of the game.

Usage
-----
    python examples/pgn_to_gif.py game.pgn            # -> game.gif, next to the PGN
    python examples/pgn_to_gif.py game.pgn out.gif    # explicit output path
"""
import sys
from pathlib import Path

from PIL import Image, ImageSequence

from chess_gif.gif_maker import GIFMaker

# Time each position stays on screen, in milliseconds.
DELAY = 1000


def main(argv):
    if not argv or len(argv) > 2:
        print(__doc__)
        return 2

    pgn_path = Path(argv[0])
    gif_path = Path(argv[1]) if len(argv) > 1 else pgn_path.with_suffix(".gif")

    if not pgn_path.is_file():
        print(f"PGN file not found: {pgn_path}")
        return 1

    GIFMaker(delay=DELAY).make_gif_from_pgn_file(str(pgn_path), str(gif_path))

    with Image.open(gif_path) as gif:
        frames = sum(1 for _ in ImageSequence.Iterator(gif))
        width, height = gif.size
    print(f"{pgn_path.name} -> {gif_path}  ({frames} frames, {width}x{height}, "
          f"{gif_path.stat().st_size / 1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
