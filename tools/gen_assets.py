#!/usr/bin/env python3
"""Draw the Elektron-style skin assets shared by the Citizen Science sequencers.

  python3 tools/gen_assets.py <out dir> [accent hex]

Writes (all PNG, transparent background, drawn at 4x and downsampled):
  ring_r46.png, ring_r30.png   encoder rings: a thin 270-degree track, a bright arc up to the value and a dot at its
                               end; 128 frames stacked down (minimum at the top), as shadow_skin's knob strip= wants
  meter_22.png                 pitch meter for a 0..21 parameter: 22 frames of a 64x220 segmented bar, the frame's
                               lit segments = the value, the top lit one in the accent
  key_<txt>.png, key_<txt>_on.png   small square keys (SLD, ACC): an outline off, a solid white key on
Standard library + Pillow.
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "fonts", "RobotoMono.ttf")
SS = 4                       # supersampling
INK = (242, 242, 242, 255)
DIM = (70, 70, 70, 255)
TRACK = (52, 52, 52, 255)


def hexrgb(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def font(px, weight=600):
    f = ImageFont.truetype(FONT, px)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def ring(r, frames, accent):
    """Encoder ring, 2r x 2r per frame."""
    d = 2 * r
    strip = Image.new("RGBA", (d, d * frames), (0, 0, 0, 0))
    big = d * SS
    w_track, w_arc = 3 * SS, 6 * SS
    pad = w_arc
    box = [pad, pad, big - pad, big - pad]
    start = 135          # PIL angles: 0 = 3 o'clock, clockwise; 135 = lower left
    sweep = 270
    for f in range(frames):
        v = f / (frames - 1)
        im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        dr.arc(box, start, start + sweep, fill=TRACK, width=w_track)
        if v > 0:
            dr.arc(box, start, start + sweep * v, fill=INK, width=w_arc)
        # the value dot, in the accent, at the end of the arc
        a = math.radians(start + sweep * v)
        cr = (big - 2 * pad) / 2
        cx = big / 2 + cr * math.cos(a)
        cy = big / 2 + cr * math.sin(a)
        dot = 7 * SS
        dr.ellipse([cx - dot, cy - dot, cx + dot, cy + dot], fill=accent)
        strip.paste(im.resize((d, d), Image.LANCZOS), (0, f * d))
    return strip


def meter(w, h, steps, accent):
    """steps+1 frames (0..steps) of a vertical segmented bar."""
    gap = 3
    seg_h = (h - gap * (steps - 1)) / steps
    strip = Image.new("RGBA", (w, h * (steps + 1)), (0, 0, 0, 0))
    for f in range(steps + 1):
        im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        for s in range(steps):                       # s = 0 is the bottom segment
            y1 = h - s * (seg_h + gap)
            y0 = y1 - seg_h
            lit = s < f
            top = s == f - 1
            fill = accent if top else (INK if lit else (28, 28, 28, 255))
            inset = 0 if lit else 6
            dr.rectangle([(inset) * SS, y0 * SS, (w - inset) * SS, y1 * SS], fill=fill)
        if f == 0:                                   # zero: a thin accent line at the floor, so 0 is still visible
            dr.rectangle([0, (h - 2) * SS, w * SS, h * SS], fill=accent)
        strip.paste(im.resize((w, h), Image.LANCZOS), (0, f * h))
    return strip


def key(txt, w, h, on):
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    if on:
        dr.rectangle([0, 0, w * SS - 1, h * SS - 1], fill=INK)
        col = (0, 0, 0, 255)
    else:
        dr.rectangle([SS, SS, w * SS - SS, h * SS - SS], outline=DIM, width=2 * SS)
        col = (130, 130, 130, 255)
    f = font(int(min(h * 0.5, w * 1.5 / max(3, len(txt)))) * SS, 700)
    tw = dr.textlength(txt, font=f)
    asc, desc = f.getmetrics()
    dr.text(((w * SS - tw) / 2, (h * SS - (asc + desc)) / 2 + SS), txt, font=f, fill=col)
    return im.resize((w, h), Image.LANCZOS)


def main():
    out = sys.argv[1]
    accent = hexrgb(sys.argv[2] if len(sys.argv) > 2 else "ffb000")
    os.makedirs(out, exist_ok=True)
    ring(46, 128, accent).save(os.path.join(out, "ring_r46.png"))
    ring(30, 128, accent).save(os.path.join(out, "ring_r30.png"))
    meter(64, 220, 21, accent).save(os.path.join(out, "meter_22.png"))     # a 0..21 parameter (ML-185 pitch)
    meter(64, 220, 14, accent).save(os.path.join(out, "meter_15.png"))     # a 0..14 parameter (snake node pitch)
    for i in range(1, 17):                                                 # numbered node keys, 1..16
        t = "%02d" % i
        key(t, 96, 64, False).save(os.path.join(out, "node_%s.png" % t))
        key(t, 96, 64, True).save(os.path.join(out, "node_%s_on.png" % t))
    for t in ("SLD", "ACC", "GATE", "GLIDE"):
        w = 58 if len(t) <= 3 else 74
        key(t, w, 30, False).save(os.path.join(out, "key_%s.png" % t.lower()))
        key(t, w, 30, True).save(os.path.join(out, "key_%s_on.png" % t.lower()))
    for t in ("RANDOMIZE", "REGENERATE"):
        key(t, 240, 72, False).resize((240, 72)).save(os.path.join(out, "btn_%s.png" % t.lower()))
        key(t, 240, 72, True).save(os.path.join(out, "btn_%s_on.png" % t.lower()))
    for f in sorted(os.listdir(out)):
        im = Image.open(os.path.join(out, f))
        print("%-18s %dx%d" % (f, im.width, im.height))


if __name__ == "__main__":
    main()
