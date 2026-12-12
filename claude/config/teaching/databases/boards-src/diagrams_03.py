"""Mechanism diagrams for Section 3 (Storage Internals). fn(b, x, y, w) -> height."""
import math

from dlib import (BLUE, BODY, GREEN, INK, NAVY, PALE_GREEN, PALE_RED, RED,
                  mini_table, pill, title, tw)

AMBER, PURPLE, GREY = "#b45309", "#6d28d9", "#9ca3af"


def _box(b, x, y, w, h, s, fill="#ffffff", stroke=NAVY, size=13, color=None):
    return b.box(x, y, w, h, s, fill=fill, stroke=stroke, size=size, color=color or INK, kind=None)


# --------------------------------------------------------------------------- 3.1
def heap(b, x, y, w):
    yy = y + title(b, x, y, "ONE 8 KB PAGE (byte 0 at the top, byte 8191 at the bottom)")
    px, pw = x, 430
    _box(b, px, yy, pw, 40, "header (24 bytes): pd_lsn, pd_lower, pd_upper", fill="#e0e7ff")
    for i in range(3):
        _box(b, px + i * 90, yy + 40, 88, 34, f"slot {i + 1}", fill="#dbeafe", stroke=BLUE)
    b.text(px + 290, yy + 52, "slots grow forward ->", 12, BLUE)
    b.rect(px, yy + 74, pw, 160, fill="#ffffff", stroke="#cbd5e1", sw=1, rounded=False)
    b.text(px + 120, yy + 142, "free space (the hole)", 15, BODY)
    tuples = [("tuple 3  @8072", 234), ("tuple 2  @8112", 272), ("tuple 1  @8152", 310)]
    for s, dy in tuples:
        _box(b, px, yy + dy, pw, 38, s, fill="#fef3c7", stroke=AMBER)
    b.text(px + 280, yy + 350, "<- tuples grow backward\n   from byte 8192", 13, AMBER)
    for i, (s, dy) in enumerate(tuples[::-1]):
        b.arrow([(px + i * 90 + 44, yy + 74), (px + i * 90 + 44 + 30, yy + dy + 19)],
                color=BLUE, sw=1)
    # right: TID and the index
    rx = x + pw + 70
    _box(b, rx, yy + 10, 360, 50, "index entry: key 42 -> TID (0, 2)", fill="#ede9fe",
         stroke=PURPLE)
    b.arrow([(rx, yy + 35), (px + 90 + 60, yy + 58)], color=PURPLE, sw=2)
    b.text(rx, yy + 76, "The index points at the SLOT, the slot\npoints at the bytes. Postgres can move\n"
                        "a tuple inside the page (compaction)\nwithout touching any index.", 14, INK)
    b.text(rx, yy + 180, "lab: 3 rows -> slots end at byte\n24 + 3 x 4 = 36, tuples start at\nbyte 8072. free = 8072 - 36 = 8,036", 14, GREEN)
    yy += 380

    yy += title(b, x, yy, "UPDATE row 2: a NEW version, the old one stays")
    rows = ["slot 1 | xmin 72948 | xmax 0     | ctid (0,1)",
            "slot 2 | xmin 72948 | xmax 72949 | ctid (0,4)",
            "slot 3 | xmin 72948 | xmax 0     | ctid (0,3)",
            "slot 4 | xmin 72949 | xmax 0     | ctid (0,4)"]
    tw_, th_ = mini_table(b, x, yy, "heap_page_items after the UPDATE", rows, size=14, hl=[1, 3])
    b.text(x + tw_ + 30, yy + 20, "old version: \"died in\" 72949,\npoints forward to (0,4)\n\n"
                                  "row 2's ctid: (0,2) -> (0,4)\n=> ctid is NOT a row ID", 14, RED)
    yy += th_ + 40

    yy += title(b, x, yy, "TRUNCATE vs DELETE")
    _box(b, x, yy, 260, 44, "file t82_27457 (full)", fill="#fef3c7", stroke=AMBER)
    b.arrow([(x + 262, yy + 22), (x + 380, yy + 22)], color=GREEN)
    b.text(x + 272, yy - 18, "TRUNCATE", 14, GREEN)
    _box(b, x + 382, yy, 260, 44, "file t82_27462 (empty)", fill=PALE_GREEN, stroke=GREEN)
    b.text(x + 660, yy + 4, "swap the file: O(1), no dead rows\n(but ACCESS EXCLUSIVE lock)", 14, GREEN)
    b.text(x, yy + 60, "DELETE: mark every row dead (xmax), WAL for each, then VACUUM.", 14, RED)
    return yy + 100 - y


# --------------------------------------------------------------------------- 3.2
def mvcc(b, x, y, w):
    yy = y + title(b, x, y, "TWO SESSIONS, ONE ROW, NO WAITING (time flows down)")
    ax, bx_ = x + 150, x + 520
    b.box(ax - 110, yy, 220, 38, "Session A (reader)", kind="tertiary", size=15)
    b.box(bx_ - 110, yy, 220, 38, "Session B (writer)", kind="start", size=15)
    top = yy + 48
    steps = [("A", "BEGIN REPEATABLE READ\nSELECT balance -> 10000", INK),
             ("B", "UPDATE balance = 1\n(does NOT wait)", GREEN),
             ("A", "SELECT balance -> 10000\n(its snapshot)", NAVY),
             ("A", "COMMIT; SELECT -> 1", INK)]
    b.line([(ax, top), (ax, top + 4 * 58)], color=GREY, sw=2, dashed=True)
    b.line([(bx_, top), (bx_, top + 4 * 58)], color=GREY, sw=2, dashed=True)
    for i, (who, s, col) in enumerate(steps):
        sy = top + 10 + i * 58
        cx = ax if who == "A" else bx_
        b.dot(cx, sy + 10, 6, color=col)
        b.text(cx + 14, sy, s, 13, col)
    yy = top + 4 * 58 + 30

    yy += title(b, x, yy, "WHAT IS ON THE PAGE")
    rows = ["(0,7)  | xmin 72956 | xmax 72958 | -> (0,51) | balance 100",
            "(0,51) | xmin 72958 | xmax 0     | -> (0,51) | balance 90"]
    tw_, th_ = mini_table(b, x, yy, "row id 7: two versions", rows, size=14, hl=[1])
    b.text(x + tw_ + 20, yy + 10, "A's snapshot started before\n72958: it still reads the\n"
                                  "first version. Everyone\nnewer reads the second.", 14, INK)
    yy += th_ + 40

    yy += title(b, x, yy, "SNAPSHOT  xmin : xmax : in-progress list")
    line_y = yy + 40
    b.line([(x, line_y), (x + w - 20, line_y)], color=NAVY, sw=2)
    marks = [(0.1, "98", GREEN), (0.25, "100", AMBER), (0.4, "101", GREEN), (0.55, "102", AMBER),
             (0.7, "103", GREEN), (0.85, "104", RED)]
    for pos, lab, col in marks:
        mx = x + (w - 20) * pos
        b.dot(mx, line_y, 8, color=col)
        b.text(mx - 12, line_y + 14, lab, 14, col)
    b.text(x, yy - 4, "snapshot 100:104:100,102", 15, NAVY)
    b.text(x, line_y + 44, "green = committed before me: visible.  amber = in the in-progress list:\n"
                           "invisible for my WHOLE snapshot, even if it commits later.  red = 104+: had\n"
                           "not started: invisible.", 13, INK)
    yy += 150

    yy += title(b, x, yy, "HOT UPDATE: no new index entry")
    _box(b, x, yy, 170, 40, "index: id 10", fill="#ede9fe", stroke=PURPLE)
    _box(b, x + 240, yy, 150, 40, "slot 10 (old)", fill="#e5e7eb", stroke=GREY)
    _box(b, x + 460, yy, 170, 40, "slot 52 (new)", fill=PALE_GREEN, stroke=GREEN)
    b.arrow([(x + 172, yy + 20), (x + 238, yy + 20)], color=PURPLE)
    b.arrow([(x + 392, yy + 20), (x + 458, yy + 20)], color=GREEN)
    b.text(x + 650, yy + 4, "same page, no indexed\ncolumn changed", 13, GREEN)
    b.text(x, yy + 54, "lab: 10/10 balance updates were HOT; 0/10 updates of the indexed id.", 14, NAVY)
    return yy + 90 - y


# --------------------------------------------------------------------------- 3.3
def bloat(b, x, y, w):
    yy = y + title(b, x, y, "THE SAME 25 MB FILE, THREE MOMENTS")
    cols, rows_ = 20, 4
    cw = (w - 20) / cols
    stages = [("after DELETE 90%: dead rows", "dead"), ("after VACUUM: reusable holes", "holes")]
    for si, (lab, kind) in enumerate(stages):
        sy = yy + si * 130
        b.text(x, sy, lab + "  (25 MB)", 15, RED if kind == "dead" else AMBER)
        for r in range(rows_):
            for c in range(cols):
                live = (r * cols + c) % 10 == 0
                if kind == "dead":
                    fill, st = ("#ffffff", GREEN) if live else ("#9ca3af", GREY)
                else:
                    fill, st = ("#ffffff", GREEN) if live else ("#fefce8", "#e5e7eb")
                b.rect(x + c * cw, sy + 26 + r * 22, cw - 3, 18, fill=fill, stroke=st, sw=1,
                       rounded=False)
    sy = yy + 260
    b.text(x, sy, "after VACUUM FULL: a new, compact file (2,496 kB)", 15, GREEN)
    for r in range(1):
        for c in range(8):
            b.rect(x + c * cw, sy + 26, cw - 3, 18, fill="#ffffff", stroke=GREEN, sw=1,
                   rounded=False)
    b.text(x, sy + 54, "full scan of the 30,000 live rows: 3,136 pages before -> 312 pages after", 14, NAVY)
    yy = sy + 100

    yy += title(b, x, yy, "THE XMIN HORIZON: one open snapshot pins everything newer")
    ly = yy + 40
    b.line([(x, ly), (x + w - 20, ly)], color=NAVY, sw=2)
    b.text(x + w - 60, ly + 36, "time ->", 13, BODY)
    b.rect(x + 160, ly - 30, w - 240, 60, fill=PALE_RED, stroke=RED, sw=1, rounded=False)
    b.text(x + 170, ly - 26, "every row version deleted in here: \"dead but not yet removable\"", 13, RED)
    b.dot(x + 160, ly, 9, color=PURPLE)
    b.text(x + 60, ly + 36, "a session opened a\nsnapshot and went idle", 13, PURPLE)
    b.text(x, ly + 90, "lab: \"0 removed, 60000 remain, 30000 are dead but not yet removable\"\n"
                       "-> after that session committed: 30,000 removed.", 14, INK)
    yy = ly + 150

    yy += title(b, x, yy, "WRAPAROUND: 32-bit xids live on a circle")
    cx, cy, r = x + 130, yy + 110, 90
    b.ellipse(cx - r, cy - r, 2 * r, 2 * r, fill="#ffffff", stroke=NAVY)
    b.ellipse(cx - 30, cy - 30, 60, 60, fill="#dbeafe", stroke=BLUE)
    b.text(cx - 22, cy - 9, "now", 14, BLUE)
    for ang, lab, col in [(-60, "past 2.1 bn", GREEN), (120, "future 2.1 bn", RED)]:
        a = math.radians(ang)
        b.text(cx + (r + 16) * math.cos(a) - 30, cy + (r + 16) * math.sin(a) - 8, lab, 13, col)
    b.text(x + 280, yy + 10, "2^32 = 4.3 billion xids around the circle:\nhalf looks like the past, half like the future.\n"
                             "An unfrozen row older than 2.1 billion xids\nflips into the \"future\" and vanishes.\n\n"
                             "VACUUM FREEZES old rows: frozen = always past.\n"
                             "200 million: routine anti-wraparound vacuum\n"
                             "40 million before the limit: warnings\n"
                             "3 million before: all writes refused\n  -> fix: a plain VACUUM (not VACUUM FULL)", 14, INK)
    return yy + 230 - y


# --------------------------------------------------------------------------- 3.4
def wal(b, x, y, w):
    yy = y + title(b, x, y, "WHAT A COMMIT WAITS FOR")
    lanes = [("client", x), ("WAL (sequential)", x + 280), ("data page", x + 600)]
    for lab, lx in lanes:
        b.text(lx, yy, lab, 15, NAVY)
        b.line([(lx + 40, yy + 26), (lx + 40, yy + 330)], color=GREY, sw=2, dashed=True)
    steps = [(x + 40, yy + 50, "UPDATE", INK), (x + 320, yy + 90, "record appended\n(in memory)", INK),
             (x + 640, yy + 110, "page changed in\nmemory: DIRTY", AMBER),
             (x + 40, yy + 170, "COMMIT", INK), (x + 320, yy + 190, "fsync WAL to disk", GREEN),
             (x + 40, yy + 240, "\"OK\"", GREEN),
             (x + 640, yy + 290, "written much later\nat a checkpoint", BODY)]
    for sx, sy, s, col in steps:
        b.dot(sx, sy + 8, 6, color=col)
        b.text(sx + 12, sy, s, 13, col)
    b.arrow([(x + 60, yy + 178), (x + 318, yy + 198)], color=GREEN)
    b.arrow([(x + 318, yy + 205), (x + 60, yy + 246)], color=GREEN)
    yy += 360

    yy += title(b, x, yy, "CRASH RECOVERY: replay from the last checkpoint")
    b.line([(x, yy + 30), (x + w - 20, yy + 30)], color=NAVY, sw=3)
    for pos, lab, col in [(0.05, "checkpoint\n(redo point)", BLUE), (0.38, "rec 0/1400\nskip", GREY),
                          (0.62, "rec 0/1600\napply", GREEN), (0.9, "crash", RED)]:
        px = x + (w - 20) * pos
        b.dot(px, yy + 30, 8, color=col)
        b.text(px - 30, yy + 44, lab, 13, col)
    b.text(x, yy + 100, "the page on disk has pd_lsn 0/1500. record LSN > page LSN -> apply; else skip.\n"
                        "after replay pd_lsn = 0/1600, so a 2nd replay skips both: safe to repeat.\n"
                        "Full-page images are pasted over torn pages.", 14, INK)
    yy += 170

    yy += title(b, x, yy, "FULL-PAGE WRITES: the first change after a checkpoint")
    scale = (w - 260) / 19281
    for i, (lab, v, col) in enumerate([("1st UPDATE", 19281, RED), ("2nd UPDATE", 127, GREEN)]):
        by = yy + i * 40
        b.text(x, by + 6, lab, 14, INK)
        b.rect(x + 120, by, max(6, v * scale), 28, fill=col, stroke=col, sw=1, rounded=False)
        b.text(x + 130 + max(6, v * scale), by + 6, f"{v:,} bytes", 14, col)
    yy += 100

    yy += title(b, x, yy, "2,000 commits (macOS laptop: not a true flush)")
    scale = (w - 260) / 62.4
    for i, (lab, v, col) in enumerate([("sync on", 62.4, NAVY), ("sync off", 6.3, AMBER)]):
        by = yy + i * 40
        b.text(x, by + 6, lab, 14, INK)
        b.rect(x + 120, by, v * scale, 28, fill=col, stroke=col, sw=1, rounded=False)
        b.text(x + 130 + v * scale, by + 6, f"{v} ms", 14, col)
    b.text(x, yy + 90, "off: a crash may lose the last commits. Never corruption: WAL order still holds.", 14, AMBER)
    return yy + 130 - y


# --------------------------------------------------------------------------- 3.5
def buffer_pool(b, x, y, w):
    yy = y + title(b, x, y, "CLOCK-SWEEP: which buffer gets evicted?")
    cx, cy, r = x + 200, yy + 170, 140
    slots = [("A", " ", "2->1"), ("B", "p", "1"), ("C", " ", "1->0"), ("D", " ", "0"),
             ("E", " ", "3"), ("F", "p", "5"), ("G", " ", "1"), ("H", " ", "4")]
    for i, (nm, pin, uc) in enumerate(slots):
        a = math.radians(-90 + i * 45)
        sx, sy = cx + r * math.cos(a) - 34, cy + r * math.sin(a) - 22
        victim = i == 3
        fill = PALE_RED if victim else ("#e0e7ff" if pin == "p" else "#ffffff")
        _box(b, sx, sy, 68, 44, nm + (" PIN" if pin == "p" else "") + f"\nuse {uc}", fill=fill,
             stroke=RED if victim else NAVY, size=12, color=RED if victim else INK)
    b.arrow([(cx, cy), (cx, cy - 100)], color=AMBER, sw=3)
    b.text(cx - 40, cy + 10, "clock\nhand", 13, AMBER)
    b.text(x + 420, yy + 40, "at each buffer:\n  pinned (in use)      -> skip\n"
                             "  usage count > 0      -> count - 1, move on\n"
                             "  usage count 0        -> EVICT (red)\n\n"
                             "each access: usage + 1 (max 5)\n"
                             "hand starts at A: A 2->1, B pinned: skip,\nC 1->0, D is 0: EVICT D\n\n"
                             "no global lock per access,\nunlike a true LRU list", 14, INK)
    yy += 350

    yy += title(b, x, yy, "A BIG SCAN GETS ITS OWN SMALL RING")
    b.rect(x, yy, w - 20, 60, fill="#eff6ff", stroke=BLUE, sw=1, rounded=False)
    b.text(x + 10, yy + 8, "shared_buffers: 16,384 buffers (128 MB): everyone's hot pages", 14, BLUE)
    b.rect(x + w - 180, yy + 12, 140, 36, fill="#fef3c7", stroke=AMBER, sw=2, rounded=False)
    b.text(x + w - 172, yy + 20, "ring (scan)", 13, AMBER)
    b.text(x, yy + 76, "lab: full scan of 10,389 pages -> only 282 pages (2.2 MB) stay cached:\n"
                       "3 processes (parallel scan) x 94 pages each. settlements (442 pages) stays cached.", 14, INK)
    yy += 140

    yy += title(b, x, yy, "WHO WRITES DIRTY PAGES (this cluster)")
    writers = [("checkpointer", 70345, GREEN), ("background writer", 16239, AMBER),
               ("client backends", 11743, RED)]
    scale = (w - 300) / 70345
    for i, (lab, v, col) in enumerate(writers):
        by = yy + i * 38
        b.text(x, by + 6, lab, 14, INK)
        b.rect(x + 190, by, v * scale, 26, fill=col, stroke=col, sw=1, rounded=False)
        b.text(x + 200 + v * scale, by + 5, f"{v:,}", 14, col)
    b.text(x, yy + 124, "client-backend writes = a query had to write a dirty page itself before\n"
                        "it could reuse the buffer (after first flushing the WAL up to that page).", 13, RED)
    return yy + 175 - y


DIAGRAMS = {
    "heap-storage-layout": heap,
    "mvcc": mvcc,
    "table-bloat-and-autovacuum": bloat,
    "write-ahead-log": wal,
    "buffer-pool": buffer_pool,
}
