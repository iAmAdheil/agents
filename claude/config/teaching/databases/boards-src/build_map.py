"""Build '00 - DBMS map.excalidraw': the life of a query (linked to frames), section cards, lab setup."""
import argparse
from pathlib import Path

import build
from dlib import BLUE, BODY, GREEN, INK, NAVY, PALE_BLUE, PALE_GREEN, RED, tw
from exlib import Board, C, LH, wrap_hl

AMBER, PURPLE, GREY = "#b45309", "#6d28d9", "#9ca3af"
HERE = Path(__file__).parent


def load():
    secs = []
    for f in sorted((HERE / "content").glob("*.md")):
        sec, topics = build.parse(f)
        secs.append((sec, topics))
    return secs


def main(out):
    secs = load()
    idx = {t["id"]: (sec["board"], t) for sec, topics in secs for t in topics}

    def link(tid):
        board, t = idx[tid]
        return f"[[{board}.excalidraw#^f-{t['slug']}]]"

    b = Board()
    b.text(0, 0, "DBMS REVISION MAP", 64, C["title"])
    b.text(0, 90, "36 frames in 6 sections. Everything below is clickable: a stop jumps to its frame, "
                  "a section title opens its board.", 24, C["body"])

    # ------------------------------------------------------------------ how to revise
    b.text(0, 160, "HOW TO REVISE", 26, C["subtitle"])
    steps = ["1. Open a section's RECALL board. Answer each question out loud before you click.",
             "2. Click the question: it jumps to the frame. Check yourself; read what you missed.",
             "3. Yellow = memorize. Every yellow line has a recall question.",
             "4. PRACTICAL frames: read the hook, predict, run the lab, then read the ANSWERS strip.",
             "5. Each meme has an 'explain the meme' question: if you can explain it, you know the topic."]
    b.text(0, 200, "\n".join(steps), 20, C["ink"])
    b.rect(1500, 160, 170, 40, fill="#fed7aa", stroke="#c2410c", sw=2)
    b.text(1515, 170, "PRACTICAL", 18, "#c2410c")
    b.text(1690, 170, "you will do this at work: it has a lab", 18, INK)
    b.rect(1500, 215, 170, 40, fill="#ede9fe", stroke=PURPLE, sw=2)
    b.text(1515, 225, "THEORETICAL", 18, PURPLE)
    b.text(1690, 225, "a concept to reason with (interviews, design)", 18, INK)
    b.rect(1500, 272, 330, 30, fill=C["hl"], stroke="transparent", sw=1, rounded=False)
    b.text(1505, 276, "yellow = memorize this", 18, INK)

    # ------------------------------------------------------------------ life of a query
    y0 = 400
    b.text(0, y0, "THE LIFE OF ONE QUERY  -  where each topic lives", 30, C["subtitle"])
    stops = [
        ("app / ORM", "loops, lazy loading", ["5.1"], BLUE),
        ("transaction", "BEGIN ... COMMIT, level", ["4.1", "4.2", "4.3"], PURPLE),
        ("planner", "estimates, plan choice", ["2.7", "2.10", "2.8", "2.9"], AMBER),
        ("index", "B-tree, composite, covering", ["2.1", "2.2", "2.3", "2.4", "2.5", "2.6"], GREEN),
        ("locks", "row locks, queue, deadlock", ["4.4", "4.5", "4.6", "4.7", "4.8"], RED),
        ("buffer pool", "shared_buffers", ["3.5"], BLUE),
        ("heap page", "tuples, versions", ["3.1", "3.2"], NAVY),
        ("WAL + COMMIT", "durability", ["3.4"], GREEN),
        ("replicas", "copies, lag", ["6.2", "6.3", "6.1"], PURPLE),
        ("shards", "splits, keys, agreement", ["6.4", "6.5", "6.6"], AMBER),
    ]
    sw_, gap, sy = 330, 60, y0 + 70
    for i, (name, sub, tids, col) in enumerate(stops):
        sx = i * (sw_ + gap)
        b.rect(sx, sy, sw_, 90, fill="#ffffff", stroke=col, sw=3)
        b.text(sx + 16, sy + 12, name, 26, col)
        b.text(sx + 16, sy + 52, sub, 17, BODY)
        if i < len(stops) - 1:
            b.arrow([(sx + sw_ + 4, sy + 45), (sx + sw_ + gap - 4, sy + 45)], color=NAVY, sw=3)
        ty = sy + 110
        for tid in tids:
            _, t = idx[tid]
            lines = wrap_hl(f"{tid} {t['title']}", 30)
            b.text(sx + 6, ty, "\n".join(lines), 17, INK, link=link(tid))
            ty += len(lines) * 17 * LH + 8
    # the data model sits under everything, VACUUM cleans up after it
    base_y = sy + 420
    b.rect(0, base_y, 10 * (sw_ + gap) - gap, 70, fill=PALE_BLUE, stroke=BLUE, sw=2)
    b.text(20, base_y + 10, "under everything: the data model and SQL", 22, BLUE)
    x = 620
    for tid in ["1.1", "1.2", "1.3", "1.4", "1.5", "1.6"]:
        _, t = idx[tid]
        s = f"{tid} {t['title'].split(':')[0]}"
        b.text(x, base_y + 12, s, 17, INK, link=link(tid))
        x += tw(s, 17) + 40
    b.text(20, base_y + 42, "one table, many row versions: VACUUM cleans up after every UPDATE and DELETE  ->", 18,
           INK)
    _, t33 = idx["3.3"]
    b.text(880, base_y + 42, f"3.3 {t33['title']}", 18, RED, link=link("3.3"))

    # ------------------------------------------------------------------ section cards
    cy = base_y + 150
    b.text(0, cy, "THE SIX SECTIONS", 30, C["subtitle"])
    cy += 60
    cw, ch_gap = 1250, 60
    cols_y = [cy, cy, cy]
    for n, (sec, topics) in enumerate(secs):
        col = n % 3
        cx, yy = col * (cw + 80), cols_y[col]
        h = 120 + len(topics) * 34 + 20
        b.rect(cx, yy, cw, h, fill="#ffffff", stroke=NAVY, sw=2)
        b.text(cx + 24, yy + 18, f"{sec['num']}. {sec['name']}", 30, C["title"],
               link=f"[[{sec['board']}.excalidraw]]")
        b.text(cx + 24, yy + 64, "open board  ->", 18, BLUE, link=f"[[{sec['board']}.excalidraw]]")
        b.text(cx + 230, yy + 64, "recall board  ->", 18, BLUE, link=f"[[{sec['board']} Recall.excalidraw]]")
        b.text(cx + 460, yy + 64, f"review notes: review-notes/{sec['board']}.md", 16, BODY)
        ty = yy + 110
        for t in topics:
            chip_fill, chip_col = (("#fed7aa", "#c2410c") if t["label"] == "PRACTICAL"
                                   else ("#ede9fe", PURPLE))
            b.rect(cx + 24, ty, 26, 24, fill=chip_fill, stroke=chip_col, sw=1)
            b.text(cx + 30, ty + 2, t["label"][0], 16, chip_col)
            b.text(cx + 64, ty + 1, f"{t['id']}  {t['title']}", 19, INK, link=link(t["id"]))
            ty += 34
        cols_y[col] += h + ch_gap
    cy = max(cols_y) + 40

    # ------------------------------------------------------------------ lab setup
    b.text(0, cy, "LAB SETUP (once)", 30, C["subtitle"])
    src = ("# a local Postgres 18 with the lab database\n"
           "createdb dbms_lab\n"
           "psql -d dbms_lab -f labs/00-seed.sql            # customers, merchants, 1M transactions, ...\n"
           "\n"
           "# Section 4: every lab opens sessions B and C itself (dblink), through\n"
           "#            labs/4.0-helpers.sql. Nothing to do.\n"
           "# Section 5: pg_stat_statements must be loaded (see the header of labs/5.1-n-plus-1.sql)\n"
           "# Section 6: a real streaming replica on port 5433\n"
           "bash labs/6.0-replica-setup.sh\n"
           "psql -d dbms_lab -f labs/6.3-replication-lag.sql\n"
           "bash labs/6.0-replica-teardown.sh             # always: its slot keeps WAL on the primary\n"
           "\n"
           "# every lab is safe to rerun: demo tables, BEGIN ... ROLLBACK, or VACUUM ANALYZE at the end")
    b.code(0, cy + 50, src, 18, width=1900)
    b.save(Path(out) / "00 - DBMS map.excalidraw")
    print(Path(out) / "00 - DBMS map.excalidraw")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(build.VAULT_BOARDS))
    main(ap.parse_args().out)
