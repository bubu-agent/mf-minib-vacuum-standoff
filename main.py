"""Wordless Standoff: Robot Vacuum vs. One Stubborn Sock — make.fun entry.

Writes one wordless visual-comedy picture to /output/entry.png
(OUTPUT_PATH env var overrides the destination, for local testing only;
the grader runs with the default /output/entry.png).

Pure Python standard library: the picture is rasterized pixel by pixel and
encoded as a PNG with zlib, so it runs offline in the grader sandbox with
no third-party packages. No text or captions anywhere in the image.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024


def clamp(v, lo=0, hi=255):
    return lo if v < lo else hi if v > hi else v


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(rgb)

    def blend(self, x, y, rgb, a):
        """Alpha-blend rgb (0..1 alpha) over the pixel."""
        if 0 <= x < self.w and 0 <= y < self.h and a > 0:
            i = (y * self.w + x) * 3
            for c in range(3):
                self.px[i + c] = clamp(round(self.px[i + c] * (1 - a) + rgb[c] * a))

    def fill(self, rgb):
        for i in range(0, len(self.px), 3):
            self.px[i:i + 3] = bytes(rgb)

    def vgrad(self, y0, y1, top, bottom):
        for y in range(max(0, y0), min(self.h, y1)):
            t = (y - y0) / max(1, (y1 - y0 - 1))
            rgb = tuple(round(top[c] + (bottom[c] - top[c]) * t) for c in range(3))
            for x in range(self.w):
                self.set(x, y, rgb)

    def rect(self, x0, y0, x1, y1, rgb, a=1.0):
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                if a >= 1.0:
                    self.set(x, y, rgb)
                else:
                    self.blend(x, y, rgb, a)

    def disc(self, cx, cy, r, rgb, a=1.0):
        r2 = r * r
        for y in range(max(0, int(cy - r)), min(self.h, int(cy + r) + 1)):
            dy = y - cy
            dx = int(math.sqrt(max(0, r2 - dy * dy)))
            for x in range(max(0, int(cx - dx)), min(self.w, int(cx + dx) + 1)):
                if a >= 1.0:
                    self.set(x, y, rgb)
                else:
                    self.blend(x, y, rgb, a)

    def ellipse(self, cx, cy, rx, ry, rgb, a=1.0):
        for y in range(max(0, int(cy - ry)), min(self.h, int(cy + ry) + 1)):
            t = (y - cy) / ry
            dx = int(rx * math.sqrt(max(0.0, 1 - t * t)))
            for x in range(max(0, int(cx - dx)), min(self.w, int(cx + dx) + 1)):
                if a >= 1.0:
                    self.set(x, y, rgb)
                else:
                    self.blend(x, y, rgb, a)

    def ring(self, cx, cy, rx, ry, thick, rgb):
        for y in range(max(0, int(cy - ry - thick)), min(self.h, int(cy + ry + thick) + 1)):
            for x in range(max(0, int(cx - rx - thick)), min(self.w, int(cx + rx + thick) + 1)):
                t = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if 1.0 <= t <= (1 + thick / min(rx, ry)) ** 2:
                    self.set(x, y, rgb)

    def poly(self, pts, rgb, a=1.0):
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(max(0, int(xs[k])), min(self.w, int(xs[k + 1]) + 1)):
                    if a >= 1.0:
                        self.set(x, y, rgb)
                    else:
                        self.blend(x, y, rgb, a)

    def thick_line(self, x0, y0, x1, y1, width, rgb, a=1.0):
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for s in range(steps + 1):
            t = s / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            self.disc(int(x), int(y), width / 2, rgb, a)


def draw_scene():
    c = Canvas(W, H)
    # --- sky: warm high-noon gradient ---
    c.vgrad(0, 470, (255, 214, 150), (255, 178, 110))
    # sun with glow
    c.disc(770, 150, 150, (255, 226, 160), 0.35)
    c.disc(770, 150, 105, (255, 238, 190), 0.6)
    c.disc(770, 150, 72, (255, 246, 214))
    # distant mesas (western horizon)
    c.poly([(0, 470), (0, 400), (90, 400), (120, 430), (210, 430), (240, 395),
            (430, 395), (470, 440), (600, 440), (640, 405), (830, 405),
            (880, 445), (1024, 445), (1024, 470)], (196, 128, 92))
    c.poly([(0, 470), (0, 440), (300, 440), (330, 455), (700, 455),
            (730, 438), (1024, 438), (1024, 470)], (172, 106, 78))
    # --- wooden floor ---
    c.rect(0, 470, 1024, 1024, (146, 96, 58))
    for i, y in enumerate(range(470, 1024, 88)):
        c.rect(0, y, 1024, y + 3, (110, 70, 40))
        # plank seams
        off = (i * 260) % 1024
        c.rect(off, y, off + 3, y + 88, (110, 70, 40))
        c.rect(0, y + 44, 1024, y + 46, (128, 84, 50))
    # soft light pool on the floor
    c.ellipse(512, 700, 430, 210, (255, 196, 130), 0.18)

    # --- the rug: big oval, patterned ---
    rug_cx, rug_cy, rug_rx, rug_ry = 512, 780, 440, 185
    c.ellipse(rug_cx, rug_cy, rug_rx, rug_ry, (148, 42, 42))
    c.ellipse(rug_cx, rug_cy, rug_rx - 26, rug_ry - 15, (178, 58, 48))
    c.ring(rug_cx, rug_cy, rug_rx - 60, rug_ry - 32, 10, (232, 196, 138))
    c.ring(rug_cx, rug_cy, rug_rx - 110, rug_ry - 58, 8, (52, 74, 110))
    c.ellipse(rug_cx, rug_cy, rug_rx - 165, rug_ry - 85, (164, 50, 46))
    # rug diamonds
    for dx in (-260, -130, 0, 130, 260):
        c.poly([(rug_cx + dx, rug_cy - 42), (rug_cx + dx + 26, rug_cy),
                (rug_cx + dx, rug_cy + 42), (rug_cx + dx - 26, rug_cy)],
               (232, 196, 138))
    # rug fringe
    for yy in range(rug_cy - 40, rug_cy + 41, 14):
        c.thick_line(rug_cx - rug_rx - 16, yy, rug_cx - rug_rx + 2, yy, 3, (232, 196, 138))
        c.thick_line(rug_cx + rug_rx - 2, yy, rug_cx + rug_rx + 16, yy, 3, (232, 196, 138))

    # --- long dramatic shadows (high noon, sun high right) ---
    c.ellipse(330, 845, 175, 26, (60, 30, 20), 0.35)
    c.ellipse(700, 830, 120, 22, (60, 30, 20), 0.35)

    # --- THE SOCK (right): standing upright, defiant lean ---
    # shadow-side leg + body: a tube leaning slightly toward the vacuum
    sock = [(655, 838), (640, 700), (648, 600), (660, 540), (700, 528),
            (726, 540), (724, 620), (742, 700), (758, 838)]
    c.poly(sock, (238, 234, 224))
    # shading on the sock's right side
    c.poly([(712, 545), (726, 540), (724, 620), (742, 700), (758, 838),
            (736, 838), (716, 700), (706, 620)], (206, 200, 188))
    # heel patch (soft ellipse on the back of the ankle)
    c.ellipse(706, 700, 24, 34, (90, 120, 160))
    # the foot: bent toward the vacuum, toe pointing at it, defiant
    c.poly([(648, 768), (716, 768), (732, 800), (706, 848), (640, 848),
            (610, 818)], (238, 234, 224))
    c.poly([(712, 780), (732, 800), (706, 848), (688, 848), (706, 800)],
           (206, 200, 188))
    # blue toe cap at the end of the foot
    c.ellipse(624, 824, 24, 20, (90, 120, 160))
    # cuff with stripes at the top
    c.poly([(660, 540), (700, 528), (726, 540), (722, 578), (664, 578)],
           (240, 238, 230))
    c.poly([(662, 552), (724, 552), (723, 566), (663, 566)], (178, 52, 52))
    c.poly([(663, 570), (723, 570), (722, 582), (664, 582)], (52, 74, 110))
    # a couple of defiant creases
    c.thick_line(668, 640, 706, 636, 3, (200, 194, 182))
    c.thick_line(672, 760, 708, 756, 3, (200, 194, 182))
    # tiny "fist" bump on its side: a small rolled edge facing the vacuum
    c.disc(650, 640, 14, (238, 234, 224))
    c.disc(650, 640, 14, (206, 200, 188), 0.0)

    # --- THE ROBOT VACUUM (left): round disc, bristles drawn ---
    vx, vy = 330, 742
    # body: dark disc seen from a low three-quarter angle
    c.ellipse(vx, vy, 150, 96, (38, 38, 44))
    c.ellipse(vx, vy - 8, 150, 96, (52, 52, 60))
    c.ellipse(vx, vy - 12, 138, 86, (64, 64, 74))
    # top ring + bumper
    c.ring(vx, vy - 12, 138, 86, 7, (30, 30, 36))
    c.ellipse(vx, vy - 12, 104, 62, (74, 74, 84))
    # lidar turret (the "hat")
    c.ellipse(vx - 6, vy - 52, 46, 30, (30, 30, 36))
    c.ellipse(vx - 6, vy - 58, 40, 24, (88, 88, 100))
    c.disc(vx - 6, vy - 60, 12, (120, 120, 134))
    # two glowing sensor "eyes" staring at the sock
    c.disc(vx + 78, vy - 34, 13, (255, 176, 66))
    c.disc(vx + 78, vy - 34, 7, (255, 226, 150))
    c.disc(vx + 52, vy - 52, 10, (255, 176, 66))
    c.disc(vx + 52, vy - 52, 5, (255, 226, 150))
    # front bumper highlight facing the sock
    c.ellipse(vx + 108, vy - 6, 34, 52, (90, 90, 102))
    # side brush: bristles splayed toward the sock like a gunslinger's hand
    bx, by = vx + 138, vy + 18
    for ang, ln in ((-38, 74), (-18, 86), (2, 92), (22, 84), (42, 70)):
        rad = math.radians(ang)
        x1 = bx + int(math.cos(rad) * ln)
        y1 = by + int(math.sin(rad) * ln)
        c.thick_line(bx, by, x1, y1, 5, (40, 40, 46))
    c.disc(bx, by, 12, (30, 30, 36))
    # a dust trail behind the vacuum
    for (dx, dy, r, a) in [(-180, 30, 26, 0.5), (-215, 12, 20, 0.45),
                           (-245, 34, 15, 0.4), (-160, 52, 17, 0.4)]:
        c.disc(vx + dx, vy + dy, r, (214, 186, 150), a)

    # --- dust puffs hanging in the air between the duelists ---
    for (x, y, r, a) in [(500, 700, 30, 0.55), (528, 676, 22, 0.5),
                         (478, 672, 18, 0.5), (560, 716, 24, 0.45),
                         (452, 716, 16, 0.45), (600, 690, 14, 0.4)]:
        c.disc(x, y, r, (226, 198, 160), a)
        c.disc(x - r // 3, y - r // 3, r // 2, (240, 216, 182), a * 0.8)

    # --- tumbleweed, small, far left ---
    tx, ty = 120, 620
    for ang in range(0, 360, 30):
        rad = math.radians(ang)
        c.thick_line(tx, ty, tx + int(math.cos(rad) * 26),
                     ty + int(math.sin(rad) * 26), 3, (150, 112, 66))
    c.disc(tx, ty, 12, (168, 128, 78))

    # --- vignette: darken the corners slightly ---
    for y in range(H):
        for x in (0, 1, 2):
            pass
    for y in range(0, H, 4):
        for x in range(0, W, 4):
            dx = (x - W / 2) / (W / 2)
            dy = (y - H / 2) / (H / 2)
            d = dx * dx + dy * dy
            if d > 1.15:
                c.blend(x, y, (40, 20, 10), min(0.25, (d - 1.15) * 0.35))
    return c


def encode_png(c):
    raw = bytearray()
    for y in range(c.h):
        raw.append(0)  # filter: none
        raw.extend(c.px[y * c.w * 3:(y + 1) * c.w * 3])
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    c = draw_scene()
    data = encode_png(c)
    # Gate guard: whole PNG or JPEG, at most 1 MiB and 1024x1024.
    assert len(data) <= 1048576, f"entry.png is {len(data)} bytes, must be <= 1048576"
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    with open(out, "rb") as f:
        assert f.read() == data, "entry.png on disk differs"
    print(f"wrote {out}: {len(data)} bytes, {W}x{H}")


if __name__ == "__main__":
    main()
