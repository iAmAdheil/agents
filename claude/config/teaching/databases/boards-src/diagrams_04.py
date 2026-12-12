"""Mechanism diagrams for Section 4 (Transactions and Concurrency). fn(b, x, y, w) -> height."""
from dlib import (BLUE, BODY, GREEN, INK, NAVY, PALE_BLUE, PALE_GREEN, PALE_RED, RED,
                  mini_table, title, tw)

AMBER, PURPLE, GREY = "#b45309", "#6d28d9", "#9ca3af"
PALE_AMBER = "#fef3c7"


def _box(b, x, y, w, h, s, fill="#ffffff", stroke=NAVY, size=13, color=None):
    return b.box(x, y, w, h, s, fill=fill, stroke=stroke, size=size, color=color or INK, kind=None)


# --------------------------------------------------------------------------- 4.1
def acid(b, x, y, w):
    yy = y + title(b, x, y, "FOUR LETTERS, FOUR MECHANISMS")
    rows = [("A", "Atomicity: all or nothing", "commit log: the xid is COMMITTED\nor ABORTED (no undo log)", BLUE),
            ("C", "Consistency: YOUR rules hold", "your CHECK, UNIQUE, FK, NOT NULL,\ntriggers. Nothing else.", RED),
            ("I", "Isolation: others never see\nyour uncommitted work", "snapshots (3.2) + row locks,\nthe level decides how much (4.2)", PURPLE),
            ("D", "Durability: survives a crash", "WAL flushed to disk\nbefore COMMIT returns (3.4)", GREEN)]
    for i, (ch, name, mech, col) in enumerate(rows):
        ry = yy + i * 70
        b.ellipse(x, ry, 50, 50, fill="#ffffff", stroke=col, sw=3)
        b.text(x + 17, ry + 12, ch, 22, col)
        b.text(x + 70, ry + (6 if "\n" in name else 14), name, 15, col)
        _box(b, x + 400, ry, 460, 52, mech, fill="#f8fafc", stroke=col, size=13)
    b.text(x + 70, yy + 4 * 70 + 2, "C is the odd one out: A, I, D are mechanisms; C checks the homework you gave it.",
           13, RED)
    yy += 4 * 70 + 50

    yy += title(b, x, yy, "ONE ERROR ABORTS THE WHOLE TRANSACTION")
    _box(b, x, yy + 20, 110, 44, "BEGIN", fill=PALE_BLUE, stroke=BLUE)
    _box(b, x + 170, yy + 20, 150, 44, "statements OK", fill=PALE_GREEN, stroke=GREEN)
    _box(b, x + 390, yy + 10, 250, 64, "ABORTED\nevery command -> 25P02", fill=PALE_RED, stroke=RED)
    _box(b, x + 710, yy + 20, 150, 44, "ROLLBACK", fill="#e5e7eb", stroke=GREY)
    b.arrow([(x + 112, yy + 42), (x + 168, yy + 42)], color=NAVY)
    b.arrow([(x + 322, yy + 42), (x + 388, yy + 42)], color=RED)
    b.text(x + 330, yy + 50, "error", 13, RED)
    b.arrow([(x + 642, yy + 42), (x + 708, yy + 42)], color=GREY)
    b.text(x + 646, yy - 4, "COMMIT\n= ROLLBACK", 12, RED)
    b.arrow([(x + 510, yy + 76), (x + 510, yy + 110), (x + 245, yy + 110), (x + 245, yy + 66)],
            color=AMBER, dashed=True)
    b.text(x + 270, yy + 116, "ROLLBACK TO SAVEPOINT s: back to OK, the transaction goes on", 13, AMBER)
    return yy + 150 - y


# --------------------------------------------------------------------------- 4.2
def isolation(b, x, y, w):
    yy = y + title(b, x, y, "WHEN IS THE SNAPSHOT TAKEN?")
    cols = [("BEGIN", 190), ("SELECT 1", 350), ("SELECT 2", 510), ("UPDATE", 670), ("COMMIT", 830)]
    for lab, cx in cols:
        b.text(x + cx - tw(lab, 13) / 2, yy, lab, 13, BODY)
    b.text(x + 600, yy - 30, "S = a snapshot is taken here", 13, INK)
    levels = [("READ COMMITTED", [350, 510, 670], BLUE, ""),
              ("REPEATABLE READ", [350], PURPLE, "changed row -> 40001"),
              ("SERIALIZABLE", [350], RED, "+ read tracking (SIRead), may cancel -> 40001")]
    for i, (lab, snaps, col, extra) in enumerate(levels):
        ly = yy + 40 + i * 70
        b.text(x, ly - 8, lab, 14, col)
        b.line([(x + 190, ly), (x + 830, ly)], color=GREY, sw=2)
        for cx in snaps:
            b.rect(x + cx - 16, ly - 12, 32, 24, fill=col, stroke=col, sw=1)
            b.text(x + cx - 5, ly - 9, "S", 14, "#ffffff")
        if i == 0:
            b.text(x + 250, ly + 16, "a new snapshot per statement; waits for a changed row, then re-reads it", 12, col)
        else:
            b.text(x + 250, ly + 16, "one snapshot from the FIRST query (not BEGIN); " + extra, 12, col)
    yy += 40 + 3 * 70 + 10

    yy += title(b, x, yy, "WHAT CAN STILL HAPPEN? (in Postgres)")
    rows = ["level              dirty  non-repeat  phantom  read skew  lost upd  write skew",
            "READ UNCOMMITTED*  no     yes         yes      yes        yes       yes",
            "READ COMMITTED     no     yes         yes      yes        yes       yes",
            "REPEATABLE READ    no     no          no       no         40001     yes",
            "SERIALIZABLE       no     no          no       no         40001     40001"]
    _, h = mini_table(b, x, yy, "(* = runs as READ COMMITTED; default = READ COMMITTED)", rows, size=14,
                      hl=[2])
    return yy + h + 10 - y


# --------------------------------------------------------------------------- 4.3
def anomalies(b, x, y, w):
    yy = y + title(b, x, y, "THE VILLAIN GALLERY (lab results)")
    cards = [
        ("LOST UPDATE", "A reads 100    B reads 100\napp: 100-30    app: 100-50\nA writes 70    B writes 50 (waits)\nA COMMIT       B COMMIT",
         "balance 50, should be 20", "RR (40001), FOR UPDATE,\nor balance = balance - 50"),
        ("READ SKEW", "report reads alice: 100\n  transfer 50 alice -> bob COMMITs\nreport reads bob: 150",
         "total 250, really 200", "REPEATABLE READ,\nor one SELECT sum(...)"),
        ("WRITE SKEW", "A: 2 on call -> alice leaves\nB: 2 on call -> bob leaves\nboth COMMIT (different rows)",
         "0 doctors on call", "SERIALIZABLE (40001),\nor lock a shared row"),
        ("DOUBLE BOOKING", "A: room 4 free? yes -> INSERT\nB: room 4 free? yes -> INSERT\nboth COMMIT (no row to lock)",
         "2 bookings, 1 room", "UNIQUE (room, slot): 23505\nEXCLUDE (ranges): 23P01\nor INSERT ... ON CONFLICT"),
    ]
    cw_, ch_ = (w - 40) / 2, 250
    for i, (name, story, bad, fix) in enumerate(cards):
        cx = x + (i % 2) * (cw_ + 20)
        cy = yy + (i // 2) * (ch_ + 20)
        b.rect(cx, cy, cw_, ch_, fill="#ffffff", stroke=RED, sw=2)
        b.rect(cx, cy, cw_, 34, fill=RED, stroke=RED, sw=1, rounded=False)
        b.text(cx + 12, cy + 7, "VILLAIN: " + name, 16, "#ffffff")
        b.text(cx + 12, cy + 46, story, 13, INK)
        b.text(cx + 12, cy + 124, "result: " + bad, 14, RED)
        b.rect(cx + 8, cy + 150, cw_ - 16, 90, fill=PALE_GREEN, stroke=GREEN, sw=1)
        b.text(cx + 18, cy + 158, "stopped by:\n" + fix, 13, GREEN)
    return yy + 2 * (ch_ + 20) - y


# --------------------------------------------------------------------------- 4.4
def two_pl(b, x, y, w):
    yy = y + title(b, x, y, "2PL: LOCKS ONLY GROW, THEN ONLY SHRINK")
    ox, oy, gw, gh = x + 40, yy + 190, 560, 160
    b.arrow([(ox, oy), (ox, oy - gh - 10)], color=BODY)
    b.arrow([(ox, oy), (ox + gw + 20, oy)], color=BODY)
    b.text(ox - 36, oy - gh - 34, "locks held", 12, BODY)
    b.text(ox + gw - 10, oy + 8, "time", 12, BODY)
    steps = [(ox, oy), (ox + 60, oy), (ox + 60, oy - 40), (ox + 140, oy - 40), (ox + 140, oy - 90),
             (ox + 230, oy - 90), (ox + 230, oy - 140)]
    b.line(steps + [(ox + 300, oy - 140)], color=NAVY, sw=3)
    b.dot(ox + 300, oy - 140, 7, color=RED)
    b.text(ox + 200, oy - 172, "lock point = the last lock taken", 13, RED)
    b.line([(ox + 300, oy - 140), (ox + 360, oy - 140), (ox + 360, oy - 90), (ox + 420, oy - 90),
            (ox + 420, oy)], color=AMBER, sw=2, dashed=True)
    b.line([(ox + 300, oy - 140), (ox + 520, oy - 140), (ox + 520, oy)], color=GREEN, sw=3)
    b.text(ox + 470, oy + 8, "COMMIT", 12, GREEN)
    b.text(ox + gw + 30, oy - 150, "strict / rigorous:\nhold until COMMIT,\nthen drop all at once.\nPostgres: every lock\nit takes. Reads: none.",
           13, GREEN)
    b.text(ox + gw + 30, oy - 40, "basic (dashed):\nreleases before COMMIT\n-> cascading aborts", 13, AMBER)
    yy = oy + 40

    yy += title(b, x, yy, "THE LOCK QUEUE ON TABLE bank (lab)")
    _box(b, x, yy + 10, 250, 80, "1. A: idle in transaction\nholds ACCESS SHARE\n(granted)", fill=PALE_GREEN,
         stroke=GREEN)
    _box(b, x + 320, yy + 10, 260, 80, "2. B: ALTER TABLE ADD COLUMN\nwants ACCESS EXCLUSIVE\n(waits for A)",
         fill=PALE_RED, stroke=RED)
    _box(b, x + 650, yy + 10, 250, 80, "3. C: SELECT count(*)\nwants ACCESS SHARE\n(waits for B!)",
         fill=PALE_AMBER, stroke=AMBER)
    b.arrow([(x + 318, yy + 50), (x + 252, yy + 50)], color=RED)
    b.arrow([(x + 648, yy + 50), (x + 582, yy + 50)], color=AMBER)
    b.text(x, yy + 104, "C's lock does not conflict with A's, but it queues behind B's request (first in,\n"
                        "first out). Every new query on the table now waits.", 13, INK)
    b.text(x, yy + 150, "fix: SET lock_timeout = '2s' before DDL -> B fails after 2 s (55P03), C runs; retry B.",
           14, GREEN)
    return yy + 190 - y


# --------------------------------------------------------------------------- 4.5
def deadlock(b, x, y, w):
    yy = y + title(b, x, y, "THE WAIT-FOR GRAPH HAS A CYCLE")
    ax, bx_, cy = x + 60, x + 460, yy + 110
    for cx, lab in [(ax, "A"), (bx_, "B")]:
        b.ellipse(cx, cy - 45, 90, 90, fill="#ffffff", stroke=NAVY, sw=3)
        b.text(cx + 36, cy - 14, lab, 24, NAVY)
    b.arrow([(ax + 90, cy - 22), (bx_, cy - 22)], color=RED, sw=3)
    b.text(ax + 120, cy - 64, "A holds row 1, waits for row 2 (B's)", 13, RED)
    b.arrow([(bx_, cy + 22), (ax + 90, cy + 22)], color=RED, sw=3)
    b.text(ax + 120, cy + 34, "B holds row 2, waits for row 1 (A's)", 13, RED)
    b.text(x + 600, yy + 40, "after deadlock_timeout (1 s)\nthe waiter searches the graph:\ncycle -> it aborts ITSELF\n"
                             "-> 40P01 deadlock detected\n\nlab: B checked first and lost;\nA's UPDATE waited 0.7 s",
           13, INK)
    yy += 230

    yy += title(b, x, yy, "FIX: EVERYONE LOCKS IN THE SAME ORDER")
    b.text(x, yy + 6, "A: lock 1 -> lock 2 -> COMMIT", 14, GREEN)
    b.text(x, yy + 32, "B: lock 1 (waits for A) ........ -> lock 2 -> COMMIT", 14, GREEN)
    b.text(x, yy + 62, "SELECT id FROM bank WHERE id IN (2, 1) ORDER BY id FOR UPDATE;  -- no cycle possible",
           13, NAVY)
    yy += 110

    yy += title(b, x, yy, "FOUR COFFMAN CONDITIONS: break one, no deadlock")
    pillars = [("mutual\nexclusion", "cannot break:\nwrites need it.\nMVCC reads: no lock"),
               ("hold and\nwait", "NOWAIT, SKIP LOCKED,\npg_try_advisory_lock:\nnever wait"),
               ("no\npreemption", "not prevention:\nPostgres aborts one\nAFTER the cycle"),
               ("circular\nwait", "one global lock\norder: ORDER BY id\nFOR UPDATE")]
    pw = (w - 60) / 4
    for i, (cond, brk) in enumerate(pillars):
        px = x + i * (pw + 15)
        _box(b, px, yy, pw, 50, cond, fill=PALE_BLUE, stroke=BLUE, size=14)
        _box(b, px, yy + 56, pw, 76, brk, fill="#ffffff", stroke=GREEN if i > 0 else GREY, size=12)
    return yy + 140 - y


# --------------------------------------------------------------------------- 4.6
def skip_locked(b, x, y, w):
    yy = y + title(b, x, y, "A JOB QUEUE WITH FOR UPDATE SKIP LOCKED")
    jx = x + 330
    for i in range(6):
        jy = yy + 10 + i * 44
        locked = i < 3
        _box(b, jx, jy, 230, 38, f"job {i + 1}  queued" + (f"  LOCKED by {'ABC'[i]}" if locked else ""),
             fill=PALE_AMBER if locked else "#ffffff", stroke=AMBER if locked else GREY, size=13)
    for i, wk in enumerate(["worker A", "worker B", "worker C"]):
        wy = yy + 10 + i * 44
        _box(b, x, wy, 150, 38, wk, fill=PALE_BLUE, stroke=BLUE, size=13)
    job_y = lambda k: yy + 10 + k * 44 + 19
    b.arrow([(x + 152, job_y(0)), (jx - 2, job_y(0))], color=GREEN)
    # B: touches job 1 (locked), bounces, takes job 2
    b.arrow([(x + 152, job_y(1)), (jx - 40, job_y(0) + 6), (jx - 40, job_y(1)), (jx - 2, job_y(1))],
            color=GREEN, dashed=True)
    # C: touches job 1 and 2, bounces, takes job 3
    b.arrow([(x + 152, job_y(2)), (jx - 70, job_y(0) + 12), (jx - 70, job_y(2)), (jx - 2, job_y(2))],
            color=GREEN, dashed=True)
    b.text(x, yy + 150, "B skips 1. C skips 1 and 2.", 12, GREEN)
    b.text(x + 590, yy + 10, "with SKIP LOCKED:\neach worker takes the next\nFREE job. Nobody waits\n"
                             "for a locked job.\n\nwithout it: B and C queue\nbehind job 1 -> a queue\n"
                             "with ONE worker.", 13, INK)
    yy += 300

    yy += title(b, x, yy, "ROW-LOCK CONFLICTS (X = must wait)")
    names = ["KEY SHARE", "SHARE", "NO KEY UPD", "UPDATE"]
    conf = [[0, 0, 0, 1], [0, 0, 1, 1], [0, 1, 1, 1], [1, 1, 1, 1]]
    cx0, cy0, cwid, chig = x + 190, yy + 30, 120, 36
    for j, n in enumerate(names):
        b.text(cx0 + j * cwid + 10, cy0 - 24, n, 13, NAVY)
    notes = ["<- FK check", "", "<- UPDATE (non-key)", "<- DELETE, key UPDATE"]
    for i, n in enumerate(names):
        ry = cy0 + i * chig
        b.text(x, ry + 8, "FOR " + n, 13, NAVY)
        for j in range(4):
            c = conf[i][j]
            b.rect(cx0 + j * cwid, ry, cwid - 4, chig - 4, fill=PALE_RED if c else PALE_GREEN,
                   stroke=RED if c else GREEN, sw=1, rounded=False)
            if c:
                b.text(cx0 + j * cwid + cwid / 2 - 8, ry + 6, "X", 15, RED)
        if notes[i]:
            b.text(cx0 + 4 * cwid + 10, ry + 8, notes[i], 12, BODY)
    b.text(x, cy0 + 4 * chig + 10, "FK check (KEY SHARE) vs non-key UPDATE (NO KEY UPDATE): no X -> no waiting.",
           13, GREEN)
    return cy0 + 4 * chig + 40 - y


# --------------------------------------------------------------------------- 4.7
def advisory(b, x, y, w):
    yy = y + title(b, x, y, "02:00:00 - THREE SERVERS, ONE JOB")
    _box(b, x + 330, yy + 60, 250, 60, "pg_try_advisory_xact_lock(9001)", fill=PALE_BLUE, stroke=BLUE, size=13)
    for i, (srv, res, col) in enumerate([("server-1", "true -> runs the job", GREEN),
                                         ("server-2", "false -> skips", GREY),
                                         ("server-3", "false -> skips", GREY)]):
        sy = yy + 10 + i * 58
        _box(b, x, sy, 140, 44, srv, fill="#ffffff", stroke=NAVY, size=13)
        b.arrow([(x + 142, sy + 22), (x + 328, yy + 90)], color=NAVY)
        b.text(x + 610, sy + 12, srv + ": " + res, 14, col)
    _box(b, x, yy + 190, 190, 44, "cron script\n(never asks)", fill=PALE_RED, stroke=RED, size=13)
    b.arrow([(x + 192, yy + 212), (x + 600, yy + 212)], color=RED, sw=2)
    b.text(x + 610, yy + 202, "runs anyway: nothing is enforced", 14, RED)
    b.text(x, yy + 246, "the job must run INSIDE the transaction that holds the lock (autocommit = released at once).",
           13, NAVY)
    yy += 290

    yy += title(b, x, yy, "SESSION vs TRANSACTION SCOPE")
    tx0, tx1 = x + 170, x + 860
    marks = [(0.0, "BEGIN"), (0.2, "lock"), (0.5, "ROLLBACK"), (0.95, "disconnect")]
    for pos, lab in marks:
        mx = tx0 + (tx1 - tx0) * pos
        b.line([(mx, yy + 10), (mx, yy + 120)], color="#e5e7eb", sw=1, dashed=True)
        b.text(mx - tw(lab, 12) / 2, yy, lab, 12, BODY)
    rows = [("_xact_ lock", 0.2, 0.5, GREEN, "ends with the transaction"),
            ("session lock", 0.2, 0.95, RED, "survives ROLLBACK; stacks")]
    for i, (lab, s0, s1, col, cap) in enumerate(rows):
        ry = yy + 34 + i * 44
        b.text(x, ry + 4, lab, 14, col)
        b.rect(tx0 + (tx1 - tx0) * s0, ry, (tx1 - tx0) * (s1 - s0), 24, fill=col, stroke=col, sw=1,
               rounded=False)
        b.text(tx0 + (tx1 - tx0) * s0 + 8, ry + 4, cap, 12, "#ffffff")
    b.text(x, yy + 130, "behind PgBouncer (transaction mode) a session lock leaks to the next client:\n"
                        "use the _xact_ variants there.", 13, INK)
    return yy + 180 - y


# --------------------------------------------------------------------------- 4.8
def opt_pess(b, x, y, w):
    yy = y + title(b, x, y, "TWO WAYS TO SURVIVE THE READ-TO-WRITE GAP")
    half = (w - 30) / 2
    for i, (name, col, lines) in enumerate([
        ("PESSIMISTIC", BLUE, ["A: SELECT ... FOR UPDATE  (locks)", "B: SELECT ... FOR UPDATE  waits",
                               "A: UPDATE; COMMIT", "B: reads the NEW value, writes"]),
        ("OPTIMISTIC", PURPLE, ["A, B: read balance, version 7", "A: UPDATE ... WHERE version = 7",
                                "   -> 1 row, version 8", "B: UPDATE ... WHERE version = 7",
                                "   -> 0 rows -> re-read, retry"])]):
        bx0 = x + i * (half + 30)
        b.rect(bx0, yy, half, 190, fill="#ffffff", stroke=col, sw=2)
        b.text(bx0 + 12, yy + 10, name, 16, col)
        for k, ln in enumerate(lines):
            b.text(bx0 + 12, yy + 44 + k * 26, ln, 13, RED if "0 rows" in ln or "waits" in ln else INK)
    yy += 220

    yy += title(b, x, yy, "LAB BENCHMARK: 16 clients, ONE row, 5 s, 1 ms think time (writes/s)")
    bars = [("pessimistic", 477, BLUE, "477"), ("  no think time", 9810, BLUE, "9,810 (same FOR UPDATE)"),
            ("optimistic RR", 547, PURPLE, "547 + 38,010 retries (ERRORs)"),
            ("version column", 570, PURPLE, "570 real writes of 8,715 attempts/s"),
            ("atomic UPDATE", 14452, GREEN, "14,452")]
    scale = (w - 480) / 14452
    for i, (lab, v, col, cap) in enumerate(bars):
        by = yy + 10 + i * 42
        b.text(x, by + 6, lab, 14, INK)
        b.rect(x + 150, by, max(6, v * scale), 28, fill=col, stroke=col, sw=1, rounded=False)
        b.text(x + 160 + max(6, v * scale), by + 6, cap, 14, col)
    yy += 230

    yy += title(b, x, yy, "WHICH ONE? (first rule that fires)")
    rules = [("a human between read and write?", "optimistic (a version column)", PURPLE),
             ("fits in one UPDATE ... WHERE?", "atomic UPDATE", GREEN),
             ("hot row, or costly work to redo?", "pessimistic (FOR UPDATE)", BLUE),
             ("otherwise (most CRUD)", "optimistic", PURPLE)]
    for i, (q, a, col) in enumerate(rules):
        ry = yy + 8 + i * 34
        b.text(x, ry, f"{i + 1}. {q}", 14, INK)
        b.text(x + 440, ry, "-> " + a, 14, col)
    return yy + 8 + 4 * 34 + 10 - y


DIAGRAMS = {
    "acid-properties": acid,
    "isolation-levels": isolation,
    "read-anomalies": anomalies,
    "two-phase-locking": two_pl,
    "deadlocks": deadlock,
    "select-for-update-skip-locked": skip_locked,
    "advisory-locks": advisory,
    "optimistic-vs-pessimistic-locking": opt_pess,
}
