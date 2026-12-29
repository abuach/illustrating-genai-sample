"""The cover: a collage of pictures from the book and three drawn in code.

The squares between the pictures are the chapter list, in order. The
arrows, Venn diagram and chessboard come from art.py.
Redraw cover.png with: python collage.py
"""
import base64, io, subprocess, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
FONTS = (HERE / "fonts").as_uri()
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = f"""@font-face{{font-family:G;src:url({FONTS}/EBGaramond-Regular.ttf)}}
@font-face{{font-family:G;font-style:italic;src:url({FONTS}/EBGaramond-Italic.ttf)}}
@font-face{{font-family:G;font-weight:700;src:url({FONTS}/EBGaramond-Bold.ttf)}}
@font-face{{font-family:M;src:url({FONTS}/IBMPlexMono-Medium.ttf)}}
@font-face{{font-family:M;font-weight:700;src:url({FONTS}/IBMPlexMono-Bold.ttf)}}
body{{margin:0}}svg{{display:block}}.g{{font-family:G}}.m{{font-family:M}}"""

NAVY, CREAM, ORANGE = "#18224A", "#FBF3E2", "#F36834"
PEACH, SKY, GOLD = "#FBC9AE", "#BFD3EC", "#F6C65B"
TOP, CELL, GAP = 120, 1600 / 6, 8

# picture: (column, row, size in cells, dark ink, light ink); no inks = full color.
# A third ink and its brightness color the grays in between.
PICTURES = {
    "dinosaur": (0, 0, 3), "arrows": (5, 0, 1), "kangaroo": (4, 1, 2, NAVY, CREAM, "#9CC3E6", .8),
    "circles": (3, 3, 1), "machines": (1, 3, 1, NAVY, SKY),
    "shiba": (2, 4, 1, NAVY, "#FFDCC2", "#2E7D7A", .38), "dinner": (5, 3, 1, NAVY, ORANGE),
    "thinker": (1, 4, 1, NAVY, GOLD), "chess": (1, 5, 1), "bears": (3, 4, 2, NAVY, CREAM, "#C98448", .6),
    "forest": (5, 4, 1, "#12403C", "#CFE3C4"),
}
# the chapter list: lines of the title, column, row, fill
CHAPTERS = [(["The", "Prediction", "Machine"], 3, 0, ORANGE), (["Prompting"], 4, 0, CREAM), (["Tokens"], 3, 1, SKY),
            (["Semantics"], 3, 2, PEACH), (["Metacoding"], 0, 3, GOLD), (["Augmentation"], 2, 3, CREAM),
            (["Agentic"], 4, 3, PEACH), (["Thinking"], 0, 4, SKY), (["Multimodal"], 0, 5, CREAM),
            (["Efficiency"], 2, 5, ORANGE), (["Responsible"], 5, 5, GOLD)]


def picture(name, px, inks):
    im = Image.open(HERE / f"pictures/{name}.png").convert("RGB")
    im = ImageOps.fit(im, (px, px), Image.LANCZOS)
    if inks:                                    # reprint line art in two inks
        g = np.asarray(ImageOps.autocontrast(im.convert("L"), cutoff=1), float) / 255
        dark, light, mid, at = inks if len(inks) == 4 else (*inks, inks[1], 1)
        stops = [0, at, 1.001]
        im = Image.fromarray(np.stack([np.interp(g, stops, [int(c[i:i + 2], 16) for c in (dark, mid, light)])
                                       for i in (1, 3, 5)], -1).astype("uint8"))
    buf = io.BytesIO(); im.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def collage():
    out = [f'<rect width="1600" height="2400" fill="{NAVY}"/>']
    box = lambda c, r, n: (c * CELL + GAP / 2, TOP + r * CELL + GAP / 2, n * CELL - GAP)
    for name, (c, r, n, *inks) in PICTURES.items():
        x, y, s = box(c, r, n)
        out.append(f'<image x="{x}" y="{y}" width="{s}" height="{s}" href="{picture(name, round(s), inks)}"/>')
    for lines, c, r, fill in CHAPTERS:
        x, y, s = box(c, r, 1)
        out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{fill}"/>')
        for up, line in enumerate(reversed(lines)):
            out.append(f'<text class="g" x="{x + 18}" y="{y + s - 24 - up * 37}" font-size="36" font-weight="700" '
                       f'letter-spacing="-.5" fill="{NAVY}">{line}</text>')
    label = (f'<text class="m" x="104" y="80" font-size="52" font-weight="700" letter-spacing="8" fill="{CREAM}">PROJECT SAMPLE</text>'
             f'<text class="m" x="1496" y="78" font-size="36" text-anchor="end" fill="#F9A67C">Preface + Chapter 1</text>')
    title = f"""<text class="g" font-weight="700" fill="{CREAM}" font-size="236" letter-spacing="-4"><tspan x="92" y="1925">Illustrating</tspan><tspan x="92" y="2138">Generative AI</tspan></text>
<text class="g" font-style="italic" fill="{CREAM}" font-size="48" x="104" y="2228">A Series of Fun Examples to Help Learn Generative Engineering Interactively</text>
<text class="g" font-weight="700" fill="#F9A67C" font-size="76" x="104" y="2338">Chiké Abuah</text>"""
    return "".join(out) + label + title


def render(job):
    name, body = job
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "c.html"
        page.write_text(f'<!doctype html><meta charset="utf-8"><style>{CSS}</style>'
                        f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="2400">{body}</svg>')
        subprocess.run([CHROME, "--headless=new", f"--user-data-dir={tmp}/p", "--hide-scrollbars",
                        "--window-size=1600,2400", "--virtual-time-budget=3000", "--allow-file-access-from-files",
                        f"--screenshot={HERE / (name + '.png')}", page.as_uri()], check=True, capture_output=True, timeout=45)


if __name__ == "__main__":
    render(("cover", collage()))
