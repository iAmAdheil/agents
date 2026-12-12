"""Drawing helpers shared by the per-section diagram modules."""
from exlib import C, CW, LH

RED, GREEN, BLUE, INK, BODY, NAVY = "#dc2626", "#047857", "#1e40af", "#1f2937", "#475569", "#1e3a5f"
PALE_RED, PALE_GREEN, PALE_BLUE = "#fee2e2", "#d1fae5", "#dbeafe"


def tw(s, size):
    return max(len(l) for l in s.split("\n")) * size * CW


def th(s, size):
    return len(s.split("\n")) * size * LH


def title(b, x, y, s, size=20, color=BLUE):
    b.text(x, y, s, size, color)
    return th(s, size) + 8


def mini_table(b, x, y, name, rows, w=None, size=15, hl=(), strike=(), fk=(), head=NAVY):
    """A small table: dark header + one text line per row.
    hl: row indexes with a yellow highlight. strike: rows crossed out in red.
    fk: row indexes drawn in blue (foreign key columns)."""
    lh = size * LH + 6
    w = w or max(tw(name, size), *(tw(r, size) for r in rows)) + 24
    b.rect(x, y, w, lh + 4, fill=head, stroke=head, sw=1, rounded=False)
    b.text(x + 12, y + 5, name, size, "#ffffff")
    body_h = len(rows) * lh + 8
    b.rect(x, y + lh + 4, w, body_h, fill="#ffffff", stroke=head, sw=1, rounded=False)
    for i, r in enumerate(rows):
        ry = y + lh + 8 + i * lh
        if i in hl:
            b.rect(x + 8, ry, tw(r, size) + 8, lh - 4, fill=C["hl"], stroke="transparent", sw=1,
                   rounded=False)
        b.text(x + 12, ry + 2, r, size, BLUE if i in fk else INK)
        if i in strike:
            b.line([(x + 6, ry + lh / 2 - 1), (x + w - 6, ry + lh / 2 - 1)], color=RED, sw=2)
    return w, lh + 4 + body_h


def note(b, x, y, s, color=BODY, size=15):
    b.text(x, y, s, size, color)
    return tw(s, size), th(s, size)


def pill(b, x, y, s, fill, stroke, size=15, color=None):
    w, h = tw(s, size) + 20, th(s, size) + 12
    r = b.rect(x, y, w, h, fill=fill, stroke=stroke, sw=2)
    b.label_in(r, s, size, color or stroke)
    return w, h


def harrow(b, x1, y, x2, color=NAVY, label=None, size=14, dashed=False):
    b.arrow([(x1, y), (x2, y)], color=color, dashed=dashed)
    if label:
        b.text((x1 + x2) / 2 - tw(label, size) / 2, y - th(label, size) - 4, label, size, color)


def varrow(b, x, y1, y2, color=NAVY, label=None, size=14, dashed=False):
    b.arrow([(x, y1), (x, y2)], color=color, dashed=dashed)
    if label:
        b.text(x + 10, (y1 + y2) / 2 - th(label, size) / 2, label, size, color)


def bracket(b, x, y1, y2, color, label, size=15, side="right"):
    """A square bracket from y1 to y2 with a label beside it."""
    d = 14 if side == "right" else -14
    b.line([(x, y1), (x + d, y1), (x + d, y2), (x, y2)], color=color, sw=3)
    lx = x + d + 10 if side == "right" else x + d - 10 - tw(label, size)
    b.text(lx, (y1 + y2) / 2 - th(label, size) / 2, label, size, color)
