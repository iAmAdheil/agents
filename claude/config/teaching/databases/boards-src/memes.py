"""Meme templates: image file + caption slots in fractions of the image (fx, fy, fw, fh).

style "plain": dark text straight on a light area of the image.
style "chip":  dark text on a white rounded chip, for photos.
Captions are Excalidraw text, so they stay editable in Obsidian.
"""
from pathlib import Path

from exlib import CW, LH, wrap_hl

MEME_DIR = Path(__file__).parent / "memes"

T = {
    "gru": ("gru.jpg", {
        "1": (0.285, 0.10, 0.19, 0.37, "plain"),
        "2": (0.790, 0.11, 0.19, 0.37, "plain"),
        "3": (0.285, 0.61, 0.19, 0.37, "plain"),
        "4": (0.790, 0.61, 0.19, 0.37, "plain"),
    }),
    "brain": ("brain.jpg", {
        "1": (0.03, 0.03, 0.44, 0.20, "plain"),
        "2": (0.03, 0.28, 0.44, 0.20, "plain"),
        "3": (0.03, 0.53, 0.44, 0.19, "plain"),
        "4": (0.03, 0.77, 0.44, 0.20, "plain"),
    }),
    "trade": ("trade.jpg", {
        "left": (0.03, 0.24, 0.45, 0.20, "chip"),
        "right": (0.52, 0.24, 0.45, 0.20, "chip"),
    }),
    "scooby": ("scooby.jpg", {
        "1": (0.01, 0.06, 0.40, 0.08, "chip"),
        "2": (0.42, 0.38, 0.57, 0.10, "chip"),
        "4": (0.01, 0.56, 0.40, 0.08, "chip"),
    }),
    "anakin": ("anakin.png", {
        "1": (0.02, 0.37, 0.46, 0.11, "chip"),
        "2": (0.52, 0.37, 0.46, 0.11, "chip"),
        "3": (0.02, 0.87, 0.46, 0.11, "chip"),
        "4": (0.52, 0.87, 0.46, 0.11, "chip"),
    }),
    "yelling": ("yelling.jpg", {
        "woman": (0.02, 0.01, 0.46, 0.20, "plain"),
        "cat": (0.52, 0.01, 0.46, 0.20, "plain"),
    }),
    "drake": ("drake.jpg", {
        "no": (0.52, 0.03, 0.46, 0.44, "plain"),
        "yes": (0.52, 0.53, 0.46, 0.44, "plain"),
    }),
    "leftexit": ("leftexit.jpg", {
        "straight": (0.24, 0.13, 0.24, 0.20, "chip"),
        "exit": (0.49, 0.13, 0.25, 0.20, "chip"),
        "car": (0.28, 0.60, 0.50, 0.16, "chip"),
    }),
    "alwayshasbeen": ("alwayshasbeen.png", {
        "q": (0.02, 0.03, 0.50, 0.26, "chip"),
        "a": (0.56, 0.03, 0.42, 0.18, "chip"),
    }),
    "pikachu": ("pikachu.jpg", {
        "text": (0.03, 0.02, 0.94, 0.37, "plain"),
    }),
    "tuxedo": ("tuxedo.png", {
        "plain": (0.45, 0.03, 0.53, 0.44, "plain"),
        "fancy": (0.45, 0.53, 0.53, 0.44, "plain"),
    }),
    "uno": ("uno.jpg", {
        "card": (0.05, 0.16, 0.42, 0.34, "chip"),
        "man": (0.53, 0.03, 0.45, 0.22, "chip"),
    }),
    "panik": ("panik.png", {
        "1": (0.02, 0.02, 0.44, 0.31, "plain"),
        "2": (0.02, 0.35, 0.44, 0.31, "plain"),
        "3": (0.02, 0.68, 0.44, 0.31, "plain"),
    }),
    "domino": ("domino.jpg", {
        "small": (0.42, 0.80, 0.40, 0.18, "chip"),
        "big": (0.02, 0.04, 0.36, 0.30, "chip"),
    }),
    "buffdoge": ("buffdoge.png", {
        "buff": (0.01, 0.74, 0.47, 0.25, "plain"),
        "cheems": (0.52, 0.74, 0.47, 0.25, "plain"),
    }),
    "changemymind": ("changemymind.jpg", {
        "sign": (0.44, 0.585, 0.42, 0.20, "plain"),
    }),
    "thisisfine": ("thisisfine.jpg", {
        "left": (0.02, 0.62, 0.45, 0.35, "chip"),
        "right": (0.52, 0.68, 0.46, 0.30, "chip"),
    }),
    "twobuttons": ("twobuttons.jpg", {
        "left": (0.06, 0.12, 0.38, 0.16, "chip"),
        "right": (0.44, 0.08, 0.40, 0.16, "chip"),
        "man": (0.12, 0.86, 0.76, 0.12, "chip"),
    }),
    "scroll": ("scroll.jpg", {
        "scroll": (0.18, 0.57, 0.19, 0.27, "plain"),
    }),
    # ---- Section 4
    "thanos": ("thanos.png", {
        "top": (0.02, 0.02, 0.46, 0.30, "chip"),
        "who": (0.02, 0.52, 0.30, 0.12, "chip"),
    }),
    "bernie": ("bernie.png", {
        "top": (0.03, 0.02, 0.94, 0.14, "chip"),
        "bottom": (0.03, 0.78, 0.94, 0.20, "chip"),
    }),
    "handshake": ("handshake.jpg", {
        "left": (0.01, 0.30, 0.30, 0.26, "chip"),
        "right": (0.69, 0.66, 0.30, 0.26, "chip"),
        "hands": (0.50, 0.03, 0.46, 0.20, "chip"),
    }),
    "skeleton": ("skeleton.jpg", {}, 380),
    "spiderman": ("spiderman.jpg", {
        "left": (0.01, 0.02, 0.46, 0.22, "chip"),
        "right": (0.53, 0.02, 0.46, 0.22, "chip"),
    }),
    "batman": ("batman.jpg", {
        "robin": (0.02, 0.02, 0.46, 0.21, "plain"),
        "batman": (0.53, 0.01, 0.44, 0.19, "plain"),
    }, 520),
    "dwsign": ("dwsign.jpg", {
        "sign": (0.06, 0.09, 0.52, 0.28, "plain"),
        "who": (0.02, 0.52, 0.34, 0.14, "chip"),
    }, 480),
    "bellcurve": ("bellcurve.png", {
        "low": (0.0, 0.43, 0.32, 0.20, "plain"),
        "mid": (0.01, 0.01, 0.37, 0.40, "plain"),
        "high": (0.66, 0.30, 0.33, 0.20, "plain"),
    }),
    # ---- Sections 5 and 6
    "uncanny": ("uncanny.png", {
        "1": (0.50, 0.04, 0.48, 0.17, "chip"),
        "2": (0.50, 0.26, 0.48, 0.17, "chip"),
        "3": (0.50, 0.49, 0.48, 0.17, "chip"),
        "4": (0.50, 0.75, 0.48, 0.17, "chip"),
    }, 420),
    "pills": ("pills.png", {
        "pill": (0.04, 0.51, 0.92, 0.12, "plain"),
    }, 520),
    "clown": ("clown.jpg", {
        "1": (0.02, 0.02, 0.55, 0.22, "plain"),
        "2": (0.02, 0.27, 0.55, 0.22, "plain"),
        "3": (0.02, 0.52, 0.52, 0.22, "plain"),
        "4": (0.02, 0.77, 0.58, 0.21, "plain"),
    }),
    "samepic": ("samepic.jpg", {
        "left": (0.08, 0.10, 0.36, 0.22, "plain"),
        "right": (0.54, 0.17, 0.38, 0.22, "plain"),
    }),
    "disaster": ("disaster.jpg", {
        "house": (0.01, 0.02, 0.50, 0.20, "chip"),
        "girl": (0.55, 0.74, 0.44, 0.24, "chip"),
    }),
    "bus": ("bus.jpg", {
        "sad": (0.01, 0.74, 0.42, 0.24, "chip"),
        "happy": (0.56, 0.02, 0.43, 0.22, "chip"),
    }),
    "neatpart": ("neatpart.jpg", {
        "q": (0.02, 0.03, 0.50, 0.30, "chip"),
        "a": (0.02, 0.53, 0.50, 0.20, "chip"),
    }),
    "pigeon": ("pigeon.jpg", {
        "butterfly": (0.62, 0.34, 0.37, 0.10, "chip"),
        "man": (0.02, 0.70, 0.40, 0.09, "chip"),
        "caption": (0.15, 0.88, 0.70, 0.10, "chip"),
    }),
}


def _fit(text, w, h, max_size=28, min_size=9):
    longest = max((len(t) for t in text.replace("==", "").split()), default=1)
    for size in range(max_size, min_size - 1, -1):
        cols = max(4, int(w / (size * CW)))
        if cols < longest:
            continue
        lines = wrap_hl(text, cols)
        if len(lines) * size * LH <= h and max(len(l) for l in lines) <= cols:
            return size, lines
    size = min_size
    return size, wrap_hl(text, max(4, int(w / (size * CW))))


def meme(b, x, y, name, width, captions):
    """Place meme `name` at (x, y) with the given width. Returns (w, h).

    A template may cap its width (small source images). The "above" caption is drawn as plain
    text over the image, for templates without room inside the picture.
    """
    entry = T[name]
    fname, slots = entry[0], entry[1]
    if len(entry) > 2 and entry[2] < width:
        x += (width - entry[2]) / 2
        width = entry[2]
    top = 0
    above = captions.get("above")
    if above:
        above = above.replace("\\n", "\n")
        size = 18
        lines = wrap_hl(above, max(4, int(width / (size * CW))))
        tw = max(len(l) for l in lines) * size * CW
        b._text_el(x + (width - tw) / 2, y, "\n".join(lines), size, "#111827", align="center")
        top = len(lines) * size * LH + 10
    w, h = b.image(x, y + top, MEME_DIR / fname, w=width)
    for key, text in captions.items():
        if key not in slots or text is None:
            continue
        text = text.replace("\\n", "\n")
        fx, fy, fw, fh, style = slots[key]
        sx, sy, sw_, sh = x + fx * w, y + top + fy * h, fw * w, fh * h
        pad = 6 if style == "chip" else 2
        size, lines = _fit(text, sw_ - 2 * pad, sh - 2 * pad)
        tw = max(len(l) for l in lines) * size * CW
        th = len(lines) * size * LH
        if style == "chip":
            cw_, ch_ = tw + 2 * pad + 4, th + 2 * pad
            cx = sx + (sw_ - cw_) / 2
            b.rect(cx, sy, cw_, ch_, fill="#ffffff", stroke="#1f2937", sw=1)
            b._text_el(cx + (cw_ - tw) / 2, sy + pad, "\n".join(lines), size, "#111827",
                       align="center")
        else:
            b._text_el(sx + (sw_ - tw) / 2, sy + (sh - th) / 2, "\n".join(lines), size,
                       "#111827", align="center")
    return w, h + top
