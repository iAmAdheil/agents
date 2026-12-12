"""Build one section's topic board and recall board from content/<nn>-*.md.

Usage: python3 build.py 01 [--only slug] [--out DIR]
"""
import argparse
import importlib
import re
from pathlib import Path

from exlib import Board, C, CW, LH, wrap_hl
from memes import meme

HERE = Path(__file__).parent
VAULT_BOARDS = Path.home() / "Personal Vault/Tech/Learning/learning handoffs/dbms-boards"

FW, P, LW, GAP = 2000, 50, 900, 70
RW = FW - 2 * P - LW - GAP
BODY = 18

LABEL_KIND = {"PRACTICAL": "start", "THEORETICAL": "ai"}


# ---------------------------------------------------------------- parsing ---
def parse(path):
    text = Path(path).read_text(encoding="utf-8")
    section, topics, cur, block = {}, [], None, None
    for raw in text.split("\n"):
        line = raw.rstrip()
        m = re.match(r"^# SECTION (\S+) \| (.+)$", line)
        if m:
            section = {"num": m.group(1), "name": m.group(2)}
            block = "section"
            continue
        m = re.match(r"^# TOPIC (\S+) \| (\S+) \| (.+) \| (PRACTICAL|THEORETICAL)$", line)
        if m:
            cur = {"id": m.group(1), "slug": m.group(2), "title": m.group(3), "label": m.group(4),
                   "myths": [], "predict": [], "recall": [], "explain": "", "real": "",
                   "contrast": None, "meme": None, "diagram": "", "lab": None}
            topics.append(cur)
            block = "head"
            continue
        m = re.match(r"^## (.+)$", line)
        if m:
            block = m.group(1).strip().upper()
            if block == "MEME":
                cur["meme"] = {"template": None, "captions": {}}
            if block == "CONTRAST":
                cur["contrast"] = {"title": "", "text": ""}
            continue
        if block == "section":
            if line.startswith("- ") and " = " in line:
                term, _, meaning = line[2:].partition(" = ")
                section.setdefault("glossary", []).append((term.strip(), meaning.strip()))
                continue
            kv = re.match(r"^(\w+): (.+)$", line)
            if kv:
                section[kv.group(1)] = kv.group(2)
            continue
        if cur is None:
            continue
        if block == "head":
            kv = re.match(r"^(\w+): (.+)$", line)
            if kv:
                cur[kv.group(1)] = kv.group(2)
        elif block == "MYTH":
            if line.startswith("myth: "):
                cur["myths"].append([line[6:], ""])
            elif line.startswith("reality: "):
                cur["myths"][-1][1] = line[9:]
        elif block == "EXPLAIN":
            cur["explain"] += raw + "\n"
        elif block == "CONTRAST":
            if line.startswith("title: "):
                cur["contrast"]["title"] = line[7:]
            elif line:
                cur["contrast"]["text"] += line + " "
        elif block == "REAL WORK":
            cur["real"] += raw + "\n"
        elif block == "PREDICT":
            if line.startswith("q: "):
                cur["predict"].append([line[3:], ""])
            elif line.startswith("a: "):
                cur["predict"][-1][1] = line[3:]
        elif block == "DIAGRAM":
            cur["diagram"] += line + " "
        elif block == "MEME":
            kv = re.match(r"^(\w+): (.*)$", line)
            if kv and kv.group(1) == "template":
                cur["meme"]["template"] = kv.group(2)
            elif kv:
                cur["meme"]["captions"][kv.group(1)] = kv.group(2)
        elif block == "RECALL":
            if line.startswith("- "):
                cur["recall"].append(line[2:])
    for t in topics:
        t["explain"] = t["explain"].strip("\n")
        t["real"] = t["real"].strip("\n")
    return section, topics


# ----------------------------------------------------------------- blocks ---
def cols(width, size):
    return int(width / (size * CW))


def heading(b, x, y, s, size=22, color=None):
    b.text(x, y, s, size, color or C["subtitle"])
    return size * LH + 10


def card(b, x, y, w, tag, text, fill, stroke, size=BODY, tag_color=None):
    pad = 16
    lines = wrap_hl(f"{tag}  {text}", cols(w - 2 * pad, size))
    h = len(lines) * size * LH + 2 * pad
    b.rect(x, y, w, h, fill=fill, stroke=stroke, sw=2)
    lines[0] = " " * len(tag) + lines[0][len(tag):]
    b.text(x + pad, y + pad, "\n".join(lines), size, "#1f2937")
    b.text(x + pad, y + pad, tag, size, tag_color or stroke)
    return h


def paragraph_block(b, x, y, w, text, size=BODY, color=None, gap=12):
    """Render text with blank-line paragraphs. Returns height."""
    yy = y
    for para in re.split(r"\n\s*\n", text.strip()):
        lines = wrap_hl(para.strip("\n"), cols(w, size))
        b.text(x, yy, "\n".join(lines), size, color or C["ink"])
        yy += len(lines) * size * LH + gap
    return yy - y


# ------------------------------------------------------------------ topic ---
def render_topic(b, t, x0, y0, sec, diagrams):
    start = len(b.elements)
    fid = f"f-{t['slug']}"
    b.cur_frame = fid
    x, y = x0 + P, y0 + P

    # header
    title = f"{t['id']}  {t['title']}"
    b.text(x, y, title, 40, C["title"])
    lx = x + len(title) * 40 * CW + 30
    kind = LABEL_KIND[t["label"]]
    chip = b.rect(lx, y + 4, len(t["label"]) * 18 * CW + 28, 40, kind=kind, sw=2)
    b.label_in(chip, t["label"], 18, C[kind][1])
    recall_link = f"[[{sec['board']} Recall.excalidraw]]"
    b.text(x0 + FW - P - 250, y + 10, "recall board  ->", 18, C["subtitle"], link=recall_link)
    y += 62
    y += paragraph_block(b, x, y, FW - 2 * P, f"{t['label'].title()}: {t['why_label']}", 18,
                         C["body"], gap=4) + 14
    hook = f"BEFORE YOU READ  >  {t['hook']}"
    hl = wrap_hl(hook, cols(FW - 2 * P - 40, 24))
    hh = len(hl) * 24 * LH + 36
    b.rect(x, y, FW - 2 * P, hh, fill="#dbeafe", stroke="#1e40af", sw=2)
    b.text(x + 20, y + 18, "\n".join(hl), 24, "#1e3a8a")
    y += hh + 40
    body_top = y

    # left column: myths + explanation
    ly = body_top
    for myth, reality in t["myths"]:
        ly += card(b, x, ly, LW, "MYTH", myth, "#fee2e2", "#dc2626") + 8
        ly += card(b, x, ly, LW, "REALITY", reality, "#d1fae5", "#047857") + 22
    ly += 10
    ly += heading(b, x, ly, "HOW IT WORKS")
    ly += paragraph_block(b, x, ly, LW, t["explain"])

    # right column: diagram, contrast, meme
    rx = x + LW + GAP
    ry = body_top
    fn = diagrams.get(t["slug"])
    if fn:
        ry += fn(b, rx, ry, RW) + 40
    else:
        ry += card(b, rx, ry, RW, "DIAGRAM TODO", t["diagram"], "#f1f5f9", "#64748b") + 40
    if t["contrast"]:
        ry += card(b, rx, ry, RW, f"CONTRAST: {t['contrast']['title']}.",
                   t["contrast"]["text"].strip(), "#ffffff", "#1e3a5f") + 40
    if t["meme"] and t["meme"]["template"]:
        mw = min(RW, 640)
        _, mh = meme(b, rx + (RW - mw) / 2, ry, t["meme"]["template"], mw, t["meme"]["captions"])
        ry += mh + 40

    # left: real work under the explanation
    real_title = "IN REAL WORK" if t["label"] == "PRACTICAL" else "WHY YOU CARE"
    ly += 30
    ly += heading(b, x, ly, real_title)
    ly += paragraph_block(b, x, ly, LW, t["real"], gap=6)

    # right: predict under the meme
    if t["predict"]:
        ry += heading(b, rx, ry, "PREDICT, THEN RUN" if t.get("lab") else "PREDICT (think, then check)")
        if t.get("lab"):
            _, ch_ = b.code(rx, ry, f"psql -d dbms_lab -f labs/{t['lab']}", 16)
            ry += ch_ + 16
        for i, (q, _) in enumerate(t["predict"], 1):
            lines = wrap_hl(f"{i}. {q}", cols(RW - 20, BODY))
            b.text(rx, ry, "\n".join(lines), BODY, C["ink"])
            ry += len(lines) * BODY * LH + 10
    y = max(ly, ry) + 40

    if t["predict"]:
        b.line([(x, y), (x0 + FW - P, y)], color="#cbd5e1", sw=2, dashed=True)
        y += 24
        y += heading(b, x, y, "ANSWERS  -  from your dbms_lab. Run the lab first, then read."
                     if t.get("lab") else "ANSWERS  -  commit to an answer first, then read.", 20,
                     "#047857")
        for i, (_, a) in enumerate(t["predict"], 1):
            lines = wrap_hl(f"{i}. {a}", cols(FW - 2 * P, BODY))
            b.text(x, y, "\n".join(lines), BODY, C["body"])
            y += len(lines) * BODY * LH + 8

    h = y - y0 + P
    b.cur_frame = None
    fr = b.frame(fid, f"{t['id']} {t['title']}", x0, y0, FW, h)
    b.elements.insert(start, b.elements.pop())
    return h, fr


# ------------------------------------------------------------------ board ---
def build_section(num, only=None, out=None):
    src = next((HERE / "content").glob(f"{num}-*.md"))
    sec, topics = parse(src)
    try:
        diagrams = importlib.import_module(f"diagrams_{num}").DIAGRAMS
    except ModuleNotFoundError:
        diagrams = {}
    if only:
        topics = [t for t in topics if t["slug"] == only]
    out = Path(out) if out else VAULT_BOARDS
    board_name = sec["board"]

    b = Board()
    b.text(0, 0, f"SECTION {sec['num']}  -  {sec['name'].upper()}", 56, C["title"])
    b.text(0, 84, sec.get("subtitle", ""), 24, C["body"])
    ix = 0
    b.text(0, 140, "Topics (click to jump):", 20, C["subtitle"])
    for t in topics:
        label = f"{t['id']} {t['title']}  [{t['label'].lower()}]"
        b.text(ix, 175 + topics.index(t) * 30, label, 20, C["ink"],
               link=f"[[{board_name}.excalidraw#^f-{t['slug']}]]")
    b.text(1200, 140, "How to use this board:", 20, C["subtitle"])
    b.text(1200, 175, "1. Open the RECALL board first and answer from memory.\n"
                      "2. Click a question to jump here and check yourself.\n"
                      "3. Yellow = memorize. Every yellow line has a recall question.\n"
                      "4. Practical topics: predict, run the lab, then read the answers.",
           20, C["ink"], link=f"[[{board_name} Recall.excalidraw]]")
    top = 175 + len(topics) * 30 + 60
    gl = sec.get("glossary", [])
    if gl:
        b.text(0, top, "WORDS YOU NEED (used before the topic that teaches them)", 22, C["subtitle"])
        top += 40
        half = (len(gl) + 1) // 2
        colw = FW + 75
        ys = [top, top]
        for i, (term, meaning) in enumerate(gl):
            col = 0 if i < half else 1
            gx = col * (colw + 75)
            lines = wrap_hl(meaning, cols(colw - 300, 18))
            b.text(gx, ys[col], term, 18, C["title"])
            b.text(gx + 280, ys[col], "\n".join(lines), 18, C["ink"])
            ys[col] += len(lines) * 18 * LH + 10
        top = max(ys) + 60
    heights = [top, top]
    for t in topics:
        col = 0 if heights[0] <= heights[1] else 1
        h, _ = render_topic(b, t, col * (FW + 150), heights[col], sec, diagrams)
        heights[col] += h + 150
    b.save(out / f"{board_name}.excalidraw")

    # recall board: questions interleaved across topics
    r = Board()
    r.text(0, 0, f"RECALL  -  SECTION {sec['num']}  {sec['name'].upper()}", 52, C["title"])
    r.text(0, 76, "Answer each question out loud or on paper BEFORE you click it. "
                  "A wrong attempt still helps you learn. Click = jump to the answer frame.",
           22, C["body"])
    queues = [[(t, q) for q in t["recall"]] for t in topics]
    order = []
    while any(queues):
        for qu in queues:
            if qu:
                order.append(qu.pop(0))
    cw_, x, y, colh = 1100, 0, 150, [150, 150]
    for n, (t, q) in enumerate(order, 1):
        col = 0 if colh[0] <= colh[1] else 1
        x, y = col * (cw_ + 80), colh[col]
        lines = wrap_hl(q, cols(cw_ - 200, 22))
        h = len(lines) * 22 * LH + 40
        link = f"[[{board_name}.excalidraw#^f-{t['slug']}]]"
        r.rect(x, y, cw_, h, fill="#ffffff", stroke="#1e3a5f", sw=2, link=link)
        r.text(x + 20, y + 20, f"{n:>2}", 22, C["subtitle"])
        r.text(x + 80, y + 20, "\n".join(lines), 22, C["ink"], link=link)
        r.text(x + cw_ - 70, y + 20, t["id"], 18, C["muted"], link=link)
        colh[col] += h + 24
    r.save(out / f"{board_name} Recall.excalidraw")
    return out / f"{board_name}.excalidraw", out / f"{board_name} Recall.excalidraw"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("num")
    ap.add_argument("--only")
    ap.add_argument("--out")
    a = ap.parse_args()
    for p in build_section(a.num, a.only, a.out):
        print(p)
