"""Tiny Excalidraw element library for the DBMS revision boards.

Text uses Cascadia (fontFamily 3, monospace), so a substring's x offset is
prefix_len * char_width. `==span==` inside text becomes a yellow highlighter
rectangle behind that span.
"""
import base64
import hashlib
import json
import random
import re
import struct
import textwrap
from pathlib import Path

CW = 0.585        # Cascadia advance width / fontSize (measured against the renderer)
LH = 1.25         # Excalidraw line height

C = {
    "title": "#1e40af", "subtitle": "#3b82f6", "body": "#475569", "ink": "#1f2937",
    "muted": "#94a3b8", "on_dark": "#e2e8f0",
    "hl": "#fde047",
    "code_bg": "#1e293b", "code_fg": "#e2e8f0", "code_comment": "#94a3b8", "code_kw": "#7dd3fc",
    "primary": ("#3b82f6", "#1e3a5f"), "secondary": ("#60a5fa", "#1e3a5f"),
    "tertiary": ("#93c5fd", "#1e3a5f"), "start": ("#fed7aa", "#c2410c"),
    "success": ("#a7f3d0", "#047857"), "warning": ("#fee2e2", "#dc2626"),
    "decision": ("#fef3c7", "#b45309"), "ai": ("#ddd6fe", "#6d28d9"),
    "inactive": ("#dbeafe", "#1e40af"), "error": ("#fecaca", "#b91c1c"),
    "white": ("#ffffff", "#1e3a5f"),
}

SQL_KW = set("""SELECT FROM WHERE JOIN LEFT RIGHT INNER OUTER FULL CROSS ON AND OR NOT IN IS NULL
GROUP BY ORDER HAVING LIMIT OFFSET AS WITH RECURSIVE UNION ALL INSERT INTO VALUES UPDATE SET
DELETE CREATE TABLE INDEX UNIQUE PRIMARY KEY FOREIGN REFERENCES CHECK DEFAULT EXPLAIN ANALYZE
BUFFERS BEGIN COMMIT ROLLBACK CASE WHEN THEN ELSE END OVER PARTITION ROWS RANGE BETWEEN
PRECEDING FOLLOWING CURRENT ROW DISTINCT EXISTS LATERAL MATERIALIZED FOR SKIP LOCKED NOWAIT
ALTER DROP IF INCLUDE USING VACUUM TRUNCATE SHARE ISOLATION LEVEL READ COMMITTED REPEATABLE
SERIALIZABLE TRANSACTION CONFLICT DO NOTHING RETURNING VIEW STATISTICS CLUSTER ASC DESC
FILTER COALESCE COUNT SUM AVG MIN MAX""".split())


def _rid():
    return random.randint(1, 2_000_000_000)


def parse_hl(line):
    """'a ==b== c' -> ('a b c', [(2, 3)])  spans as (start, end) in stripped text."""
    out, spans, i, on, start = [], [], 0, False, 0
    while i < len(line):
        if line.startswith("==", i):
            if on:
                spans.append((start, len(out)))
            else:
                start = len(out)
            on = not on
            i += 2
            continue
        out.append(line[i])
        i += 1
    if on:
        spans.append((start, len(out)))
    return "".join(out), spans


def wrap_hl(text, width):
    """Word-wrap text that contains ==highlight== markers; markers survive the wrap."""
    lines = []
    for para in text.split("\n"):
        if para.strip() == "":
            lines.append("")
            continue
        plain, spans = parse_hl(para)
        flags = [False] * len(plain)
        for s, e in spans:
            for k in range(s, e):
                flags[k] = True
        indent = len(plain) - len(plain.lstrip(" "))
        bullet = re.match(r"^(\s*(?:[-*•]|\d+\.|[a-z]\))\s+)", plain)
        hang = len(bullet.group(1)) if bullet else indent
        wrapped = textwrap.wrap(plain, width=width, subsequent_indent=" " * hang,
                                break_long_words=True, break_on_hyphens=False) or [""]
        pos = 0
        for wl in wrapped:
            core = wl.lstrip(" ") if wl is not wrapped[0] else wl
            lead = len(wl) - len(core)
            idx = plain.find(core.strip(), pos) if core.strip() else pos
            if idx < 0:
                idx = pos
            seg_flags = flags[idx: idx + len(core)]
            rebuilt, cur = [" " * lead], False
            for ch, f in zip(core, seg_flags):
                if f != cur:
                    rebuilt.append("==")
                    cur = f
                rebuilt.append(ch)
            if cur:
                rebuilt.append("==")
            lines.append("".join(rebuilt))
            pos = idx + len(core)
    return lines


def png_size(data):
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", data[16:24])
        return w, h
    if data[:2] == b"\xff\xd8":
        i = 2
        while i < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            seg = struct.unpack(">H", data[i + 2:i + 4])[0]
            i += 2 + seg
    raise ValueError("unknown image type")


class Board:
    def __init__(self):
        self.elements = []
        self.files = {}
        self.cur_frame = None

    # ---- base -------------------------------------------------------------
    def _base(self, t, x, y, w, h, **kw):
        el = {
            "id": kw.pop("id", None) or f"e{_rid()}", "type": t,
            "x": round(x, 2), "y": round(y, 2), "width": round(w, 2), "height": round(h, 2),
            "angle": 0, "strokeColor": kw.pop("stroke", "#1e3a5f"),
            "backgroundColor": kw.pop("fill", "transparent"), "fillStyle": "solid",
            "strokeWidth": kw.pop("sw", 2), "strokeStyle": kw.pop("style", "solid"),
            "roughness": 0, "opacity": 100, "groupIds": kw.pop("groups", []),
            "frameId": self.cur_frame, "roundness": kw.pop("roundness", None),
            "seed": _rid(), "version": 1, "versionNonce": _rid(), "isDeleted": False,
            "boundElements": None, "updated": 1, "link": kw.pop("link", None), "locked": False,
        }
        el.update(kw)
        self.elements.append(el)
        return el

    # ---- primitives ---------------------------------------------------------
    def rect(self, x, y, w, h, kind="white", fill=None, stroke=None, sw=2, dashed=False,
             rounded=True, **kw):
        f, s = C[kind] if kind else ("transparent", "#1e3a5f")
        return self._base("rectangle", x, y, w, h, fill=fill or f, stroke=stroke or s, sw=sw,
                          style="dashed" if dashed else "solid",
                          roundness={"type": 3} if rounded else None, **kw)

    def ellipse(self, x, y, w, h, kind="white", fill=None, stroke=None, sw=2, dashed=False, **kw):
        f, s = C[kind]
        return self._base("ellipse", x, y, w, h, fill=fill or f, stroke=stroke or s, sw=sw,
                          style="dashed" if dashed else "solid", **kw)

    def diamond(self, x, y, w, h, kind="decision", **kw):
        f, s = C[kind]
        return self._base("diamond", x, y, w, h, fill=f, stroke=s, **kw)

    def dot(self, cx, cy, r=6, color="#3b82f6"):
        return self._base("ellipse", cx - r, cy - r, 2 * r, 2 * r, fill=color, stroke=color, sw=1)

    def _line_like(self, t, pts, color, sw, dashed, **kw):
        x0, y0 = pts[0]
        rel = [[round(px - x0, 2), round(py - y0, 2)] for px, py in pts]
        xs = [p[0] for p in rel]
        ys = [p[1] for p in rel]
        return self._base(t, x0, y0, max(xs) - min(xs), max(ys) - min(ys), stroke=color, sw=sw,
                          style="dashed" if dashed else "solid", points=rel,
                          lastCommittedPoint=None, **kw)

    def line(self, pts, color="#64748b", sw=2, dashed=False):
        return self._line_like("line", pts, color, sw, dashed)

    def arrow(self, pts, color="#1e3a5f", sw=2, dashed=False, both=False, head="arrow"):
        return self._line_like("arrow", pts, color, sw, dashed, startBinding=None, endBinding=None,
                               startArrowhead=head if both else None, endArrowhead=head,
                               elbowed=False)

    def _text_el(self, x, y, s, size, color, align="left", **kw):
        kw.setdefault("containerId", None)
        lines = s.split("\n")
        w = max((len(l) for l in lines), default=0) * size * CW
        h = len(lines) * size * LH
        return self._base("text", x, y, w, h, stroke=color, sw=1, text=s, originalText=s,
                          fontSize=size, fontFamily=3, textAlign=align, verticalAlign="top",
                          lineHeight=LH, baseline=int(size * 0.9), **kw)

    def text(self, x, y, s, size=16, color=None, wrap=None, hl_text=None, **kw):
        """Free text. `==x==` spans get a yellow highlight. Returns (w, h)."""
        color = color or C["body"]
        lines = wrap_hl(s, wrap) if wrap else s.split("\n")
        plain_lines, lh, cw = [], size * LH, size * CW
        for i, ln in enumerate(lines):
            plain, spans = parse_hl(ln)
            plain_lines.append(plain)
            for a, b in spans:
                if b > a:
                    self._base("rectangle", x + a * cw - 2, y + i * lh + 1, (b - a) * cw + 4,
                               lh - 1, fill=C["hl"], stroke="transparent", sw=1)
                    if hl_text:
                        self._text_el(x + a * cw, y + i * lh, plain[a:b], size, hl_text)
        el = self._text_el(x, y, "\n".join(plain_lines), size, color, **kw)
        return el["width"], el["height"]

    def label_in(self, shape, s, size=16, color=None):
        """Text centred inside a shape (bound container)."""
        lines = s.split("\n")
        w = max(len(l) for l in lines) * size * CW
        h = len(lines) * size * LH
        x = shape["x"] + (shape["width"] - w) / 2
        y = shape["y"] + (shape["height"] - h) / 2
        t = self._text_el(x, y, s, size, color or "#1f2937", align="center",
                          containerId=shape["id"])
        t["verticalAlign"] = "middle"
        shape["boundElements"] = (shape["boundElements"] or []) + [{"id": t["id"], "type": "text"}]
        return t

    def box(self, x, y, w, h, s, kind="white", size=16, color=None, **kw):
        r = self.rect(x, y, w, h, kind=kind, **kw)
        self.label_in(r, s, size, color)
        return r

    def code(self, x, y, src, size=15, width=None, pad=16):
        """Dark code block. `--` comments dimmed, SQL keywords tinted, ==x== highlighted."""
        raw = src.strip("\n").split("\n")
        plain = [parse_hl(l)[0] for l in raw]
        cw, lh = size * CW, size * LH
        w = width or (max(len(p) for p in plain) * cw + 2 * pad)
        h = len(raw) * lh + 2 * pad
        self.rect(x, y, w, h, fill=C["code_bg"], stroke=C["code_bg"], sw=1)
        for i, ln in enumerate(raw):
            p, spans = parse_hl(ln)
            ly = y + pad + i * lh
            flags = [False] * len(p)
            for a, b in spans:
                for k in range(a, b):
                    flags[k] = True
                self._base("rectangle", x + pad + a * cw - 2, ly + 1, (b - a) * cw + 4, lh - 1,
                           fill=C["hl"], stroke="transparent", sw=1)
            ci = p.find("--")
            segs = []
            for m in re.finditer(r"\S+", p):
                a, b = m.span()
                k = a
                while k < b:
                    e = k
                    while e < b and flags[e] == flags[k]:
                        e += 1
                    tok = p[k:e]
                    bare = tok.strip("(),;")
                    if ci >= 0 and k >= ci:
                        col = C["code_comment"]
                    elif flags[k]:
                        col = "#1e293b"
                    elif bare.upper() in SQL_KW and bare.isupper():
                        col = C["code_kw"]
                    else:
                        col = C["code_fg"]
                    if segs and segs[-1][2] == col and p[segs[-1][1]:k].strip() == "":
                        segs[-1][1] = e
                    else:
                        segs.append([k, e, col])
                    k = e
            for a, b, col in segs:
                self._text_el(x + pad + a * cw, ly, p[a:b], size, col)
        return w, h

    def image(self, x, y, path, w=None, h=None, **kw):
        data = Path(path).read_bytes()
        iw, ih = png_size(data)
        if w and not h:
            h = w * ih / iw
        elif h and not w:
            w = h * iw / ih
        elif not w:
            w, h = iw, ih
        mime = "image/png" if data[:4] == b"\x89PNG" else "image/jpeg"
        fid = hashlib.sha1(data).hexdigest()
        self.files[fid] = {"mimeType": mime, "id": fid, "created": 1,
                           "dataURL": f"data:{mime};base64," + base64.b64encode(data).decode()}
        self._base("image", x, y, w, h, stroke="transparent", sw=1, fileId=fid, status="saved",
                   scale=[1, 1], **kw)
        return w, h

    def frame(self, fid, name, x, y, w, h):
        el = self._base("frame", x, y, w, h, id=fid, stroke="#bbb", sw=2, name=name)
        el["frameId"] = None
        return el

    # ---- output -------------------------------------------------------------
    def save(self, path):
        data = {"type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
                "elements": self.elements,
                "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None},
                "files": self.files}
        Path(path).write_text(json.dumps(data, indent=1), encoding="utf-8")
