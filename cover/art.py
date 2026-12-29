"""Three cover squares drawn in code: scattered arrows, a Venn diagram and a chessboard.

Redraw them with: python art.py
"""
from pathlib import Path

import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "pictures"
SIZE = 1600                                     # drawn large, saved at half size
PIECES = Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans.ttf"
# the cover's own colors; the green is the one behind the dog
NAVY, GOLD, ORANGE, GREEN = "#18224A", "#F6C65B", "#F36834", "#2C7676"
BLUE, RED, PLUM, CREAM = "#8FC1EC", "#D8431F", "#7A3E78", "#FBF3E2"

# one arrow: color, x, y, length, and direction in degrees
ARROWS = [(PLUM, 0.3, 0.791, 0.284, 75), (RED, 0.645, 0.535, 0.356, 227),
          (ORANGE, 0.258, 0.216, 0.329, 342), (NAVY, 0.745, 0.202, 0.324, 33),
          (BLUE, 0.78, 0.809, 0.287, 124), (GREEN, 0.283, 0.414, 0.351, 170),
          (GOLD, 0.43, 0.67, 0.338, 261)]
# the Venn diagram: where its circles sit, and the color of each area by the circles it's in
CENTERS = [(.36, .375), (.64, .375), (.50, .625)]
OVERLAPS = {"": "#FEFEFE", "0": GOLD, "1": ORANGE, "2": BLUE,
            "01": RED, "02": GREEN, "12": PLUM, "012": NAVY}
# the chess position from Chapter 1, and the three moves suggested for the bishop on c4
POSITION = "r1bqkb1r/ppp2ppp/5n2/n2Pp1N1/2B5/8/PPPP1PPP/RNBQK2R"
MOVES = [("a5", RED), ("b3", ORANGE), ("b5", GREEN)]


def rgb(color):
    return np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], float)


def save(img, name):
    img = Image.fromarray(np.clip(img, 0, 255).astype("uint8"))
    img.resize((SIZE // 2,) * 2, Image.LANCZOS).save(OUT / f"{name}.png")


def arrows():
    """A few thin arrows on white, in the cover's colors, pointing every which way."""
    yy, xx = np.mgrid[:SIZE, :SIZE] / SIZE
    img = np.full((SIZE, SIZE, 3), 254.)
    for color, x, y, length, angle in ARROWS:
        a = np.radians(angle)
        along = (xx - x) * np.cos(a) + (yy - y) * np.sin(a)
        off = np.abs((yy - y) * np.cos(a) - (xx - x) * np.sin(a))
        shaft = np.hypot(np.maximum(np.abs(along) - length / 2, 0), off)
        back, out = length / 2 - along, off                     # the head: two strokes back from the tip
        t = np.clip((back * .8 + out * .6) / .08, 0, 1)
        head = np.hypot(back - t * .064, out - t * .048)
        mask = np.clip(.5 - (np.minimum(shaft, head) - .0054) * SIZE / 2, 0, 1)[..., None]
        img = img * (1 - mask) + rgb(color) * mask
    save(img, "arrows")


def circles():
    """A Venn diagram: three overlapping circles, with a color for every overlap."""
    yy, xx = np.mgrid[:SIZE, :SIZE] / SIZE
    inside = [np.clip(.5 - (np.hypot(xx - x, yy - y) - .275) * SIZE / 2, 0, 1) for x, y in CENTERS]
    img = np.zeros((SIZE, SIZE, 3))
    for which, color in OVERLAPS.items():
        share = np.prod([c if str(k) in which else 1 - c for k, c in enumerate(inside)], axis=0)
        img += rgb(color) * share[..., None]
    save(img, "circles")


def chess():
    """The chessboard from Chapter 1, with an arrow for each suggested move."""
    img = Image.new("RGB", (SIZE, SIZE), CREAM)
    draw, q = ImageDraw.Draw(img), SIZE / 8
    font = ImageFont.truetype(str(PIECES), round(q * .86))
    for row, line in enumerate(POSITION.split("/")):
        line = "".join(" " * int(c) if c.isdigit() else c for c in line)
        for col, piece in enumerate(line):
            if (row + col) % 2:
                draw.rectangle([col * q, row * q, (col + 1) * q, (row + 1) * q], fill=BLUE)
            if piece != " ":
                shape, white = dict(zip("kqrbnp", "♚♛♜♝♞♟"))[piece.lower()], piece.isupper()
                draw.text(((col + .5) * q, (row + .53) * q), shape, font=font, anchor="mm", fill="#FFFFFF" if white else NAVY,
                          stroke_width=round(q * (.045 if white else .012)), stroke_fill=NAVY)

    middle = lambda square: np.array([ord(square[0]) - 96.5, 8.5 - int(square[1])]) * q
    for square, color in MOVES:
        start, end = middle("c4"), middle(square)
        ahead = (end - start) / np.hypot(*(end - start))
        side = np.array([-ahead[1], ahead[0]]) * q
        start, end = start + ahead * q * .40, end - ahead * q * (.44 if square == "a5" else .06)
        neck = end - ahead * q * .32
        draw.polygon([tuple(p) for p in (start + side * .08, neck + side * .08, neck + side * .20, end,
                                         neck - side * .20, neck - side * .08, start - side * .08)], fill=color)
    save(np.asarray(img), "chess")


if __name__ == "__main__":
    arrows()
    circles()
    chess()
