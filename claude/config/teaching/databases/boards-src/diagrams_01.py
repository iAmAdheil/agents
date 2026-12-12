"""Mechanism diagrams for Section 1 (Core Concepts). Each fn(b, x, y, w) -> height."""
import textwrap

from dlib import (BLUE, BODY, GREEN, INK, NAVY, PALE_GREEN, PALE_RED, RED,
                  bracket, mini_table, pill, title, tw, varrow)
from exlib import LH


def _wrap(s, n):
    return "\n".join(textwrap.wrap(s, n))


def _row_y(top, i, size):
    lh = size * LH + 6
    return top + lh + 8 + i * lh + lh / 2 - 2


# --------------------------------------------------------------------------- 1.1
def relational(b, x, y, w):
    yy = y + title(b, x, y, "THE RACE: TWO REQUESTS, ONE EMAIL (time flows down)")
    ax, bx_ = x + 170, x + 440
    b.box(ax - 110, yy, 220, 40, "Request A", kind="tertiary", size=16)
    b.box(bx_ - 110, yy, 220, 40, "Request B", kind="start", size=16)
    top = yy + 50
    steps = [
        ("A", "SELECT ... email='sam@x'\n-> 0 rows: \"free\"", INK),
        ("B", "SELECT ... email='sam@x'\n-> 0 rows: \"free\"", INK),
        ("A", "INSERT sam@x  (not yet\ncommitted)", INK),
        ("B", "INSERT sam@x  -> WAITS on\nA's unique index entry", "#b45309"),
        ("A", "COMMIT", GREEN),
        ("B", "ERROR 23505 unique_violation\n-> app returns 409", RED),
    ]
    b.line([(ax, top), (ax, top + len(steps) * 58 + 10)], color="#94a3b8", sw=2, dashed=True)
    b.line([(bx_, top), (bx_, top + len(steps) * 58 + 10)], color="#94a3b8", sw=2, dashed=True)
    for i, (who, s, col) in enumerate(steps):
        sy = top + 12 + i * 58
        cx = ax if who == "A" else bx_
        b.dot(cx, sy + 10, 6, color=col)
        b.text(cx + 16, sy, s, 14, col)
    side_x = x + w - 250
    b.box(side_x, top + 20, 250, 150,
          "WITHOUT UNIQUE:\nstep 4 succeeds.\nTwo users, one\nemail. No error\nanywhere.",
          fill=PALE_RED, stroke=RED, size=15, color=RED, kind=None)
    b.box(side_x, top + 190, 250, 110,
          "WITH UNIQUE:\nthe database is the\nonly referee both\nrequests share.",
          fill=PALE_GREEN, stroke=GREEN, size=15, color=GREEN, kind=None)
    yy = top + len(steps) * 58 + 40

    yy += title(b, x, yy, "WHERE THE FOREIGN KEY LIVES")
    rows = [
        ("1 : N", [("users", ["id  PK", "email"]), ("orders", ["id  PK", "user_id  FK"])],
         [(1, 1, 0, 0)], "FK on the MANY side"),
        ("M : N", [("students", ["id  PK"]),
                   ("enrollments", ["student_id  FK", "course_id   FK", "PK(both)"]),
                   ("courses", ["id  PK"])],
         [(1, 0, 0, 0), (1, 1, 2, 0)], "junction table"),
        ("1 : 1", [("users", ["id  PK"]), ("user_credentials", ["user_id FK UNIQUE", "pw_hash"])],
         [(1, 0, 0, 0)], "FK + UNIQUE"),
    ]
    size = 14
    for label, tables, links, caption in rows:
        b.text(x, yy + 30, label, 24, NAVY)
        tx, boxes = x + 110, []
        for name, cols_ in tables:
            tw_, _ = mini_table(b, tx, yy, name, cols_, size=size,
                                fk=[i for i, c in enumerate(cols_) if "FK" in c])
            boxes.append((tx, tw_))
            tx += tw_ + 70
        for src_t, src_r, dst_t, dst_r in links:
            sx, sw_ = boxes[src_t]
            dx, dw = boxes[dst_t]
            sy, dy = _row_y(yy, src_r, size), _row_y(yy, dst_r, size)
            if dx < sx:
                mid = (sx + dx + dw) / 2
                b.arrow([(sx - 4, sy), (mid, sy), (mid, dy), (dx + dw + 4, dy)], color=BLUE)
            else:
                mid = (sx + sw_ + dx) / 2
                b.arrow([(sx + sw_ + 4, sy), (mid, sy), (mid, dy), (dx - 4, dy)], color=BLUE)
        b.text(tx - 10, yy + 34, caption, 16, GREEN)
        yy += 150 if label == "M : N" else 125
    yy += 15

    yy += title(b, x, yy, "WHY AN UNINDEXED FOREIGN KEY HURTS")
    _, ch = b.code(x, yy, "DELETE FROM merchants WHERE merchant_id = 2001;\n"
                          "-- prove that NO transaction and NO settlement points at 2001", 15)
    yy += ch + 20
    half = (w - 40) / 2
    pill(b, x, yy, "no index on the FK columns", PALE_RED, RED, 14)
    tbl_y = yy + 50
    b.rect(x + 20, tbl_y, 150, 170, fill="#ffffff", stroke=NAVY, sw=2, rounded=False)
    for i in range(1, 12):
        b.line([(x + 20, tbl_y + i * 14), (x + 170, tbl_y + i * 14)], color="#cbd5e1", sw=1)
    b.text(x + 30, tbl_y + 178, "transactions: 1M rows", 14, BODY)
    b.arrow([(x + 190, tbl_y + 5), (x + 190, tbl_y + 165)], color=RED, sw=3)
    b.text(x + 205, tbl_y + 20, "trigger 1 reads\nEVERY row", 16, RED)
    b.text(x + 205, tbl_y + 70, "55 ms", 34, RED)
    b.text(x + 205, tbl_y + 125, "+ settlements\ntrigger 2.5 ms", 15, RED)
    rx = x + half + 40
    pill(b, rx, yy, "index on transactions(merchant_id)", PALE_GREEN, GREEN, 14)
    ty = yy + 60
    b.rect(rx + 100, ty, 60, 28, fill="#bfdbfe", stroke=BLUE, sw=1)
    for k, lx in enumerate((rx + 20, rx + 100, rx + 180)):
        b.rect(lx, ty + 70, 60, 28, fill="#ffffff", stroke=BLUE, sw=1)
        b.line([(rx + 130, ty + 28), (lx + 30, ty + 70)], color=GREEN if k == 1 else "#cbd5e1",
               sw=3 if k == 1 else 1)
    for lx in (rx + 60, rx + 100, rx + 140):
        b.rect(lx, ty + 140, 34, 22, fill="#ffffff", stroke=BLUE, sw=1)
    b.line([(rx + 130, ty + 98), (rx + 117, ty + 140)], color=GREEN, sw=3)
    b.text(rx + 260, ty, "one probe", 16, GREEN)
    b.text(rx + 260, ty + 24, "0.19 ms", 34, GREEN)
    b.text(rx + 260, ty + 80, "settlements is\nSTILL unindexed:\n1.8 ms left", 15, "#b45309")
    return tbl_y + 205 - y


# --------------------------------------------------------------------------- 1.2
def data_models(b, x, y, w):
    pw, ph, gap = (w - 60) / 3, 372, 30
    panels = [
        ("RELATIONAL", "Postgres, MySQL", "ad-hoc queries, joins, transactions, integrity",
         "sharding; very deep joins at huge scale"),
        ("DOCUMENT", "MongoDB, Firestore", "read or write ONE aggregate by id",
         "cross-document queries; renaming Sam in every copy"),
        ("KEY-VALUE", "Redis, Memcached", "get / put by exact key, O(1)",
         "any question across keys"),
        ("COLUMNAR", "ClickHouse, Parquet files", "scan a few columns of many rows; compression",
         "fetch or update ONE full row"),
        ("GRAPH", "Neo4j, Neptune", "deep, variable-depth traversal",
         "big tabular scans; sharding"),
        ("POLYGLOT", "normal in production", "each model does what it is cheap at",
         "keeping the copies in sync (CDC, outbox)"),
    ]
    for i, (name, eg, cheap, costly) in enumerate(panels):
        px, py = x + (i % 3) * (pw + gap), y + (i // 3) * (ph + gap)
        b.rect(px, py, pw, ph, fill="#ffffff", stroke="#cbd5e1", sw=1)
        b.text(px + 14, py + 10, name, 20, BLUE)
        b.text(px + 14, py + 38, eg, 13, BODY)
        dx, dy = px + 14, py + 66
        if name == "RELATIONAL":
            mini_table(b, dx, dy, "users", ["id", "name"], size=13, w=90)
            mini_table(b, dx + 140, dy, "orders", ["id", "user_id"], size=13, w=100, fk=[1])
            b.arrow([(dx + 140, dy + 58), (dx + 90, dy + 34)], color=BLUE)
        elif name == "DOCUMENT":
            b.code(dx, dy, '{"_id": 42,\n "user": {"name": "Sam"},\n "items": [{"sku": "A1"},\n'
                           '           {"sku": "B7"}]}', 12)
        elif name == "KEY-VALUE":
            b.box(dx, dy + 30, 120, 44, "session:af31", kind="tertiary", size=13)
            b.arrow([(dx + 125, dy + 52), (dx + 160, dy + 52)], color=NAVY)
            b.box(dx + 165, dy + 22, 90, 60, "?? opaque\nbytes ??", fill="#e5e7eb", stroke="#6b7280",
                  size=12, kind=None)
        elif name == "COLUMNAR":
            for k, col in enumerate(["id", "name", "salary", "dept"]):
                cx = dx + k * 62
                on = col == "salary"
                b.rect(cx, dy + 22, 52, 105, fill="#a7f3d0" if on else "#f1f5f9",
                       stroke=GREEN if on else "#94a3b8", sw=2 if on else 1, rounded=False)
                b.text(cx + 4, dy + 131, col, 12, GREEN if on else BODY)
            b.text(dx, dy, "AVG(salary) reads 1 strip", 13, GREEN)
        elif name == "GRAPH":
            pts = [(dx + 20, dy + 70), (dx + 90, dy + 25), (dx + 90, dy + 105), (dx + 170, dy + 50),
                   (dx + 230, dy + 95)]
            for a_, b_ in [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4)]:
                on = (a_, b_) in [(0, 1), (1, 3), (3, 4)]
                b.line([pts[a_], pts[b_]], color=BLUE if on else "#cbd5e1", sw=3 if on else 1)
            for k, (cx, cy) in enumerate(pts):
                b.ellipse(cx - 14, cy - 14, 28, 28, kind="tertiary" if k else "start")
            b.text(dx, dy + 128, "each hop = follow a pointer", 13, BLUE)
        elif name == "POLYGLOT":
            b.box(dx + 70, dy + 50, 110, 40, "Postgres", kind="primary", size=14, color="#ffffff")
            b.box(dx, dy, 90, 32, "Redis", fill="#fee2e2", stroke=RED, size=13, kind=None)
            b.box(dx + 165, dy, 100, 32, "ClickHouse", fill="#fef3c7", stroke="#b45309", size=13,
                  kind=None)
            b.arrow([(dx + 90, dy + 55), (dx + 60, dy + 34)], color=NAVY)
            b.arrow([(dx + 165, dy + 55), (dx + 200, dy + 34)], color=NAVY)
            b.text(dx + 40, dy + 104, "source of truth -> cache,\nanalytics copies", 12, BODY)
        cy_ = py + 228
        b.text(px + 14, cy_, "cheap:", 14, GREEN)
        b.text(px + 14, cy_ + 20, _wrap(cheap, 33), 14, INK)
        b.text(px + 14, cy_ + 70, "costly:", 14, RED)
        b.text(px + 14, cy_ + 90, _wrap(costly, 33), 14, INK)
    yy = y + 2 * ph + gap + 50

    yy += title(b, x, yy, "ONE OPERATION, TWO MODELS: \"Sam renames himself\"")
    mini_table(b, x, yy, "users (relational)", ["id | name", "7  | Sam -> Samuel", "8  | Maria"],
               size=15, hl=[1])
    b.text(x, yy + 130, "UPDATE users ... WHERE id = 7\n= 1 row", 15, GREEN)
    dx0 = x + 360
    b.text(dx0, yy - 4, "document model: his name was COPIED into every", 15, INK)
    b.text(dx0, yy + 16, "post and comment he wrote", 15, INK)
    for k in range(18):
        cx, cy = dx0 + (k % 6) * 92, yy + 48 + (k // 6) * 50
        b.rect(cx, cy, 80, 38, fill="#ffffff", stroke="#94a3b8", sw=1)
        b.text(cx + 8, cy + 10, "Sam", 14, RED)
    b.text(dx0, yy + 205, "= find and rewrite EVERY copy. Miss one and it is stale.", 15,
           RED)
    return yy + 240 - y


# --------------------------------------------------------------------------- 1.3
def normalization(b, x, y, w):
    yy = y + title(b, x, y, "ONE TABLE, THREE THINGS: THE DISEASE")
    rows = ["student | name     | course | title     | instr",
            "1       | Abhishek | CS101  | Databases | Codd",
            "1       | Abhishek | CS102  | Networks  | Cerf",
            "2       | Maria    | CS101  | Databases | Codd"]
    tw_, th_ = mini_table(b, x, yy, "enrollments_bad", rows, size=14, hl=[1, 3])
    notes = [("UPDATE", "'Databases' is stored twice. Rename one\nrow and the table contradicts itself.", 1),
             ("INSERT", "CS103 has no student yet: nowhere\nto store that the course exists.", None),
             ("DELETE", "Delete the only CS102 row and\n'Cerf teaches CS102' is gone too.", 2)]
    nx, ny = x + tw_ + 40, yy - 6
    for tag, s, row in notes:
        b.text(nx, ny, tag, 15, RED)
        b.text(nx + 70, ny, s, 14, INK)
        if row is not None:
            b.arrow([(nx - 6, ny + 9), (x + tw_ + 6, _row_y(yy, row, 14) + 2)], color=RED, sw=1)
        ny += 58
    yy += max(th_, ny - yy) + 20
    varrow(b, x + 200, yy, yy + 50, color=GREEN, label="split: one table per THING", size=16)
    yy += 62
    s_w, _ = mini_table(b, x, yy, "students", ["student_id  PK", "name"], size=14)
    e_x = x + s_w + 80
    e_w, _ = mini_table(b, e_x, yy, "enrollments", ["student_id  FK", "course_id   FK"], size=14,
                        fk=[0, 1])
    c_x = e_x + e_w + 80
    c_w, _ = mini_table(b, c_x, yy, "courses", ["course_id  PK", "title", "instructor"], size=14)
    r0, r1 = _row_y(yy, 0, 14), _row_y(yy, 1, 14)
    b.arrow([(e_x - 4, r0), (x + s_w + 4, r0)], color=BLUE)
    b.arrow([(e_x + e_w + 4, r1), (c_x - 4, r0)], color=BLUE)
    b.text(c_x + c_w + 20, yy + 20, "every fact\nlives in ONE row", 16, GREEN)
    yy += 150

    yy += title(b, x, yy, "CROW'S FOOT: \"a user has zero or many orders\"")
    ub = b.box(x, yy, 150, 50, "users", kind="tertiary", size=17)
    ob = b.box(x + 460, yy, 150, 50, "orders", kind="tertiary", size=17)
    ly = yy + 25
    b.line([(x + 150, ly), (x + 460, ly)], color=NAVY, sw=2)
    for dxx in (170, 182):
        b.line([(x + dxx, ly - 14), (x + dxx, ly + 14)], color=NAVY, sw=2)
    b.ellipse(x + 418, ly - 9, 18, 18, fill="#ffffff", stroke=NAVY)
    for dyy in (-16, 0, 16):
        b.line([(x + 440, ly), (x + 460, ly + dyy)], color=NAVY, sw=2)
    b.text(x + 150, ly + 32, "|| = exactly one user", 14, BODY)
    b.text(x + 340, ly + 32, "o< = zero or many orders", 14, BODY)
    b.text(x + 630, yy + 4, "orders.user_id NOT NULL:\nan order always has a user", 14, GREEN)
    yy += 125

    yy += title(b, x, yy, "3NF vs BCNF: court bookings (each rate_type belongs to ONE court)")
    cw_, ch_ = mini_table(b, x, yy, "court_bookings",
                          ["court | start_time | rate_type", "1     | 09:00      | SAVER",
                           "1     | 11:00      | SAVER", "2     | 09:00      | PREMIUM",
                           "2     | 11:00      | PREMIUM"], size=14, hl=[1, 2])
    b.text(x + cw_ + 30, yy + 4,
           "rate_type -> court, but rate_type is not a\nsuperkey: BCNF fails.\n"
           "court is part of the key (court, start_time),\nso 3NF lets it pass.\n"
           "Bug: 'SAVER is court 1' is stored twice.", 14, INK)
    yy += ch_ + 40

    yy += title(b, x, yy, "THE LADDER: EACH FORM FORBIDS ONE MORE THING")
    steps = [("1NF", "one value\nper cell"), ("2NF", "no partial\ndependency\n(whole key)"),
             ("3NF", "no transitive\ndependency\n(nothing but\nthe key)"),
             ("BCNF", "every\ndeterminant\nis a superkey")]
    sw_, base = (w - 3 * 16) / 4, yy + 260
    fills = ["#eff6ff", "#dbeafe", "#bfdbfe", "#93c5fd"]
    for i, (nf, rule) in enumerate(steps):
        h = 110 + i * 45
        sx = x + i * (sw_ + 16)
        b.rect(sx, base - h, sw_, h, fill=fills[i], stroke=NAVY, sw=3 if nf == "3NF" else 1,
               rounded=False)
        b.text(sx + 14, base - h + 10, nf, 26, NAVY)
        b.text(sx + 14, base - h + 48, rule, 15, INK)
    b.text(x + 2 * (sw_ + 16) + 4, base + 10, "<- production target", 16, GREEN)
    return base + 40 - y


# --------------------------------------------------------------------------- 1.4
def denormalization(b, x, y, w):
    yy = y + title(b, x, y, "WHAT ACTUALLY MAKES THE READ FAST (top 20 merchants by count)")
    bars = [("(a) no index", 37.0, RED, "37 ms: counts 1M rows"),
            ("(b) index on transactions(merchant_id)", 35.0, "#b45309",
             "35 ms: still reads 1M index entries"),
            ("(c) stored txn_count column", 0.26, GREEN, "0.26 ms: reads 2,000 numbers")]
    scale = (w - 20) / 37.0
    for i, (lab, ms, col, note_) in enumerate(bars):
        by = yy + i * 78
        b.text(x, by, lab, 15, INK)
        bw = max(6, ms * scale)
        b.rect(x, by + 24, bw, 28, fill=col, stroke=col, sw=1, rounded=False)
        b.text(x + (bw + 12 if bw < 200 else 12), by + 29, note_, 15,
               INK if bw < 200 else "#ffffff")
    yy += 3 * 78 + 10
    b.text(x, yy, "An index finds FEW rows fast. It cannot make an aggregate over 1M rows cheap.\n"
                  "That is the case where a stored copy earns its write cost.", 15, NAVY)
    yy += 70

    yy += title(b, x, yy, "THE WRITE SIDE: WHO KEEPS THE COPY IN SYNC?")
    b.box(x, yy + 60, 200, 60, "transactions\n(source of truth)", kind="primary", size=15,
          color="#ffffff")
    b.box(x + w - 230, yy + 60, 230, 60, "merchants.txn_count\n(the copy)", kind="tertiary",
          size=15)
    labels = [("app code, same transaction", NAVY, False), ("AFTER INSERT/DELETE trigger", GREEN, False),
              ("batch / REFRESH (stale between)", BODY, True)]
    for i, (lab, col, dashed) in enumerate(labels):
        ly = yy + 40 + i * 40
        b.arrow([(x + 205, ly + 30), (x + w - 235, ly + 30)], color=col, dashed=dashed)
        b.text(x + 240, ly + 8, lab, 14, col)
    sy = yy + 210
    b.box(x, sy, 200, 56, "COPY / TRUNCATE /\nmigration / psql", kind="start", size=14)
    b.arrow([(x + 100, sy), (x + 100, yy + 124)], color=RED, dashed=True)
    b.text(x + 220, sy + 4, "skips the app path (and TRUNCATE skips row triggers).\n"
                            "No trigger: txn_count stays 79,172, real count 79,173.", 15, RED)
    yy = sy + 90

    yy += title(b, x, yy, "HOT UPDATE: why you must not index the counter")
    half = (w - 40) / 2
    for k, (lab, hot, col, txt) in enumerate([
            ("txn_count NOT indexed", "110 / 200 HOT", GREEN,
             "new row version on the SAME page,\nno index entry written"),
            ("txn_count indexed", "0 / 200 HOT", RED,
             "every +1 also writes a new index\nentry: more WAL, index bloat")]):
        px = x + k * (half + 40)
        pill(b, px, yy, lab, PALE_GREEN if col == GREEN else PALE_RED, col, 14)
        b.text(px, yy + 46, hot, 28, col)
        b.text(px, yy + 88, txt, 14, INK)
    return yy + 140 - y


# --------------------------------------------------------------------------- 1.5
def sql_fundamentals(b, x, y, w):
    yy = y + title(b, x, y, "LOGICAL EVALUATION ORDER (not the order you write it)")
    steps = ["FROM / JOIN", "WHERE", "GROUP BY", "HAVING", "SELECT", "DISTINCT", "ORDER BY", "LIMIT"]
    bw, bh, gap = (w - 3 * 40) / 4, 54, 40
    pos = {}
    for i, s in enumerate(steps):
        r, c = divmod(i, 4)
        bx, by = x + c * (bw + gap), yy + r * (bh + 120)
        kind = "primary" if s == "SELECT" else "white"
        b.box(bx, by, bw, bh, s, kind=kind, size=17, color="#ffffff" if s == "SELECT" else NAVY)
        pos[s] = (bx, by)
        if c < 3:
            b.arrow([(bx + bw + 4, by + bh / 2), (bx + bw + gap - 4, by + bh / 2)], color=NAVY)
    hx, hy = pos["HAVING"]
    sx, sy = pos["SELECT"]
    b.arrow([(hx + bw / 2, hy + bh + 4), (hx + bw / 2, hy + bh + 80), (sx + bw / 2, hy + bh + 80),
             (sx + bw / 2, sy - 4)], color=NAVY)
    wx, wy = pos["WHERE"]
    b.text(wx - 20, wy + bh + 8, "WHERE fee > 150\n-> ERROR: no \"fee\" yet", 14, RED)
    b.text(sx, sy + bh + 8, "alias \"fee\" is born here\n(window functions run just before)", 14, GREEN)
    ox, oy = pos["ORDER BY"]
    b.text(ox, oy + bh + 8, "ORDER BY fee -> works\nORDER BY fee + 0 -> fails", 14, GREEN)
    yy += 2 * bh + 120 + 70

    yy += title(b, x, yy, "FAN-OUT: two one-to-many branches multiply")
    mini_table(b, x, yy + 30, "merchant", ["M1"], size=15)
    t_w, _ = mini_table(b, x + 140, yy, "transactions", ["M1 | 100", "M1 | 200", "M1 | 300"], size=15)
    s_w, _ = mini_table(b, x + 140, yy + 130, "settlements", ["M1 | S1", "M1 | S2"], size=15)
    jx = x + 140 + max(t_w, s_w) + 90
    b.arrow([(x + 140 + max(t_w, s_w) + 10, yy + 100), (jx - 10, yy + 100)], color=RED)
    b.text(x + 140 + max(t_w, s_w) + 8, yy + 52, "JOIN both\n3 x 2", 14, RED)
    joined = ["M1 | 100 | S1", "M1 | 100 | S2", "M1 | 200 | S1", "M1 | 200 | S2",
              "M1 | 300 | S1", "M1 | 300 | S2"]
    j_w, j_h = mini_table(b, jx, yy, "6 joined rows", joined, size=15, hl=[0, 1])
    b.text(jx + j_w + 20, yy + 20, "each amount\nappears TWICE\n\nSUM = 1,200\ntrue = 600", 16, RED)
    yy += max(j_h, 230) + 20
    b.text(x, yy, "Lab: 571 txns x 21 settlements = 11,991 rows; the total is exactly 21x too big.\n"
                  "Fix: aggregate each branch to one row per merchant FIRST, then join.", 15, NAVY)
    yy += 70

    yy += title(b, x, yy, "LEFT JOIN + WHERE on the right table = a silent INNER JOIN")
    rows = ["M1 | 2026-09-22 | 40,197.50", "M2 | NULL       | NULL", "M3 | NULL       | NULL"]
    t1w, t1h = mini_table(b, x, yy, "after LEFT JOIN", rows, size=14, hl=[1, 2])
    b.text(x, yy + t1h + 6, "padded rows: M2, M3 have no\nrecent settlement", 13, BODY)
    ax = x + t1w + 20
    b.arrow([(ax, yy + 50), (ax + 150, yy + 50)], color=RED)
    b.text(ax + 4, yy + 58, "WHERE s.settled_on\n>= '2026-09-19'", 13, RED)
    t2x = ax + 170
    mini_table(b, t2x, yy, "after WHERE", rows, size=14, strike=[1, 2])
    b.text(t2x, yy + t1h + 6, "NULL >= date is UNKNOWN,\nWHERE keeps only TRUE", 13, RED)
    yy += t1h + 70
    pill(b, x, yy, "2000 merchants -> 1309.   Fix: move the date test into ON.", PALE_RED, RED, 16)
    yy += 70

    yy += title(b, x, yy, "WHY NOT IN RETURNS NOTHING")
    _, ch = b.code(x, yy, "-- NOT IN = \"!= every value\". customer 99, list {7, 12, NULL}\n"
                          "99 != 7     ->  TRUE\n"
                          "99 != 12    ->  TRUE\n"
                          "99 != NULL  ->  ==UNKNOWN==\n"
                          "TRUE AND TRUE AND UNKNOWN  =  ==UNKNOWN==  -> row dropped\n"
                          "-- every row is FALSE or UNKNOWN  ->  0 rows", 14)
    b.box(x + 610, yy, w - 610, ch,
          "NOT EXISTS asks one\nquestion: \"is there a\nmatching row?\"\nOnly TRUE or FALSE.\n"
          "-> 98,162 rows", fill=PALE_GREEN, stroke=GREEN, size=15, color=GREEN, kind=None)
    return yy + ch + 10 - y


# --------------------------------------------------------------------------- 1.6
def window_functions(b, x, y, w):
    yy = y + title(b, x, y, "GROUP BY COLLAPSES ROWS.  A WINDOW KEEPS EVERY ROW.")
    src = ["m1 | 100", "m1 |  50", "m1 |  30", "m1 |  20"]
    tw1, th1 = mini_table(b, x, yy, "transactions", src, size=15)
    b.arrow([(x + tw1 + 10, yy + 40), (x + tw1 + 140, yy + 20)], color=RED)
    b.text(x + tw1 + 20, yy - 2, "GROUP BY m", 14, RED)
    mini_table(b, x + tw1 + 150, yy - 10, "1 row", ["m1 | sum 200"], size=15)
    b.arrow([(x + tw1 + 10, yy + 70), (x + tw1 + 140, yy + 110)], color=GREEN)
    b.text(x + tw1 + 8, yy + 122, "SUM(amount) OVER\n(PARTITION BY m)", 14, GREEN)
    mini_table(b, x + tw1 + 150, yy + 70, "4 rows survive",
               ["m1 | 100 | 200", "m1 |  50 | 200", "m1 |  30 | 200", "m1 |  20 | 200"], size=15,
               hl=[0, 1, 2, 3])
    yy += 70 + th1 + 60

    yy += title(b, x, yy, "THE DEFAULT FRAME ON A TIE: SUM(amount) OVER (ORDER BY day)")
    rows = ["d1 | 100", "d2 |  50   <- current row", "d2 |  30", "d3 |  20"]
    tw2, th2 = mini_table(b, x, yy, "ordered partition", rows, size=16, hl=[1])
    lh = 16 * LH + 6
    top = yy + lh + 8
    bracket(b, x + tw2 + 10, top, top + 2 * lh - 4, GREEN,
            "ROWS ... CURRENT ROW\n= 100 + 50 = 150", 15)
    bracket(b, x + tw2 + 250, top, top + 3 * lh - 4, RED,
            "RANGE (the default)\nruns to the LAST PEER\n= 100 + 50 + 30 = 180", 15)
    b.text(x, yy + th2 + 8, "the two d2 rows are PEERS: the same ORDER BY value (a tie)", 14,
           "#6d28d9")
    yy += th2 + 44
    b.text(x, yy, "Both d2 rows show 180 under RANGE: the running total stalls on ties.\n"
                  "Only the final row agrees, so checking the last total never finds the bug.",
           15, RED)
    yy += 70

    yy += title(b, x, yy, "SESSIONS: flag the boundaries, then a running SUM of the flag")
    srows = ["login_at | gap     | flag | SUM(flag)", "10:00    | -       |  1   |  1",
             "10:05    | 5 min   |  0   |  1", "11:00    | 55 min  |  1   |  2",
             "11:10    | 10 min  |  0   |  2", "13:00    | 110 min |  1   |  3"]
    s_w, s_h = mini_table(b, x, yy, "logins of one customer", srows, size=15, hl=[1, 3, 5])
    b.text(x + s_w + 30, yy + 10,
           "flag = 1 when gap > 30 min\n(LAG gives the gap).\n\n"
           "The running SUM only steps\nat a boundary, so it IS the\nsession id.\n\n"
           "GROUP BY it -> 3 sessions.", 15, INK)
    yy += s_h + 50

    yy += title(b, x, yy, "WHERE CAN A WINDOW RESULT BE USED?")
    chain = ["WHERE", "GROUP BY", "HAVING", "WINDOW", "SELECT", "ORDER BY"]
    cx = x
    for i, s in enumerate(chain):
        on = s == "WINDOW"
        bw_ = tw(s, 15) + 24
        b.box(cx, yy, bw_, 40, s, kind="primary" if on else "white", size=15,
              color="#ffffff" if on else NAVY)
        if i < len(chain) - 1:
            b.arrow([(cx + bw_ + 3, yy + 20), (cx + bw_ + 27, yy + 20)], color=NAVY)
        cx += bw_ + 30
    b.text(x, yy + 50, "WHERE rn <= 3 runs BEFORE rn exists -> compute rn in a CTE, filter outside.",
           15, RED)
    return yy + 80 - y


DIAGRAMS = {
    "relational-data-model": relational,
    "data-models-overview": data_models,
    "schema-design-normalization": normalization,
    "denormalization": denormalization,
    "sql-fundamentals": sql_fundamentals,
    "window-functions": window_functions,
}
