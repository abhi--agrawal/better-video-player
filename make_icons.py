"""Draws the add-on's icons: two fast-forward triangles inside the corners of a bigger frame. Needs Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).parent / "extension" / "icons"


def draw(size, disabled):
    n = 1024
    img = Image.new("RGBA", (n, n))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, n - 1, n - 1), 210, fill="#8a8f98" if disabled else "#2447d8")
    small = size < 40
    w = 90 if small else 62
    a, b, arm = 130, n - 130, 190
    for x, dx in ((a, 1), (b, -1)):
        for y, dy in ((a, 1), (b, -1)):
            d.line((x, y + dy * arm, x, y, x + dx * arm, y), fill="white", width=w, joint="curve")
    h = 190 if small else 175
    for x in (275, 505):
        d.polygon(((x, 512 - h), (x + 250, 512), (x, 512 + h)), fill="white")
    return img.resize((size, size), Image.LANCZOS)


for size in (16, 19, 38, 48, 128):
    draw(size, False).save(OUT / f"icon{size}.png", optimize=True)
    if size in (19, 38, 48):
        draw(size, True).save(OUT / f"icon{size}_disabled.png", optimize=True)
