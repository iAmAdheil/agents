"""Shared helpers for the Zoom clone study board. Reuses exlib/dlib from the DBMS boards."""
import sys

sys.path.insert(0, "/Users/abhishekgupta/.claude/teaching/databases/boards-src")
from exlib import Board, C, CW, LH  # noqa: E402,F401
from dlib import tw, th  # noqa: E402,F401

NAVY, BLUE, SUB, BODY, INK = "#1e3a5f", "#1e40af", "#3b82f6", "#475569", "#1f2937"
RED, GREEN, ORANGE, AMBER, PURPLE, MUTED = "#dc2626", "#047857", "#c2410c", "#b45309", "#6d28d9", "#94a3b8"
CODE_BG, JSON_FG, CODE_FG, CODE_DIM = "#1e293b", "#22c55e", "#e2e8f0", "#94a3b8"

# kind -> meaning (legend)
KIND_USER = "start"      # a person / the browser
KIND_FE = "tertiary"     # frontend code (Next.js / React)
KIND_BE = "primary"      # backend code (FastAPI)
KIND_DB = "success"      # durable state (SQLite)
KIND_MEM = "warning"     # in-memory state, lost on restart, one process only
KIND_EXT = "inactive"    # a third-party service (dashed)
KIND_CHECK = "decision"  # a check / decision


def T(b, x, y, s, size=16, color=BODY):
    b.text(x, y, s, size, color)
    return tw(s, size), th(s, size)


def heading(b, x, y, num, s, sub=None):
    """Frame heading: big number + title + optional one-line subtitle."""
    b.text(x, y, f"{num}", 44, SUB)
    b.text(x + 70, y + 4, s, 34, BLUE)
    if sub:
        b.text(x + 72, y + 52, sub, 18, BODY)
    return 100 if sub else 60


def box(b, x, y, w, h, s, kind="white", size=16, color=None, dashed=False, sw=2):
    r = b.rect(x, y, w, h, kind=kind, dashed=dashed, sw=sw)
    if s:
        fill, stroke = C[kind]
        col = color or ("#ffffff" if kind == "primary" else INK)
        b.label_in(r, s, size, col)
    return r


def fit_box(b, x, y, s, kind="white", size=16, padx=18, pady=12, color=None, dashed=False, minw=0):
    w = max(tw(s, size) + 2 * padx, minw)
    h = th(s, size) + 2 * pady
    box(b, x, y, w, h, s, kind, size, color, dashed)
    return w, h


def code(b, x, y, src, size=15, fg=JSON_FG, width=None, pad=14, title=None):
    """Dark block. Lines that start with # or // are dimmed. Returns (w, h)."""
    lines = src.strip("\n").split("\n")
    lh = size * LH
    top = 0
    if title:
        top = lh + 4
    w = width or (max(len(l) for l in lines + [title or ""]) * size * CW + 2 * pad)
    h = len(lines) * lh + 2 * pad + top
    b.rect(x, y, w, h, fill=CODE_BG, stroke=CODE_BG, sw=1)
    if title:
        b.text(x + pad, y + pad - 2, title, size, "#fde68a")
    for i, ln in enumerate(lines):
        s = ln.lstrip()
        col = CODE_DIM if s.startswith("#") or s.startswith("//") else fg
        if ln.strip():
            b.text(x + pad, y + pad + top + i * lh, ln, size, col)
    return w, h


def arrow(b, pts, color=NAVY, sw=2, dashed=False, both=False, label=None, at=None, size=15,
          lcolor=None):
    """Arrow through points. `at` = (x, y) of the label's top-left."""
    b.arrow(pts, color=color, sw=sw, dashed=dashed, both=both)
    if label:
        if at is None:
            (x1, y1), (x2, y2) = pts[0], pts[-1]
            at = ((x1 + x2) / 2 - tw(label, size) / 2, (y1 + y2) / 2 - th(label, size) - 4)
        b.text(at[0], at[1], label, size, lcolor or color)


def timeline(b, x, y, items, gap=None, size=16, color=SUB, textw=None, numbered=True):
    """Vertical line + dots + free text. items: list of str. Returns total height."""
    ys = []
    cy = y
    for i, s in enumerate(items):
        ys.append(cy)
        label = f"{i + 1}. {s}" if numbered else s
        b.text(x + 26, cy - 10, label, size, INK)
        cy += max(th(label, size) + 18, gap or 0)
    b.line([(x, y), (x, ys[-1])], color=NAVY, sw=2)
    for yy in ys:
        b.dot(x, yy, 7, color)
    return cy - y


def table(b, x, y, header, rows, widths, size=15, head=NAVY, pad=10, hl_rows=()):
    """A simple grid table with free text cells. Returns (w, h)."""
    lh = size * LH
    heights = [max(th(c, size) for c in r) + 2 * pad for r in rows]
    hh = max(th(c, size) for c in header) + 2 * pad
    W = sum(widths)
    b.rect(x, y, W, hh, fill=head, stroke=head, sw=1, rounded=False)
    cx = x
    for c, w in zip(header, widths):
        b.text(cx + pad, y + pad, c, size, "#ffffff")
        cx += w
    cy = y + hh
    for ri, (r, rh) in enumerate(zip(rows, heights)):
        fill = "#fef9c3" if ri in hl_rows else ("#f8fafc" if ri % 2 else "#ffffff")
        b.rect(x, cy, W, rh, fill=fill, stroke="#cbd5e1", sw=1, rounded=False)
        cx = x
        for c, w in zip(r, widths):
            b.text(cx + pad, cy + pad, c, size, INK)
            cx += w
        cy += rh
    return W, cy - y


def mini_table(b, x, y, name, rows, size=15, fk=(), pk=(), w=None):
    """DB table: dark header with the name, then one column per line."""
    lh = size * LH + 6
    w = w or max(tw(name, size + 2), *(tw(r, size) for r in rows)) + 28
    b.rect(x, y, w, lh + 6, fill=NAVY, stroke=NAVY, sw=1, rounded=False)
    b.text(x + 12, y + 5, name, size + 2, "#ffffff")
    body_h = len(rows) * lh + 10
    b.rect(x, y + lh + 6, w, body_h, fill="#ffffff", stroke=NAVY, sw=1, rounded=False)
    for i, r in enumerate(rows):
        col = BLUE if i in fk else (ORANGE if i in pk else INK)
        b.text(x + 14, y + lh + 12 + i * lh, r, size, col)
    return w, lh + 6 + body_h


def start_frame(b, fid):
    b.cur_frame = fid


def end_frame(b, fid, name, x, y, w, h):
    b.cur_frame = None
    b.frame(fid, name, x, y, w, h)
