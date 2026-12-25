"""Draws the mascot with Pillow, four times larger than shown, then shrinks it for smooth edges."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, S = 140, 180, 4
INK = "#1f1a17"
# name, lowest percentage, fill colour
MOODS = [("joy", 81, "#5fd068"), ("happy", 51, "#5fd068"), ("calm", 31, "#ffd23f"),
         ("worried", 16, "#ff9f43"), ("sleepy", 0, "#ff5a5f")]


def mood_for(percent, plugged):
    name, colour = next((n, c) for n, low, c in MOODS if percent >= low)
    return ("charging", "#5fd068") if plugged else (name, colour)


def _font(size):
    for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size * S)
        except OSError:
            pass
    return ImageFont.load_default()


class Pen:
    def __init__(self, image, dy=0):
        self.d, self.dy = ImageDraw.Draw(image), dy

    def pts(self, points):
        return [(x * S, (y + self.dy) * S) for x, y in points]

    def line(self, points, width=4, colour=INK):
        p = self.pts(points)
        self.d.line(p, fill=colour, width=width * S, joint="curve")
        r = width * S / 2
        for x, y in (p[0], p[-1]):
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=colour)

    def curve(self, a, b, c, width=4, colour=INK):
        self.line([((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * b[0] + t * t * c[0],
                    (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * b[1] + t * t * c[1]) for t in (i / 20 for i in range(21))], width, colour)

    def oval(self, x, y, rx, ry, fill, width=3):
        self.d.ellipse(self.pts([(x - rx, y - ry), (x + rx, y + ry)]), fill=fill, outline=INK if width else None, width=width * S)

    def box(self, x0, y0, x1, y1, radius, fill=None, width=4):
        self.d.rounded_rectangle(self.pts([(x0, y0), (x1, y1)]), radius * S, fill=fill, outline=INK if width else None, width=width * S)

    def shape(self, points, fill, width=3):
        p = self.pts(points)
        self.d.polygon(p, fill=fill)
        if width:
            self.d.line(p + p[:2], fill=INK, width=width * S, joint="curve")

    def text(self, x, y, value, size, colour=INK, edge=0):
        self.d.text(self.pts([(x, y)])[0], value, font=_font(size), fill=colour, anchor="mm",
                    stroke_width=edge * S, stroke_fill="white")


def _eye(p, x, look, shut, heavy):
    if shut:
        p.curve((x - 14, 64), (x, 73), (x + 14, 64), 6)
        return
    p.oval(x, 62, 16, 18, "white", 4)
    p.oval(x + look, 65, 8, 9, INK, 0)
    p.oval(x + look + 3, 61, 3, 3, "white", 0)
    if heavy:
        p.shape([(x - 17, 62), (x - 14, 50), (x - 6, 44), (x, 43), (x + 6, 44), (x + 14, 50), (x + 17, 62)], "#8fd3c8", 4)


def _star(p, x, y):
    p.shape([(x, y - 17), (x + 5, y - 6), (x + 17, y - 5), (x + 8, y + 3), (x + 11, y + 15),
             (x, y + 8), (x - 11, y + 15), (x - 8, y + 3), (x - 17, y - 5), (x - 5, y - 6)], "#ffcc1f", 3)


def _face(p, mood, blink, look):
    for x in (50, 90):
        if mood == "joy" and not blink:
            _star(p, x, 62)
        else:
            _eye(p, x, look, blink, mood == "sleepy")
    if mood in ("joy", "charging"):
        p.shape([(54, 83), (86, 83), (81, 93), (70, 98), (59, 93)], "#8f2d35", 4)
    elif mood == "happy":
        p.curve((55, 86), (70, 101), (85, 86), 6)
    elif mood == "calm":
        p.curve((58, 90), (70, 98), (82, 90), 6)
    elif mood == "worried":
        p.line([(34, 40), (53, 33)], 6)
        p.line([(106, 40), (87, 33)], 6)
        p.curve((56, 98), (70, 82), (84, 98), 6)
    else:
        p.oval(70, 92, 9, 8, "#8f2d35", 4)


def draw(percent, plugged=False, frame=0, width=W, walking=False, facing=1):
    """Return an RGBA picture. percent is 0-100, or None when there is no battery."""
    shown = 100 if percent is None else max(0, min(100, percent))
    mood, colour = mood_for(shown, plugged)
    image = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    step = frame % 8
    swing = (0, 5, 8, 5, 0, -5, -8, -5)[step] if walking else 0
    bob = (0, -3, -5, -3, 0, -3, -5, -3)[step] if walking else (frame // 10) % 2 * 2
    ground = Pen(image)
    p = Pen(image, bob)
    # legs and boots; one foot lifts while the other stays down
    for x, move in ((54, swing), (86, -swing)):
        lift = max(0, move)
        ground.line([(x, 146 + bob), (x + move * facing, 164 - lift)], 10)
        ground.oval(x + move * facing + 5 * facing, 168 - lift, 16, 9, "#ff7a45", 4)
    # arms
    if mood == "joy":
        wave = 5 if frame % 8 < 4 else -5
        arms = [((28, 92), (6, 80), (12 + wave, 54)), ((112, 92), (134, 80), (128 - wave, 54))]
    else:
        arms = [((28, 92), (10, 100), (14 + swing, 122)), ((112, 92), (130, 100), (126 - swing, 122))]
    for a, b, c in arms:
        p.curve(a, b, c, 9)
    p.box(52, 6, 88, 28, 7, "#d9dee5", 5)
    p.box(26, 20, 114, 150, 28, "#8fd3c8", 0)
    # the charge level, clipped to the body
    level = Image.new("RGBA", image.size, (0, 0, 0, 0))
    top = 150 - max(14, 1.3 * shown) - ((frame % 8) if mood == "charging" else 0)
    fill = Pen(level, bob)
    fill.d.rectangle(fill.pts([(26, top), (114, 150)]), fill=colour)
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(p.pts([(26, 20), (114, 150)]), 28 * S, fill=255)
    image.paste(level, (0, 0), Image.composite(level.getchannel("A"), Image.new("L", image.size, 0), mask))
    p.box(26, 20, 114, 150, 28, None, 5)
    _face(p, mood, frame % 45 >= 43, 4 * facing if walking else 0)
    p.text(70, 124, "?" if percent is None else str(shown), 38, edge=4)
    for x, y in [(12, 52), (128, 52)] if mood == "joy" else [(14 + swing, 124), (126 - swing, 124)]:
        p.oval(x, y, 11, 11, "white", 4)
    if mood == "charging":
        p.shape([(122, 4), (106, 30), (118, 30), (111, 52), (135, 20), (122, 20), (130, 4)], "#ffd21f", 3)
    elif mood == "worried":
        p.shape([(122, 26), (130, 40), (128, 48), (122, 51), (116, 48), (114, 40)], "#7fd0ff", 3)
    elif mood == "sleepy":
        p.text(122, 22, "zZ", 26, "#6f74d9", edge=3)
    small = image.resize((width, round(width * H / W)), Image.LANCZOS)
    # a white sticker edge keeps the dark arms visible on a dark desktop
    halo = Image.new("RGBA", small.size, "white")
    halo.putalpha(small.getchannel("A").filter(ImageFilter.MaxFilter(3 if width < 90 else 5)))
    return Image.alpha_composite(halo, small)


def sheet(path):
    """All six looks side by side, for the README."""
    cases = [(92, False), (66, False), (42, False), (23, False), (8, False), (55, True)]
    out = Image.new("RGBA", (W * 2 * 6, H * 2), "white")
    for i, (percent, plugged) in enumerate(cases):
        picture = draw(percent, plugged, width=W * 2)
        out.paste(picture, (i * W * 2, 0), picture)
    out.save(path)
