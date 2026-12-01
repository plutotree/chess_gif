from chess_gif.create_frame import ChessImage
from chess import pgn as pgn_reader
from chess import flip_vertical, Board
from PIL import Image
import os, io
import errno
from .constants import ICE_THEME


def _shared_palette(frames, colors=255):
    """Build one median-cut palette from the colours used across *all* frames.

    Pillow's median cut weighs colours by how often they occur, so every
    distinct colour is repeated in proportion to its pixel count, scaled down
    to keep the swatch small. ``colors`` leaves one index free for Pillow to
    use as transparency when it writes the delta frames.
    """
    counts = {}
    for frame in frames:
        for count, rgb in frame.getcolors(frame.width * frame.height):
            counts[rgb] = counts.get(rgb, 0) + count

    scale = 100_000 / sum(counts.values())
    swatch = []
    for rgb, count in counts.items():
        swatch.extend([rgb] * max(1, round(count * scale)))

    palette_image = Image.new("RGB", (len(swatch), 1))
    palette_image.putdata(swatch)
    return palette_image.quantize(
        colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    )


def _write_delta_gif(frames, gif_file_path, duration_ms):
    """Write one shared-palette GIF and store only the pixels that changed.

    ``duration_ms`` is the time in milliseconds that each move stays on
    screen. The GIF delay field is capped at 655.35 seconds.
    """
    if not frames:
        raise ValueError("Cannot write a GIF with no frames.")

    frames = [frame if frame.mode == "RGB" else frame.convert("RGB") for frame in frames]

    # One palette for every frame, no dither: unchanged squares keep the same
    # color index, and colours that only appear after the first frame (e.g.
    # highlights) are still represented faithfully.
    palette_image = _shared_palette(frames)
    indexed = [
        frame.quantize(palette=palette_image, dither=Image.Dither.NONE)
        for frame in frames
    ]
    duration_ms = min(655_350, max(0, int(round(float(duration_ms)))))

    # Pillow compares these indexes, crops to that rectangle, and writes
    # unchanged pixels inside it as transparent.
    indexed[0].save(
        gif_file_path,
        format="GIF",
        save_all=True,
        append_images=indexed[1:],
        duration=duration_ms,
        loop=0,
        optimize=True,
        disposal=1,
        palette=palette_image.getpalette(),
    )


class GIFMaker:
    """
    Class for converting a chess ``PGN`` file to a ``GIF``.

    Parameters
    ----------
    pgn_file_path : str
        Path to the source PGN file to be convereted to GIF.

    Other Parameters
    ----------------
    colors : `tuple`, optional
        colors for white and black squares.. Default `` ('#dee3e6','#8ca2ad') ``.
    piece_theme : `str`, optional
        Choose one of the available piece_themes.
        Default ``merida``.
    side : `int`, optional
        Size of the side of a single chess-square in pixels. Default ``70``.
    h_margin : `int`, optional
        Black horizontal margin around the chess_board to be rendered in the GIF.
        Default ``0``.
    v_margin : `int`, optional
        Black vertical margin around the chess_board to be rendered in the GIF.
        Default ``0``.
    delay : `float`, optional
        Delay in milliseconds betweeen individual moves.
        Default ``1000``.


    Example
    --------
    >>> from chess_gif.gif_maker import Gifmaker
    >>> obj = Gifmaker('game.pgn')
    >>> obj.make_gif('chess_game.gif)

    | ``chess_game.gif`` will be created in the current working directory.

    .. image:: ../docs/chess_game.gif

    |
    | The resolution of the images is adjustable by changing the side keyword argument.


    Note
    ----
        Following are the available piece-themes:

        **{ 'alpha', 'california' , 'cardinal' , 'cburnett' , 'chess7' , 'chessnut' , 'companion' , 'dubrovny' , 'fantasy' , 'fresca' , 'gioco' , 'icpieces' , 'kosal' , 'leipzig' , 'letter' , 'libra' , 'maestro' , 'merida' , 'mono' , 'pirouetti' , 'pixel' , 'reillycraig' , 'riohacha' , 'shapes' , 'spatial' , 'staunty' , 'tatiana' }**.

        These are the publicly available themes taken from **lichess.org's** amazing `repository-lila <https://github.com/ornicar/lila>`_ .

    """

    def __init__(self, **kwargs: dict):

        # Set all the kwargs to default values if not provided
        kwargs.setdefault("colors", ICE_THEME)
        kwargs.setdefault("piece_theme", "merida")
        kwargs.setdefault("side", 70)
        kwargs.setdefault("h_margin", 0)
        kwargs.setdefault("v_margin", 0)
        kwargs.setdefault("delay", 1000)

        self.kwargs = kwargs

    def make_gif_from_pgn_string(
        self, pgn_string: str, gif_file_path: str = "chess.gif"
    ):
        """
        Makes gif for the loaded pgn at the specified destination file path.

        Parameters
        ----------
        pgn_string  : string
            A valid pgn string

        gif_file_path : str
            Destination directory to store the gif file.
        """
        pgn_file = io.StringIO(pgn_string)
        self.__make_gif(pgn_file, gif_file_path)

    def make_gif_from_pgn_file(
        self, pgn_file_path: str, gif_file_path: str = "chess.gif"
    ):
        """
        Makes gif for the loaded pgn at the specified destination file path.

        Parameters
        ----------
        pgn_file_path : str
            A pgn file containing chess game

        gif_file_path : str
            Destination directory to store the gif file.
        """
        # Check if file exists
        if not os.path.isfile(pgn_file_path):
            raise FileNotFoundError(
                errno.ENOENT, os.strerror(errno.ENOENT), pgn_file_path
            )

        pgn_file = open(pgn_file_path, 'r')
        self.__make_gif(pgn_file, gif_file_path)

    def __make_gif(self, pgn_file: str, gif_file_path: str):
        """
        Makes gif for the loaded pgn at the specified destination file path.

        Parameters
        ----------
        pgn_file : file
            A valid pgn string or

        gif_file_path : str
            Destination directory to store the gif file.
        """
        chess_game = pgn_reader.read_game(pgn_file)
        board_states = [Board()]

        main_line_itr = chess_game.mainline()
        for node in main_line_itr:
            if node.parent is not None:
                current_board = node.board()
                board_states.append(current_board)

        obj = ChessImage(
            colors=self.kwargs["colors"],
            side=self.kwargs["side"],
            piece_theme=self.kwargs["piece_theme"],
            h_margin=self.kwargs["h_margin"],
            v_margin=self.kwargs["v_margin"],
        )

        frames = list(map(lambda x: obj.create_board_image(x), board_states))
        _write_delta_gif(frames, gif_file_path, self.kwargs["delay"])


if __name__ == "__main__":
    pass
