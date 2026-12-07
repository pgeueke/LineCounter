"""Erzeugt icon.ico (nur nötig, wenn das Icon geändert werden soll; benötigt Pillow)."""
from PIL import Image, ImageDraw

SIZE = 1024  # hohe Auflösung, wird für saubere Kanten verkleinert


def lerp(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def build():
    top, bottom = (59, 130, 246), (30, 64, 175)
    gradient = Image.new("RGB", (SIZE, SIZE))
    draw = ImageDraw.Draw(gradient)
    for y in range(SIZE):
        draw.line([(0, y), (SIZE, y)], fill=lerp(top, bottom, y / SIZE))

    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, SIZE - 1, SIZE - 1), radius=SIZE // 5, fill=255)
    icon = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    icon.paste(gradient, mask=mask)

    d = ImageDraw.Draw(icon)
    # Codezeilen: (Einrückung, Länge, Farbe)
    lines = [
        (0.00, 0.62, (255, 255, 255)),
        (0.12, 0.50, (191, 219, 254)),
        (0.12, 0.38, (191, 219, 254)),
        (0.00, 0.56, (255, 255, 255)),
    ]
    left, top_y = SIZE * 0.20, SIZE * 0.20
    step, height = SIZE * 0.115, SIZE * 0.07
    for i, (indent, length, color) in enumerate(lines):
        x0 = left + SIZE * indent
        y0 = top_y + i * step
        d.rounded_rectangle((x0, y0, x0 + SIZE * length, y0 + height), radius=height / 2, fill=color)

    # Zähler-Badge unten rechts
    cx, cy, r = SIZE * 0.70, SIZE * 0.745, SIZE * 0.155
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(250, 204, 21))
    bar, arm = SIZE * 0.032, r * 0.6
    d.rounded_rectangle((cx - arm, cy - bar, cx + arm, cy + bar), radius=bar, fill=(30, 64, 175))
    d.rounded_rectangle((cx - bar, cy - arm, cx + bar, cy + arm), radius=bar, fill=(30, 64, 175))
    return icon


if __name__ == "__main__":
    build().save("icon.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
