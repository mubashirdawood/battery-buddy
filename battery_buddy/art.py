"""Draws the mascot with Pillow, four times larger than shown, then shrinks it for smooth edges."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, S = 180, 250, 4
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

    def text(self, x, y, value, size, colour=INK):
        self.d.text(self.pts([(x, y)])[0], value, font=_font(size), fill=colour, anchor="mm")


def _eye(p, x, shut, heavy):
    if shut:
        p.curve((x - 13, 84), (x, 92), (x + 13, 84))
        return
    p.oval(x, 82, 14, 15, "white")
    p.oval(x, 85, 6, 7, INK, 0)
    p.oval(x + 2, 82, 2, 2, "white", 0)
    if heavy:
        p.shape([(x - 15, 82), (x - 13, 72), (x - 6, 66), (x, 65), (x + 6, 66), (x + 13, 72), (x + 15, 82)], "#8fd3c8")


def _star(p, x, y):
    p.shape([(x, y - 13), (x + 4, y - 5), (x + 13, y - 4), (x + 6, y + 2), (x + 8, y + 11),
             (x, y + 6), (x - 8, y + 11), (x - 6, y + 2), (x - 13, y - 4), (x - 4, y - 5)], "#ffcc1f", 2)


def _face(p, mood, blink):
    if mood == "joy":
        for x in (70, 110):
            _eye(p, x, True, False) if blink else _star(p, x, 83)
        p.shape([(72, 101), (108, 101), (103, 112), (90, 119), (77, 112)], "#8f2d35")
    else:
        for x in (70, 110):
            _eye(p, x, blink, mood == "sleepy")
    if mood == "happy":
        p.curve((74, 104), (90, 121), (106, 104))
    elif mood == "calm":
        p.curve((78, 108), (90, 117), (102, 108))
    elif mood == "worried":
        p.line([(56, 62), (76, 55)])
        p.line([(124, 62), (104, 55)])
        p.curve((76, 115), (90, 101), (104, 115))
        p.shape([(146, 62), (153, 74), (151, 80), (146, 82), (141, 80), (139, 74)], "#7fd0ff", 2)
    elif mood == "sleepy":
        p.oval(90, 112, 10, 8, "#8f2d35")
        p.text(150, 42, "z z", 18, "#8a8fe0")
    elif mood == "charging":
        p.shape([(70, 102), (110, 102), (104, 115), (90, 121), (76, 115)], "#8f2d35")
        p.shape([(156, 24), (140, 50), (152, 50), (145, 72), (169, 40), (156, 40), (164, 24)], "#ffd21f", 2)
    if mood in ("joy", "happy", "charging"):
        for x in (52, 128):
            p.oval(x, 103, 7, 4, "#ff9b9b", 0)


def draw(percent, plugged=False, frame=0, message="", width=W):
    """Return an RGBA picture. percent is 0-100, or None when there is no battery."""
    shown = 100 if percent is None else max(0, min(100, percent))
    mood, colour = mood_for(shown, plugged)
    image = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    bob = (0, 1, 2, 3, 2, 1)[frame % 6] if mood != "sleepy" else (frame // 3) % 2
    p = Pen(image, 30 + bob)
    # arms, legs and boots sit behind the body
    if mood == "joy":
        wave = 4 if frame % 4 < 2 else -4
        arms = [((44, 112), (14, 100), (18 + wave, 72)), ((136, 112), (168, 100), (160 - wave, 72))]
    else:
        arms = [((44, 112), (18, 122), (22, 150)), ((136, 112), (162, 122), (158, 150))]
    for a, b, c in arms:
        p.curve(a, b, c, 8)
    for x in (70, 110):
        p.line([(x, 184), (x, 196)], 10)
    for x in (66, 114):
        p.oval(x, 202, 18, 9, "#ff7a45", 4)
    p.box(72, 20, 108, 42, 6, "#d9dee5")
    p.box(42, 36, 138, 188, 26, "#8fd3c8", 0)
    # the charge level, clipped to the body
    level = Image.new("RGBA", image.size, (0, 0, 0, 0))
    top = 188 - max(12, 1.52 * shown)
    wave = frame % 6 if mood == "charging" else 0
    Pen(level, 30 + bob).d.rectangle(Pen(level, 30 + bob).pts([(42, top - wave), (138, 188)]), fill=colour)
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(p.pts([(42, 36), (138, 188)]), 26 * S, fill=255)
    image.paste(level, (0, 0), Image.composite(level.getchannel("A"), Image.new("L", image.size, 0), mask))
    p.box(42, 36, 138, 188, 26)
    p.line([(54, 62), (54, 98)], 6, "white")
    _face(p, mood, frame % 40 == 39)
    p.box(62, 142, 118, 170, 14, "white", 3)
    p.text(90, 156, "?" if percent is None else f"{shown}%", 17)
    for x, y in [(18, 68), (162, 68)] if mood == "joy" else [(22, 154), (158, 154)]:
        p.oval(x, y, 12, 12, "white")
    if message:
        b = Pen(image)
        b.shape([(82, 30), (98, 30), (90, 42)], "white", 2)
        b.box(16, 2, 164, 31, 12, "white", 3)
        b.text(90, 16, message, 14)
    small = image.resize((width, round(width * H / W)), Image.LANCZOS)
    # a white sticker edge keeps the dark arms visible on a dark desktop
    halo = Image.new("RGBA", small.size, "white")
    halo.putalpha(small.getchannel("A").filter(ImageFilter.MaxFilter(2 * max(1, width // 60) + 1)))
    return Image.alpha_composite(halo, small)


def sheet(path):
    """All six looks side by side, for the README."""
    cases = [(92, False), (66, False), (42, False), (23, False), (8, False), (55, True)]
    out = Image.new("RGBA", (W * 2 * 3, H * 2 * 2), "white")
    for i, (percent, plugged) in enumerate(cases):
        picture = draw(percent, plugged, width=W * 2)
        out.paste(picture, ((i % 3) * W * 2, (i // 3) * H * 2), picture)
    out.save(path)
