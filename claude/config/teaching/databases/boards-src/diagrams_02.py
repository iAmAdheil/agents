"""Mechanism diagrams for Section 2 (Indexes and Query Execution). fn(b, x, y, w) -> height."""
from dlib import (BLUE, BODY, GREEN, INK, NAVY, PALE_GREEN, PALE_RED, RED,
                  bracket, mini_table, pill, title, tw)
from exlib import LH

AMBER, PURPLE = "#b45309", "#6d28d9"


def _node(b, x, y, w, h, s, fill="#ffffff", stroke=NAVY, size=13, color=None):
    return b.box(x, y, w, h, s, fill=fill, stroke=stroke, size=size, color=color or INK, kind=None)


# --------------------------------------------------------------------------- 2.1
def btree(b, x, y, w):
    yy = y + title(b, x, y, "ONE LOOKUP: WHERE customer_id = 42   (1M rows = 3 levels)")
    cx = x + w / 2
    _node(b, cx - 150, yy, 300, 40, "root:  | 25k | 50k | 75k |", fill="#bfdbfe")
    lvl2 = [x + 40, x + 290, x + 540, x + 790 - 60]
    for i, lx in enumerate(lvl2):
        on = i == 0
        _node(b, lx, yy + 90, 150, 36, ["| 12 | 40 | 90 |", "| 26k | 31k |", "| 51k | 60k |",
                                         "| 80k | 92k |"][i], fill="#dbeafe" if on else "#ffffff")
        b.line([(cx, yy + 40), (lx + 75, yy + 90)], color=GREEN if on else "#cbd5e1",
               sw=3 if on else 1)
    leaves = ["1..11", "12..39", "40..89", "90..140", "141..199", "200..260"]
    lw, ly = (w - 5 * 18) / 6, yy + 180
    for i, s in enumerate(leaves):
        lx = x + i * (lw + 18)
        on = i == 2
        _node(b, lx, ly, lw, 38, s, fill=PALE_GREEN if on else "#ffffff",
              stroke=GREEN if on else NAVY)
        if i < 5:
            b.arrow([(lx + lw + 2, ly + 19), (lx + lw + 16, ly + 19)], color=BLUE, both=True, sw=1)
    b.line([(lvl2[0] + 110, yy + 126), (x + 2 * (lw + 18) + lw / 2, ly)], color=GREEN, sw=3)
    b.text(x, ly + 48, "leaves are sorted and LINKED: a range = one descent, then walk sideways ->",
           14, BLUE)
    hx = x + 2 * (lw + 18)
    b.arrow([(hx + lw / 2, ly + 70), (hx + lw / 2, ly + 115)], color=GREEN)
    b.text(hx + lw / 2 + 10, ly + 76, "42 -> TID (page 1523, slot 7)", 14, GREEN)
    _node(b, hx - 40, ly + 118, 260, 40, "heap page 1523: the row", fill="#fef3c7", stroke=AMBER)
    b.text(x, ly + 172, "a few index pages + the heap page, whatever the table size.  Lab: 45 ms -> 0.045 ms",
           15, NAVY)
    yy = ly + 225

    yy += title(b, x, yy, "SELECTIVITY DECIDES THE PLAN (share of rows the condition keeps)")
    zones = [("Index/Bitmap", 0.18, GREEN), ("Bitmap Heap Scan", 0.32, AMBER), ("Seq Scan", 0.50, RED)]
    zx = x
    for name, frac, col in zones:
        zw = (w - 10) * frac
        b.rect(zx, yy, zw, 34, fill={"#047857": PALE_GREEN, AMBER: "#fef3c7", RED: PALE_RED}[col],
               stroke=col, sw=2, rounded=False)
        b.text(zx + 8, yy + 8, name, 15, col)
        zx += zw
    marks = [("customer 42: 4 rows (Bitmap)", 0.02), ("PENDING: 2%", 0.28), ("SUCCESS: 90%", 0.9)]
    for lab, pos in marks:
        mx = x + (w - 10) * pos
        b.line([(mx, yy + 34), (mx, yy + 56)], color=INK, sw=2)
        b.text(max(x, mx - tw(lab, 13) / 2), yy + 60, lab, 13, INK)
    yy += 100

    yy += title(b, x, yy, "WHAT A B-TREE ON email CAN SERVE (collation en_US.UTF-8)")
    rows = [("email = 'user42@example.com'", "yes", GREEN),
            ("lower(email) = '...'", "no: needs an index ON lower(email)", RED),
            ("email LIKE 'user42%'", "only with text_pattern_ops (or C collation)", AMBER),
            ("email LIKE '%@example.com'", "never: no start point", RED),
            ("email <> '...'", "no: not a contiguous range", RED)]
    for i, (q, a, col) in enumerate(rows):
        ry = yy + i * 30
        b.text(x, ry, q, 15, INK)
        b.text(x + 380, ry, a, 15, col)
    return yy + len(rows) * 30 + 10 - y


# --------------------------------------------------------------------------- 2.2
def hash_index(b, x, y, w):
    yy = y + title(b, x, y, "SAME URLS, TWO STRUCTURES")
    half = (w - 40) / 2
    b.text(x, yy, "B-tree: stores the URL, keeps ORDER", 15, NAVY)
    urls = [".../category-1/item/0a3f...", ".../category-1/item/1b77...", ".../category-1/item/9c12...",
            ".../category-2/item/04e1...", ".../category-2/item/7d20..."]
    for i, u in enumerate(urls):
        _node(b, x, yy + 26 + i * 36, half, 30, u, size=13, fill="#eff6ff")
    b.text(x, yy + 214, "neighbours stay together:\nranges, ORDER BY, prefix LIKE work", 14, GREEN)
    hx = x + half + 40
    b.text(hx, yy, "Hash: stores a 4-byte code, NO order", 15, PURPLE)
    buckets = [("bucket 0", ["0x0a3f19c2", "0x7d2004b1"]), ("bucket 1", ["0x9c12e0aa"]),
               ("bucket 2", ["0x1b77c3de", "0x04e1f275"]), ("bucket 3", [])]
    for i, (bn, codes) in enumerate(buckets):
        by = yy + 26 + i * 46
        _node(b, hx, by, 90, 38, bn, size=13, fill="#ede9fe", stroke=PURPLE)
        for k, c in enumerate(codes):
            _node(b, hx + 100 + k * 120, by + 4, 112, 30, c, size=12, stroke=PURPLE)
    b.text(hx, yy + 214, "neighbours are scattered:\nonly = can find anything", 14, RED)
    yy += 270

    yy += title(b, x, yy, "WHAT EACH ONE CAN DO")
    rows = [("url = '...'", "yes", "yes"), ("url > '...' / BETWEEN", "yes", "no"),
            ("ORDER BY url LIMIT 5", "yes", "no"), ("LIKE 'https://...%'", "yes*", "no"),
            ("UNIQUE / PRIMARY KEY", "yes", "no (ERROR)"), ("two columns", "yes", "no (ERROR)"),
            ("index-only scan", "yes", "no")]
    b.text(x + 420, yy, "B-tree", 15, NAVY)
    b.text(x + 600, yy, "Hash", 15, PURPLE)
    for i, (q, bt, hs) in enumerate(rows):
        ry = yy + 28 + i * 28
        b.text(x, ry, q, 15, INK)
        b.text(x + 420, ry, bt, 15, GREEN)
        b.text(x + 600, ry, hs, 15, GREEN if hs == "yes" else RED)
    b.text(x, yy + 28 + len(rows) * 28, "* with text_pattern_ops under a non-C collation", 13, BODY)
    yy += 60 + len(rows) * 28

    yy += title(b, x, yy, "THE ONE WIN: SIZE ON LONG KEYS (200k URLs)")
    for i, (lab, mb, col) in enumerate([("B-tree", 33.0, NAVY), ("Hash", 6.5, PURPLE)]):
        by = yy + i * 42
        b.text(x, by + 6, lab, 15, col)
        b.rect(x + 90, by, (w - 250) * mb / 33.0, 30, fill=col, stroke=col, sw=1, rounded=False)
        b.text(x + 100 + (w - 250) * mb / 33.0, by + 6, f"{mb:g} MB", 15, col)
    return yy + 90 - y


# --------------------------------------------------------------------------- 2.3
def composite(b, x, y, w):
    yy = y + title(b, x, y, "status = 'PENDING' AND created_at >= '09-01'")
    half = (w - 40) / 2
    left = ["FAILED  | 09-20", "PENDING | 08-14", "PENDING | 08-30", "PENDING | 09-02",
            "PENDING | 09-11", "PENDING | 09-24", "SUCCESS | 08-02", "SUCCESS | 09-03"]
    right = ["08-30 | PENDING", "08-30 | SUCCESS", "09-01 | SUCCESS", "09-02 | PENDING",
             "09-02 | SUCCESS", "09-03 | FAILED", "09-03 | SUCCESS", "09-11 | PENDING"]
    tw1, th1 = mini_table(b, x, yy + 26, "(status, created_at)", left, size=15, hl=[3, 4, 5])
    b.text(x, yy, "equality first", 15, GREEN)
    lh = 15 * LH + 6
    top = yy + 26 + lh + 8
    bracket(b, x + tw1 + 8, top + 3 * lh, top + 6 * lh - 4, GREEN, "seek to PENDING,\nread 3,\nstop", 13)
    rx = x + half + 40
    tw2, _ = mini_table(b, rx, yy + 26, "(created_at, status)", right, size=15, hl=[3, 7])
    b.text(rx, yy, "range first", 15, RED)
    bracket(b, rx + tw2 + 8, top + 2 * lh, top + 8 * lh - 4, RED, "walk EVERY\nentry since\n09-01,\ncheck status\non each", 13)
    yy += th1 + 50
    b.text(x, yy, "Lab: 10 pages, 0.16 ms", 17, GREEN)
    b.text(rx, yy, "Lab: 276 pages, 2.6 ms", 17, RED)
    yy += 50

    yy += title(b, x, yy, "LEFTMOST PREFIX: index (a, b, c)")
    rows = [("WHERE a = 1", "seek", GREEN), ("WHERE a = 1 AND b = 2", "seek", GREEN),
            ("WHERE a = 1 AND b = 2 AND c = 3", "seek (full key)", GREEN),
            ("WHERE a = 1 AND c = 3", "seek on a, FILTER c", AMBER),
            ("WHERE a = 1 AND b > 5 AND c = 9", "seek a, range b, FILTER c", AMBER),
            ("WHERE b = 2", "no seek (PG 18 skip scan if a has few values)", RED),
            ("WHERE b = 2 AND c = 3", "no seek", RED)]
    for i, (q, a, col) in enumerate(rows):
        ry = yy + i * 30
        b.text(x, ry, q, 15, INK)
        b.text(x + 400, ry, a, 15, col)
    yy += len(rows) * 30 + 30

    yy += title(b, x, yy, "POSTGRES 18 SKIP SCAN: one descent per value of the skipped column")
    for i, (lab, n, pages, col) in enumerate([("(status, created_at), 3 statuses", "4 descents", "27 pages", GREEN),
                                             ("(merchant_id, created_at), 2,000 merchants", "1,084 descents", "~4,000 pages", RED)]):
        ry = yy + i * 34
        b.text(x, ry, lab, 15, INK)
        b.text(x + 480, ry, n, 15, col)
        b.text(x + 660, ry, pages, 15, col)
    return yy + 80 - y


# --------------------------------------------------------------------------- 2.4
def clustered(b, x, y, w):
    yy = y + title(b, x, y, "WHERE DO THE ROWS LIVE?")
    half = (w - 40) / 2
    b.text(x, yy, "MySQL InnoDB: rows INSIDE the PK tree", 15, NAVY)
    _node(b, x + 110, yy + 30, 200, 34, "PK root", fill="#bfdbfe")
    for k in range(3):
        lx = x + k * 140
        _node(b, lx, yy + 110, 130, 58, f"id {k * 3 + 1}-{k * 3 + 3}\nfull rows here", size=12,
              fill="#dbeafe")
        b.line([(x + 210, yy + 64), (lx + 65, yy + 110)], color="#94a3b8", sw=1)
    _node(b, x + 20, yy + 200, 160, 34, "index on email", fill="#ede9fe", stroke=PURPLE)
    b.arrow([(x + 180, yy + 217), (x + 300, yy + 217), (x + 300, yy + 170)], color=PURPLE)
    b.text(x + 190, yy + 240, "stores the PK (id 7),\nthen walks the PK tree:\n2 tree walks", 13, PURPLE)
    rx = x + half + 40
    b.text(rx, yy, "Postgres: every index points into a HEAP", 15, NAVY)
    _node(b, rx + 60, yy + 30, 180, 34, "index leaves: TIDs", fill="#bfdbfe")
    pages_top = yy + 100
    for r in range(3):
        for c in range(6):
            px, py = rx + c * 70, pages_top + r * 44
            corr = r == 0 and c in (1, 2)
            scat = (r, c) in [(0, 5), (1, 0), (1, 3), (2, 1), (2, 4), (2, 5)]
            fill = PALE_GREEN if corr else (PALE_RED if scat else "#ffffff")
            stroke = GREEN if corr else (RED if scat else "#94a3b8")
            b.rect(px, py, 60, 36, fill=fill, stroke=stroke, sw=2 if (corr or scat) else 1,
                   rounded=False)
    b.text(rx, pages_top + 140, "green: correlated range (txn_id) -> 46 pages\n"
                                "red: uncorrelated range (created_at) -> 1,754 pages", 13, INK)
    yy = pages_top + 200

    yy += title(b, x, yy, "CORRELATION (pg_stats): heap order vs column order")
    bx0, bw = x + 20, w - 40
    b.line([(bx0, yy + 30), (bx0 + bw, yy + 30)], color=NAVY, sw=2)
    for v, lab in [(-1, "-1"), (0, "0"), (1, "+1")]:
        px = bx0 + (v + 1) / 2 * bw
        b.line([(px, yy + 22), (px, yy + 38)], color=NAVY, sw=2)
        b.text(px - 8, yy + 42, lab, 14, NAVY)
    for v, lab, col, dy in [(1.0, "txn_id 1.000", GREEN, -26), (0.004, "created_at 0.004", RED, -26),
                            (0.41, "0.41 after churn", AMBER, -26)]:
        px = bx0 + (v + 1) / 2 * bw
        b.dot(px, yy + 30, 7, color=col)
        b.text(min(px - 10, bx0 + bw - tw(lab, 13)), yy + 30 + dy, lab, 13, col)
    yy += 100
    b.text(x, yy, "CLUSTER t USING t_created: 1,754 -> 37 pages, but ONCE, under ACCESS EXCLUSIVE,\n"
                  "and txn_id's correlation fell to 0.002: a table has ONE physical order.", 15, NAVY)
    return yy + 50 - y


# --------------------------------------------------------------------------- 2.5
def covering(b, x, y, w):
    yy = y + title(b, x, y, "SELECT email WHERE city = 'Pune'")
    b.text(x, yy, "plain index (city)", 15, RED)
    _node(b, x, yy + 26, 220, 36, "Pune -> TID", fill="#ffffff")
    _node(b, x + 330, yy + 26, 220, 36, "heap page: email", fill="#fef3c7", stroke=AMBER)
    b.arrow([(x + 222, yy + 44), (x + 326, yy + 44)], color=RED, sw=2)
    b.text(x + 572, yy + 32, "x 7,937 rows = 1,147 heap pages", 15, RED)
    b.text(x, yy + 84, "covering index (city) INCLUDE (email)", 15, GREEN)
    _node(b, x, yy + 110, 330, 36, "Pune | email=user41@...  | TID", fill=PALE_GREEN, stroke=GREEN)
    b.text(x + 350, yy + 116, "answer is in the leaf: Index Only Scan, 52 pages", 15, GREEN)
    yy += 180

    yy += title(b, x, yy, "THE VISIBILITY MAP: one bit per heap page")
    for i in range(12):
        px = x + i * 74
        dirty = i in (2, 5, 6, 10)
        b.rect(px, yy, 64, 50, fill=PALE_RED if dirty else PALE_GREEN, stroke=RED if dirty else GREEN,
               sw=2, rounded=False)
        b.text(px + 22, yy + 14, "0" if dirty else "1", 18, RED if dirty else GREEN)
    b.text(x, yy + 62, "1 = every row on the page is visible to everyone: skip the heap.\n"
                       "0 = page changed since the last VACUUM: go and check (Heap Fetches).", 14, INK)
    yy += 120
    steps = [("after VACUUM", "Heap Fetches: 0", GREEN), ("UPDATE 375 rows", "Heap Fetches: 3,039", RED),
             ("VACUUM again", "Heap Fetches: 0", GREEN)]
    for i, (a, bb, col) in enumerate(steps):
        px = x + i * 310
        pill(b, px, yy, a, "#ffffff", NAVY, 14)
        b.text(px, yy + 44, bb, 20, col)
        if i < 2:
            b.arrow([(px + 200, yy + 16), (px + 300, yy + 16)], color=NAVY)
    return yy + 90 - y


# --------------------------------------------------------------------------- 2.6
def partial_expr(b, x, y, w):
    yy = y + title(b, x, y, "PARTIAL: index only the rows you query (90% soft-deleted)")
    n = 20
    cw = (w - 20) / n
    for i in range(n):
        live = i in (4, 15)
        b.rect(x + i * cw, yy + 110, cw - 4, 36, fill="#ffffff" if live else "#e5e7eb",
               stroke=GREEN if live else "#9ca3af", sw=2 if live else 1, rounded=False)
    _node(b, x, yy, 300, 34, "full index: 3,992 kB", fill="#ffffff")
    _node(b, x + w - 330, yy, 330, 34, "WHERE deleted_at IS NULL: 416 kB", fill=PALE_GREEN,
          stroke=GREEN)
    for i in range(0, n, 3):
        b.line([(x + 150, yy + 34), (x + i * cw + cw / 2, yy + 110)], color="#cbd5e1", sw=1)
    for i in (4, 15):
        b.arrow([(x + w - 165, yy + 34), (x + i * cw + cw / 2, yy + 108)], color=GREEN, sw=2)
    b.text(x, yy + 156, "grey = deleted rows (never queried, never written to the partial index)", 13,
           BODY)
    yy += 200

    yy += title(b, x, yy, "THE PLANNER MUST PROVE THE INDEX'S WHERE")
    rows = [("WHERE email = ? AND deleted_at IS NULL", "uses it", GREEN),
            ("WHERE email = ?", "cannot: the answer might be a deleted row", RED),
            ("WHERE status = $1   (generic plan)", "cannot: $1 is unknown at planning time", RED)]
    for i, (q, a, col) in enumerate(rows):
        b.text(x, yy + i * 30, q, 15, INK)
        b.text(x + 430, yy + i * 30, a, 15, col)
    yy += 110

    yy += title(b, x, yy, "EXPRESSION: index the transformed value")
    vals = ["'Sam@x.com'", "'sam@x.com'", "'SAM@X.COM'"]
    for i, v in enumerate(vals):
        _node(b, x, yy + i * 46, 180, 36, v, fill="#ffffff")
        b.arrow([(x + 182, yy + i * 46 + 18), (x + 300, yy + 64)], color=PURPLE, sw=1)
    _node(b, x + 300, yy + 46, 200, 36, "lower() -> 'sam@x.com'", fill="#ede9fe", stroke=PURPLE)
    b.text(x + 520, yy + 40, "UNIQUE on lower(email):\nthe 2nd and 3rd are rejected\n(23505)", 14, RED)
    b.text(x, yy + 150, "function must be IMMUTABLE. Bonus: ANALYZE now keeps statistics on\n"
                        "lower(city): estimate 500 (a guess) -> 8,010 (real 7,938).", 14, NAVY)
    return yy + 200 - y


# --------------------------------------------------------------------------- 2.7
def planning(b, x, y, w):
    yy = y + title(b, x, y, "THE PATH OF A QUERY")
    stages = ["Parser", "Rewriter", "Planner", "Executor"]
    bw = (w - 3 * 40) / 4
    for i, s in enumerate(stages):
        on = s == "Planner"
        b.box(x + i * (bw + 40), yy, bw, 50, s, kind="primary" if on else "white", size=16,
              color="#ffffff" if on else NAVY)
        if i < 3:
            b.arrow([(x + i * (bw + 40) + bw + 3, yy + 25), (x + (i + 1) * (bw + 40) - 3, yy + 25)],
                    color=NAVY)
    b.text(x + bw + 40, yy + 58, "views expanded here\n(a view = saved query)", 13, BODY)
    b.text(x + 2 * (bw + 40), yy + 58, "search + cost,\nnever measures", 13, BODY)
    yy += 120

    yy += title(b, x, yy, "INSIDE THE PLANNER: estimate, cost, pick the cheapest")
    _node(b, x, yy + 40, 190, 60, "pg_stats\n(sampled photo)", fill="#fef3c7", stroke=AMBER)
    b.arrow([(x + 192, yy + 70), (x + 262, yy + 70)], color=AMBER)
    _node(b, x + 265, yy + 40, 150, 60, "row\nestimates", fill="#fef3c7", stroke=AMBER)
    cands = [("Bitmap scan + Sort (no LIMIT)", "21,657", False),
             ("Index Scan Backward (LIMIT 10)", "9.24", True)]
    for i, (s, c, on) in enumerate(cands):
        cy = yy + 20 + i * 56
        _node(b, x + 480, cy, 300, 38, s, fill=PALE_GREEN if on else "#ffffff",
              stroke=GREEN if on else NAVY, size=13)
        b.text(x + 790, cy + 10, c, 15, GREEN if on else BODY)
        b.arrow([(x + 417, yy + 70), (x + 478, cy + 19)], color="#94a3b8", sw=1)
    b.text(x, yy + 150, "Every cost is arithmetic on the row estimates: a wrong estimate -> a wrong plan.",
           15, RED)
    yy += 200

    yy += title(b, x, yy, "cost=startup..total  (merchant 1, ORDER BY created_at DESC)")
    scale = (w - 60) / 21657.0
    b.text(x, yy, "Sort", 15, NAVY)
    b.rect(x + 50, yy, 21458 * scale, 26, fill="#f1f5f9", stroke="#94a3b8", sw=1, rounded=False)
    b.rect(x + 50 + 21458 * scale, yy, max(4, 199 * scale), 26, fill=RED, stroke=RED, sw=1,
           rounded=False)
    b.text(x + 60, yy + 5, "startup 21,458: nothing comes out until the sort ends", 13, BODY)
    b.text(x, yy + 44, "Index", 15, NAVY)
    b.rect(x + 50, yy + 44, 12, 26, fill=GREEN, stroke=GREEN, sw=1, rounded=False)
    b.text(x + 70, yy + 49, "startup 0.42: rows stream out at once. LIMIT 10 stops at 9.24.", 13,
           GREEN)
    yy += 100

    yy += title(b, x, yy, "PREPARED STATEMENTS")
    for i in range(7):
        on = i >= 5
        b.box(x + i * 110, yy, 100, 44, "generic" if on else f"custom {i + 1}",
              fill="#ede9fe" if on else "#ffffff", stroke=PURPLE if on else NAVY, size=13,
              color=PURPLE if on else INK, kind=None)
    b.text(x, yy + 54, "after ~5 runs: one plan for ALL values. With skew, status = 'PENDING' got a\n"
                       "Seq Scan built for the average value.", 14, PURPLE)
    return yy + 110 - y


# --------------------------------------------------------------------------- 2.8
def explain(b, x, y, w):
    yy = y + title(b, x, y, "HOW TO READ A PLAN (annotated example)")
    plan = ("Nested Loop  (cost=0.43..8912 ==rows=12==) (actual ==rows=48213== loops=1)\n"
            "  ->  Seq Scan on merchants m  (rows=4) (actual rows=40 loops=1)\n"
            "        Filter: (category = 'RETAIL')\n"
            "  ->  Index Scan using idx_txn_merchant on transactions t\n"
            "        (==rows=3==) (actual time=0.09..1030 ==rows=1205 loops=40==)\n"
            "        Index Cond: (merchant_id = m.merchant_id)\n"
            "        Filter: (status = 'SUCCESS')\n"
            "        ==Rows Removed by Filter: 8734==")
    cw_, ch = b.code(x, yy, plan, 14, width=w)
    notes = [
        ("1", "estimate vs actual at EVERY node. Top: 12 vs 48,213 (echo)", yy + 16),
        ("2", "the LOWEST divergent node is the cause: 3 vs 1,205", yy + 80),
        ("3", "per loop! 1030 ms x 40 loops = 41 s, 1205 x 40 = 48,200 rows", yy + 100),
        ("4", "rows fetched from the heap, then thrown away: 8734 x 40", yy + 150),
    ]
    yy += ch + 20
    for i, (n, s, _) in enumerate(notes):
        b.box(x, yy + i * 36, 30, 30, n, kind="primary", size=15, color="#ffffff")
        b.text(x + 44, yy + i * 36 + 5, s, 15, INK)
    yy += 4 * 36 + 16
    b.text(x, yy, "Fix: index (merchant_id, status) moves status from Filter into Index Cond.", 15, GREEN)
    yy += 50

    yy += title(b, x, yy, "WARNING SIGNS")
    signs = [("Rows Removed by Filter: 1M", "an index request"),
             ("Filter (not Index Cond)", "fetched, then discarded"),
             ("Batches: 16 under Hash", "hash spilled: work_mem or bad estimate"),
             ("Sort Method: external merge Disk", "sort spilled to disk"),
             ("Heap Fetches: 3039", "visibility map behind: VACUUM"),
             ("Seq Scan inside a Nested Loop", "the inner side has no index")]
    for i, (s, m) in enumerate(signs):
        b.text(x, yy + i * 28, s, 15, RED)
        b.text(x + 420, yy + i * 28, m, 15, INK)
    yy += len(signs) * 28 + 20

    yy += title(b, x, yy, "BUFFERS: count pages, not milliseconds")
    b.code(x, yy, "Buffers: shared hit=219 read=223    -- 1st run: 223 pages from the OS\n"
                  "Buffers: shared hit=442             -- 2nd run: all from Postgres's cache", 14)
    return yy + 90 - y


# --------------------------------------------------------------------------- 2.9
def joins(b, x, y, w):
    yy = y + title(b, x, y, "ONE QUESTION: for a row of A, where are its matches in B?")
    col = (w - 40) / 3
    heads = [("NESTED LOOP", GREEN), ("HASH JOIN", PURPLE), ("MERGE JOIN", BLUE)]
    for i, (h, c) in enumerate(heads):
        b.text(x + i * (col + 20), yy, h, 18, c)
    top = yy + 34
    # nested loop
    for k in range(4):
        _node(b, x, top + k * 40, 70, 32, f"m{k + 1}", size=13)
        b.arrow([(x + 72, top + k * 40 + 16), (x + 150, top + 70)], color=GREEN, sw=1)
    _node(b, x + 152, top + 50, 120, 44, "index probe\non inner", fill=PALE_GREEN, stroke=GREEN)
    b.text(x, top + 170, "O(N x log M)\nbest: small outer +\nindexed inner", 13, INK)
    # hash join
    hx = x + col + 20
    _node(b, hx, top, 120, 34, "merchants (2k)", size=12)
    b.arrow([(hx + 60, top + 36), (hx + 60, top + 58)], color=PURPLE)
    for k in range(4):
        b.rect(hx + k * 44, top + 60, 38, 38, fill="#ede9fe", stroke=PURPLE, sw=1, rounded=False)
    b.text(hx + 180, top + 70, "build", 13, PURPLE)
    _node(b, hx, top + 130, 150, 34, "transactions (1M)", size=12)
    b.arrow([(hx + 75, top + 128), (hx + 75, top + 100)], color=PURPLE)
    b.text(hx + 160, top + 136, "probe", 13, PURPLE)
    b.text(hx, top + 170, "O(N + M), = only\nsmaller side is built\nneeds work_mem", 13, INK)
    # merge join
    mx = x + 2 * (col + 20)
    for k, v in enumerate([1, 2, 2, 5]):
        _node(b, mx, top + k * 36, 60, 30, str(v), size=13, fill="#eff6ff")
    for k, v in enumerate([1, 2, 3, 5, 5]):
        _node(b, mx + 150, top + k * 30, 60, 26, str(v), size=13, fill="#eff6ff")
    b.arrow([(mx + 62, top + 51), (mx + 148, top + 45)], color=BLUE)
    b.text(mx, top + 170, "O(N + M) if sorted\n(an index gives order\nfor free); = only in PG", 13, INK)
    yy = top + 250

    yy += title(b, x, yy, "THE ESTIMATE CLIFF: why a wrong Nested Loop has no ceiling")
    rows = [("estimate: 5 outer rows", 5, GREEN, "5 index probes: 2 ms"),
            ("reality: 500,000 outer rows", 500000, RED, "500,000 probes: 40 minutes")]
    for i, (lab, n, c, s) in enumerate(rows):
        ry = yy + i * 44
        b.text(x, ry + 6, lab, 15, INK)
        b.rect(x + 300, ry, max(6, (w - 320) * n / 500000), 30, fill=c, stroke=c, sw=1,
               rounded=False)
        b.text(x + 310 if n < 1000 else x + 310, ry + 6, s, 15, "#ffffff" if n > 1000 else c)
    yy += 100
    b.text(x, yy, "A wrong hash join only spills (Batches > 1). Fix the ESTIMATE (ANALYZE,\n"
                  "CREATE STATISTICS), not the join type. 500,000 x ~5 ms random reads = ~40 min.", 15, NAVY)
    return yy + 60 - y


# --------------------------------------------------------------------------- 2.10
def statistics(b, x, y, w):
    yy = y + title(b, x, y, "WHERE A ROW ESTIMATE COMES FROM")
    stages = [("ANALYZE", "samples\n~30,000 rows"), ("pg_stats", "MCV, histogram,\nn_distinct"),
              ("selectivity", "fraction kept"), ("rows", "table rows x\nselectivity"),
              ("plan", "cost -> choice")]
    bw = (w - 4 * 26) / 5
    for i, (s, sub) in enumerate(stages):
        bx = x + i * (bw + 26)
        b.box(bx, yy, bw, 40, s, kind="tertiary" if i < 4 else "primary", size=15,
              color=NAVY if i < 4 else "#ffffff")
        b.text(bx + 4, yy + 46, sub, 12, BODY)
        if i < 4:
            b.arrow([(bx + bw + 2, yy + 20), (bx + bw + 24, yy + 20)], color=NAVY)
    yy += 120

    yy += title(b, x, yy, "THE INDEPENDENCE TRAP: city = 'Mumbai' AND state = 'MH'")
    b.ellipse(x + 20, yy, 300, 200, fill="#dbeafe", stroke=BLUE)
    b.text(x + 60, yy + 20, "state = MH: 28.4%", 15, BLUE)
    b.ellipse(x + 80, yy + 60, 170, 110, fill="#bfdbfe", stroke=NAVY)
    b.text(x + 100, yy + 100, "Mumbai: 13.6%", 15, NAVY)
    b.text(x + 20, yy + 208, "every Mumbai row IS an MH row", 14, NAVY)
    rx = x + 380
    b.text(rx, yy + 10, "planner multiplies:", 15, INK)
    b.text(rx, yy + 36, "13.6% x 28.4% = 3.9%  ->  3,853 rows", 17, RED)
    b.text(rx, yy + 74, "truth: 13.6%  ->  13,561 rows", 17, GREEN)
    b.text(rx, yy + 120, "fix: CREATE STATISTICS (dependencies, mcv)\n     ON city, state ... ; ANALYZE\n"
                         "-> estimate 13,430", 14, NAVY)
    yy += 250

    yy += title(b, x, yy, "STALE STATISTICS AFTER A BULK LOAD")
    pts = [("last ANALYZE", NAVY), ("+150,000 rows\nfor merchant 5000", AMBER),
           ("estimate: 381", RED), ("ANALYZE", NAVY), ("estimate: 147,813", GREEN)]
    b.line([(x, yy + 20), (x + w - 20, yy + 20)], color="#94a3b8", sw=2)
    for i, (lab, c) in enumerate(pts):
        px = x + 20 + i * (w - 60) / 4
        b.dot(px, yy + 20, 8, color=c)
        b.text(min(max(x, px - 50), x + w - tw(lab, 13)), yy + 36, lab, 13, c)
    b.text(x, yy + 90, "autovacuum waits for ~10% of the table to change before it re-analyzes:\n"
                       "end every bulk load with ANALYZE.", 14, NAVY)
    return yy + 140 - y


DIAGRAMS = {
    "btree-indexes": btree,
    "hash-indexes": hash_index,
    "composite-indexes": composite,
    "clustered-vs-nonclustered-indexes": clustered,
    "covering-indexes": covering,
    "partial-and-expression-indexes": partial_expr,
    "query-planning": planning,
    "explain-analyze": explain,
    "join-algorithms": joins,
    "statistics-cardinality": statistics,
}
