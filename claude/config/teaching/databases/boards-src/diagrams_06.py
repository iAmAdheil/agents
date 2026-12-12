"""Mechanism diagrams for Section 6 (Distributed Databases). fn(b, x, y, w) -> height."""
import math

from dlib import (BLUE, BODY, GREEN, INK, NAVY, PALE_BLUE, PALE_GREEN, PALE_RED, RED,
                  mini_table, title, tw)

AMBER, PURPLE, GREY = "#b45309", "#6d28d9", "#9ca3af"
PALE_AMBER = "#fef3c7"


def _box(b, x, y, w, h, s, fill="#ffffff", stroke=NAVY, size=13, color=None):
    return b.box(x, y, w, h, s, fill=fill, stroke=stroke, size=size, color=color or INK, kind=None)


def _node(b, cx, cy, label, fill="#ffffff", stroke=NAVY, r=34, size=15):
    b.ellipse(cx - r, cy - r, 2 * r, 2 * r, fill=fill, stroke=stroke, sw=2)
    b.text(cx - tw(label, size) / 2, cy - size * 0.62, label, size, stroke)


# --------------------------------------------------------------------------- 6.1
def cap(b, x, y, w):
    yy = y + title(b, x, y, "A PARTITION: WHAT CAN B ANSWER?")
    ax, bx_, cy = x + 150, x + 560, yy + 110
    _node(b, ax, cy, "A  x=2", fill=PALE_BLUE, stroke=BLUE, r=48)
    _node(b, bx_, cy, "B  x=1", fill=PALE_BLUE, stroke=BLUE, r=48)
    mid = (ax + bx_) / 2
    b.line([(mid - 10, cy - 70), (mid + 10, cy - 30), (mid - 10, cy + 10), (mid + 10, cy + 50),
            (mid - 10, cy + 80)], color=RED, sw=4)
    b.text(mid - 60, cy + 90, "network partition", 13, RED)
    b.arrow([(ax - 130, cy - 70), (ax - 40, cy - 30)], color=NAVY)
    b.text(x, cy - 100, "client: write x = 2", 13, NAVY)
    b.arrow([(bx_ + 150, cy - 70), (bx_ + 45, cy - 30)], color=NAVY)
    b.text(bx_ + 70, cy - 100, "client: read x = ?", 13, NAVY)
    _box(b, bx_ - 170, cy + 120, 190, 50, "AP: answer x = 1\n(available, stale)", fill=PALE_AMBER,
         stroke=AMBER)
    _box(b, bx_ + 40, cy + 120, 190, 50, "CP: error / wait\n(consistent)", fill=PALE_GREEN, stroke=GREEN)
    b.arrow([(bx_ - 10, cy + 48), (bx_ - 75, cy + 118)], color=AMBER)
    b.arrow([(bx_ + 10, cy + 48), (bx_ + 135, cy + 118)], color=GREEN)
    yy = cy + 200

    rows = ["CP  etcd, Raft clusters (Postgres + sync standby: CP-like)",
            "AP  Cassandra, DynamoDB reads (default), DNS, caches",
            "Else, no partition (PACELC): latency vs consistency",
            "\"CA\" does not exist: networks DO partition"]
    _, h = mini_table(b, x, yy, "who chooses what", rows, size=14, hl=[2])
    return yy + h + 10 - y


# --------------------------------------------------------------------------- 6.2
def replication(b, x, y, w):
    yy = y + title(b, x, y, "THREE WAYS TO COPY DATA")
    cw = (w - 40) / 3
    # leader-follower
    lx = x
    b.text(lx, yy, "leader-follower", 15, BLUE)
    _node(b, lx + cw / 2, yy + 60, "leader", fill=PALE_BLUE, stroke=BLUE, r=40, size=13)
    for k, fx in enumerate([lx + 40, lx + cw - 40]):
        _node(b, fx, yy + 170, "follower", r=38, size=12)
        b.arrow([(lx + cw / 2 + (-14 if k == 0 else 14), yy + 100), (fx, yy + 132)], color=BLUE)
    b.text(lx + 10, yy + 214, "writes: leader only\nWAL stream -> followers", 12, BLUE)
    # multi-leader
    mx = x + cw + 20
    b.text(mx, yy, "multi-leader", 15, PURPLE)
    _node(b, mx + 50, yy + 110, "L1", fill="#ede9fe", stroke=PURPLE)
    _node(b, mx + cw - 50, yy + 110, "L2", fill="#ede9fe", stroke=PURPLE)
    b.arrow([(mx + 86, yy + 100), (mx + cw - 86, yy + 100)], color=PURPLE, both=True)
    b.text(mx + cw / 2 - 40, yy + 150, "conflict!", 14, RED)
    b.text(mx + 10, yy + 210, "both accept writes\n-> resolve conflicts", 12, PURPLE)
    # leaderless
    qx = x + 2 * (cw + 20)
    b.text(qx, yy, "leaderless (N=5)", 15, GREEN)
    pos = [(qx + cw / 2 + 80 * math.cos(math.radians(-90 + i * 72)),
            yy + 120 + 70 * math.sin(math.radians(-90 + i * 72))) for i in range(5)]
    wset, rset = {0, 1, 2}, {2, 3, 4}
    for i, (px, py) in enumerate(pos):
        both = i in wset and i in rset
        fill = PALE_AMBER if both else (PALE_GREEN if i in wset else PALE_BLUE)
        _node(b, px, py, str(i + 1), fill=fill, stroke=AMBER if both else NAVY, r=20, size=13)
    b.text(qx + 4, yy + 210, "W=3, R=3: 3+3 > 5, so one node\n(amber) is in both sets", 12, GREEN)
    yy += 270

    yy += title(b, x, yy, "WHAT A COMMIT WAITS FOR (synchronous_commit)")
    steps = [("local", "WAL flushed on the primary", BLUE),
             ("on (sync standby)", "+ WAL flushed on the standby: no loss at failover", GREEN),
             ("remote_apply", "+ applied on the standby: reads there see it", PURPLE)]
    for i, (k, v, col) in enumerate(steps):
        sy = yy + 8 + i * 34
        b.rect(x, sy, 40 + i * 60, 24, fill=col, stroke=col, sw=1, rounded=False)
        b.text(x + 200, sy + 4, f"{k}: {v}", 13, col)
    b.text(x + 520, yy + 8, "bar = what COMMIT waits for\n(on one laptop all ~25 ms/200)", 12, BODY)
    b.text(x, yy + 116, "sync standby down -> commits wait forever (lab: statement_timeout did not help).\n"
                        "a cancel = WARNING + INSERT 0 1: committed on the primary ONLY. List 2+: ANY 1 (r1, r2).",
           13, RED)
    yy += 170

    yy += title(b, x, yy, "ASYNC FAILOVER: CONFIRMED, THEN LOST")
    for i, (lab, n, col) in enumerate([("primary", 10, BLUE), ("replica", 8, PURPLE)]):
        ly = yy + 20 + i * 60
        b.text(x, ly + 6, lab, 14, col)
        for k in range(n):
            lost = i == 0 and k >= 8
            b.rect(x + 110 + k * 62, ly, 54, 30, fill=PALE_RED if lost else "#ffffff",
                   stroke=RED if lost else col, sw=2 if lost else 1)
            b.text(x + 118 + k * 62, ly + 7, f"#{k + 1}", 13, RED if lost else col)
    b.text(x + 110 + 10 * 62 + 10, yy + 26, "X crash", 14, RED)
    b.text(x + 110 + 8 * 62 + 10, yy + 86, "<- promoted", 14, PURPLE)
    b.text(x, yy + 130, "#9 and #10 were confirmed to users, then lost at failover (async default).", 13, RED)
    return yy + 160 - y


# --------------------------------------------------------------------------- 6.3
def lag(b, x, y, w):
    yy = y + title(b, x, y, "READ-YOUR-WRITES, 2 s OF REPLAY DELAY (lab)")
    tx0, tx1 = x + 120, x + w - 40
    for i, (lab, col) in enumerate([("primary", BLUE), ("replica", PURPLE)]):
        ly = yy + 40 + i * 110
        b.text(x, ly - 8, lab, 15, col)
        b.line([(tx0, ly), (tx1, ly)], color=GREY, sw=2)
    p_y, r_y = yy + 40, yy + 150
    b.dot(tx0 + 40, p_y, 8, color=BLUE)
    b.text(tx0 + 10, p_y - 30, "UPDATE bio (t0)", 13, BLUE)
    b.arrow([(tx0 + 40, p_y + 8), (tx0 + 80, r_y - 8)], color=GREY, dashed=True)
    b.text(tx0 + 90, p_y + 36, "WAL on replica disk at once\n(0 bytes missing)", 12, GREY)
    b.dot(tx0 + 120, r_y, 8, color=RED)
    b.text(tx0 + 60, r_y + 16, "read at t0+0.1 s: \"old bio\"", 13, RED)
    applied = tx0 + 520
    b.dot(applied, r_y, 8, color=GREEN)
    b.text(applied - 60, r_y + 16, "applied at t0+2 s: \"NEW bio\"", 13, GREEN)
    b.line([(tx0 + 80, r_y - 30), (applied, r_y - 30)], color=AMBER, sw=3)
    b.text(tx0 + 250, r_y - 52, "replay_lag = 2.0 s", 13, AMBER)
    yy += 230

    yy += title(b, x, yy, "FIX: THE LSN SESSION TOKEN")
    b.rect(x, yy + 4, w - 20, 74, fill="#0f172a", stroke="#0f172a", sw=1, rounded=False)
    b.text(x + 12, yy + 12, "after the write, on the primary:  token = pg_current_wal_lsn()   -> 0/93163AC8", 13,
           "#e2e8f0")
    b.text(x + 12, yy + 32, "before the read, on the replica:  pg_last_wal_replay_lsn() >= token ?", 13, "#e2e8f0")
    b.text(x + 12, yy + 52, "take it AFTER COMMIT. no -> wait (lab: 2,009 ms) or read primary. yes -> read", 13, "#fde047")
    yy += 100

    yy += title(b, x, yy, "THREE ANOMALIES, THREE FIXES")
    cards = [("read-your-writes", "\"I saved it, it is\nnot there\"", "read primary after\nwrite / LSN token"),
             ("monotonic reads", "\"it was there,\nnow it is gone\"", "sticky replica /\nLSN token"),
             ("consistent prefix", "\"the answer came\nbefore the question\"", "related writes in\none shard / txn")]
    cw = (w - 40) / 3
    for i, (name, sym, fix) in enumerate(cards):
        cx = x + i * (cw + 20)
        _box(b, cx, yy, cw, 34, name, fill=PALE_RED, stroke=RED, size=14)
        _box(b, cx, yy + 38, cw, 50, sym, fill="#ffffff", stroke=GREY, size=12)
        _box(b, cx, yy + 92, cw, 50, fix, fill=PALE_GREEN, stroke=GREEN, size=12)
    return yy + 150 - y


# --------------------------------------------------------------------------- 6.4
def sharding(b, x, y, w):
    yy = y + title(b, x, y, "RANGE BY MONTH: NEW WRITES HIT ONE PIECE")
    bw = (w - 60) / 14
    for i in range(14):
        hot = i == 12
        b.rect(x + i * bw, yy + 20, bw - 4, 60, fill=PALE_RED if hot else "#f1f5f9",
               stroke=RED if hot else GREY, sw=2 if hot else 1, rounded=False)
    for i in (12, 13):
        b.rect(x + i * bw - 2, yy + 16, bw, 68, fill="transparent", stroke=GREEN, sw=3, rounded=False)
    b.text(x + 11 * bw - 40, yy + 88, "2026-09: all 1,000\nnew rows (hot)", 12, RED)
    b.text(x + 13 * bw - 10, yy + 88, "2026-10\n(empty)", 12, BODY)
    b.text(x, yy + 88, "2025-09 ...", 12, BODY)
    b.text(x, yy + 130, "a 'last 7 days' query reads only the 2 green pieces: Subplans Removed: 12", 13, GREEN)
    yy += 165

    yy += title(b, x, yy, "HASH BY customer_id: EVEN, BUT RANGE QUERIES FAN OUT")
    counts = [238023, 237558, 237856, 236153]
    for i, c in enumerate(counts):
        bx_ = x + 40 + i * 150
        h = c / 238023 * 90
        b.rect(bx_, yy + 110 - h, 100, h, fill=PALE_BLUE, stroke=BLUE, sw=1, rounded=False)
        b.text(bx_ + 4, yy + 116, f"c_{i}: {c // 1000}k", 12, BLUE)
    b.arrow([(x + 632, yy + 12), (x + 40 + 2 * 150 + 90, yy + 30)], color=GREEN)
    b.text(x + 640, yy + 4, "customer_id = 42\n-> ONE partition", 12, GREEN)
    b.text(x + 640, yy + 60, "created_at >= ...\n-> ALL 4", 12, RED)
    yy += 150

    yy += title(b, x, yy, "HASH BY merchant_id: A CELEBRITY KEY")
    pcts = [("mr_0 (merchant 1)", 30.3, RED), ("mr_2", 24.3, BLUE), ("mr_1", 24.1, BLUE), ("mr_3", 21.2, BLUE)]
    scale = (w - 380) / 30.3
    for i, (lab, v, col) in enumerate(pcts):
        by = yy + 6 + i * 34
        b.text(x, by + 4, lab, 13, col)
        b.rect(x + 190, by, v * scale, 24, fill=col, stroke=col, sw=1, rounded=False)
        b.text(x + 198 + v * scale, by + 4, f"{v}%", 13, col)
    mx = x + 190 + 22.4 * scale
    b.line([(mx, yy + 2), (mx, yy + 32)], color=INK, sw=2, dashed=True)
    b.text(mx + 6, yy - 16, "22.4% without merchant 1", 12, INK)
    b.text(x, yy + 146, "merchant 1 alone = 7.9% of all rows: hashing spreads keys, not traffic.", 13, RED)
    return yy + 176 - y


# --------------------------------------------------------------------------- 6.5
def ring(b, x, y, w):
    yy = y + title(b, x, y, "THE RING (1 point per node, lab shares)")
    cx, cy, r = x + 200, yy + 190, 150
    b.ellipse(cx - r, cy - r, 2 * r, 2 * r, fill="#ffffff", stroke=GREY, sw=2)
    # arcs sized like the lab shares: node-1 29.5, node-2 59.0, node-3 3.3, node-4 8.1
    shares = [("node-1", 29.5, BLUE), ("node-2", 59.0, RED), ("node-3", 3.3, GREEN), ("node-4", 8.1, PURPLE)]
    ang = -90.0
    for name, pct, col in shares:
        end = ang + pct * 3.6
        pts = [(cx + (r + 8) * math.cos(math.radians(a)), cy + (r + 8) * math.sin(math.radians(a)))
               for a in [ang + k * (end - ang) / 16 for k in range(17)]]
        b.line(pts, color=col, sw=6)
        px, py = cx + r * math.cos(math.radians(end)), cy + r * math.sin(math.radians(end))
        b.dot(px, py, 9, color=col)
        mid_a = (ang + end) / 2
        rr = r + {"node-1": 45, "node-2": 45, "node-3": 95, "node-4": 40}[name]
        lx, ly = cx + rr * math.cos(math.radians(mid_a)), cy + rr * math.sin(math.radians(mid_a))
        b.text(lx - 40, ly - 8, f"{name} {pct}%", 12, col)
        ang = end
    b.text(cx - 80, cy - 10, "a key walks\nclockwise to\nthe next node", 13, BODY)
    # node-5 lands inside node-2's arc (drawn at the lab's proportion: it takes 50.7 of node-2's 59%)
    a5 = math.radians(-90 + (29.5 + 50.7) * 3.6)
    b.dot(cx + r * math.cos(a5), cy + r * math.sin(a5), 10, color=INK)
    b.text(cx + r * math.cos(a5) + 16, cy + r * math.sin(a5) - 8, "node-5 joins here", 12, INK)
    b.arrow([(cx + r + 30, cy - 40), (cx + r + 30, cy + 10)], color=GREY, sw=2)
    b.text(cx + r + 36, cy - 30, "clockwise", 11, GREY)
    b.text(x + 430, yy + 40, "Each node owns the arc BEFORE its\npoint. 4 random points = random arcs:\n"
                             "node-2 owns 59%, node-3 3.3%.\n\nnode-5 landed inside node-2's arc\n"
                             "and took 50.7% of ALL keys,\nall from node-2.\n\n100 virtual nodes per node:\n"
                             "shares 21-28%, and node-5 took\n15.7% from all four.", 13, INK)
    yy += 400

    yy += title(b, x, yy, "KEYS MOVED WHEN NODE 5 JOINS (100,000 keys)")
    bars = [("hash % N", 80.2, RED), ("ring, 1 point", 50.7, AMBER), ("ring, 100 vnodes", 15.7, GREEN)]
    scale = (w - 360) / 80.2
    for i, (lab, v, col) in enumerate(bars):
        by = yy + 6 + i * 36
        b.text(x, by + 5, lab, 13, col)
        b.rect(x + 190, by, v * scale, 26, fill=col, stroke=col, sw=1, rounded=False)
        b.text(x + 198 + v * scale, by + 5, f"{v}%", 13, col)
    fx = x + 190 + 20 * scale
    b.line([(fx, yy), (fx, yy + 110)], color=INK, sw=2, dashed=True)
    b.text(fx + 6, yy + 112, "fair share, 1 of 5 = 20%", 12, INK)
    return yy + 150 - y


# --------------------------------------------------------------------------- 6.6
def consensus(b, x, y, w):
    yy = y + title(b, x, y, "5 NODES, SPLIT 3 | 2")
    maj = [(x + 80, yy + 70), (x + 200, yy + 40), (x + 200, yy + 150)]
    mino = [(x + 560, yy + 60), (x + 660, yy + 140)]
    for i, (px, py) in enumerate(maj):
        _node(b, px, py, "leader" if i == 1 else "follower", fill=PALE_GREEN if i == 1 else "#ffffff",
              stroke=GREEN, r=40, size=12)
    for px, py in mino:
        _node(b, px, py, "candidate", fill="#f1f5f9", stroke=GREY, r=42, size=11)
    b.line([(x + 400, yy + 10), (x + 420, yy + 60), (x + 400, yy + 110), (x + 420, yy + 170)], color=RED, sw=4)
    b.text(x + 20, yy + 200, "3 of 5 = majority: leader (term 5),\nwrites committed", 13, GREEN)
    b.text(x + 520, yy + 200, "2 of 5: candidates forever,\nno leader, no writes (CP)", 13, GREY)
    yy += 260

    yy += title(b, x, yy, "WHY TWO MAJORITIES ALWAYS SHARE A NODE")
    for i in range(5):
        _box(b, x + 40 + i * 110, yy + 40, 80, 40, f"n{i + 1}", fill=PALE_AMBER if i == 2 else "#ffffff",
             stroke=AMBER if i == 2 else NAVY, size=14)
    b.line([(x + 40, yy + 30), (x + 40, yy + 20), (x + 340, yy + 20), (x + 340, yy + 30)], color=BLUE, sw=2)
    b.text(x + 140, yy - 2, "majority A: n1 n2 n3", 12, BLUE)
    b.line([(x + 260, yy + 90), (x + 260, yy + 100), (x + 560, yy + 100), (x + 560, yy + 90)], color=PURPLE, sw=2)
    b.text(x + 340, yy + 104, "majority B: n3 n4 n5", 12, PURPLE)
    b.text(x + 600, yy + 40, "3 + 3 = 6 > 5: n3 is in both.\nIt votes once per term, so\nA and B cannot both elect.",
           13, AMBER)
    yy += 140

    yy += title(b, x, yy, "RAFT ROLES")
    roles = [("follower", x, BLUE), ("candidate", x + 300, AMBER), ("leader", x + 600, GREEN)]
    for name, rx, col in roles:
        _box(b, rx, yy + 10, 170, 44, name, fill="#ffffff", stroke=col, size=15, color=col)
    b.arrow([(x + 172, yy + 26), (x + 298, yy + 26)], color=AMBER)
    b.text(x + 176, yy - 8, "no heartbeat\n(random timeout)", 11, AMBER)
    b.arrow([(x + 472, yy + 26), (x + 598, yy + 26)], color=GREEN)
    b.text(x + 480, yy + 2, "majority votes", 11, GREEN)
    b.arrow([(x + 685, yy + 56), (x + 685, yy + 90), (x + 85, yy + 90), (x + 85, yy + 56)], color=BODY)
    b.text(x + 250, yy + 96, "sees a higher term -> steps down", 11, BODY)
    yy += 130

    yy += title(b, x, yy, "COMMITTED = STORED ON A MAJORITY")
    for i in range(5):
        has = i < 3
        _box(b, x + i * 130, yy + 10, 110, 40, f"node {i + 1}: " + ("#7" if has else "-"),
             fill=PALE_GREEN if has else "#ffffff", stroke=GREEN if has else GREY, size=13)
    b.text(x, yy + 60, "entry #7 (this term) is on 3 of 5 -> committed, applied, confirmed to the client.\n"
                       "a new leader must have an up-to-date log, so #7 can never be lost.", 13, INK)
    return yy + 110 - y


DIAGRAMS = {
    "cap-theorem": cap,
    "replication": replication,
    "replication-lag": lag,
    "sharding": sharding,
    "consistent-hashing": ring,
    "consensus-algorithms": consensus,
}
