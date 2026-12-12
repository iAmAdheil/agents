"""Mechanism diagrams for Section 5 (Application Patterns). fn(b, x, y, w) -> height."""
from dlib import BLUE, BODY, GREEN, INK, NAVY, PALE_BLUE, PALE_GREEN, PALE_RED, RED, title

AMBER, PURPLE, GREY = "#b45309", "#6d28d9", "#9ca3af"


def _box(b, x, y, w, h, s, fill="#ffffff", stroke=NAVY, size=13, color=None):
    return b.box(x, y, w, h, s, fill=fill, stroke=stroke, size=size, color=color or INK, kind=None)


def n_plus_1(b, x, y, w):
    yy = y + title(b, x, y, "WHERE THE TIME GOES: ROUND TRIPS")
    ax, dx = x, x + w - 190
    # N+1
    b.text(x, yy, "N+1 (lazy loading in a loop)", 15, RED)
    _box(b, ax, yy + 28, 120, 190, "app", fill=PALE_BLUE, stroke=BLUE, size=15)
    _box(b, dx, yy + 28, 170, 190, "database", fill="#f1f5f9", stroke=NAVY, size=15)
    b.arrow([(ax + 122, yy + 44), (dx - 2, yy + 44)], color=NAVY, sw=2)
    b.text(ax + 140, yy + 22, "1: SELECT ... FROM transactions LIMIT 200", 12, NAVY)
    for i in range(14):
        ly = yy + 64 + i * 10
        b.arrow([(ax + 122, ly), (dx - 2, ly)], color=RED, sw=1)
    b.text(ax + 140, yy + 208, "+200: SELECT name FROM merchants WHERE merchant_id = $1", 12, RED)
    b.text(x, yy + 236, "(14 arrows drawn, 200 sent) lab: 201 queries = 13.1 ms on a laptop socket.\nAt ~1 ms per network round trip: 200+ ms.",
           13, RED)
    yy += 295
    # fixed
    b.text(x, yy, "fixed", 15, GREEN)
    _box(b, ax, yy + 28, 120, 110, "app", fill=PALE_BLUE, stroke=BLUE, size=15)
    _box(b, dx, yy + 28, 170, 110, "database", fill="#f1f5f9", stroke=NAVY, size=15)
    b.arrow([(ax + 122, yy + 56), (dx - 2, yy + 56)], color=GREEN, sw=4)
    b.text(ax + 140, yy + 32, "to-ONE: 1 JOIN (select_related)  -> 0.7 ms", 12, GREEN)
    b.arrow([(ax + 122, yy + 100), (dx - 2, yy + 100)], color=GREEN, sw=2)
    b.arrow([(ax + 122, yy + 120), (dx - 2, yy + 120)], color=GREEN, sw=2)
    b.text(ax + 140, yy + 66, "to-MANY (prefetch_related): 2 queries:\n50 customers, then WHERE customer_id = ANY(ids)", 12, GREEN)
    yy += 170

    yy += title(b, x, yy, "WHY NOT JOIN EVERYTHING? ROW EXPLOSION (50 customers)")
    bars = [("transactions alone", 460, BLUE), ("logins alone", 496, BLUE),
            ("JOIN transactions + logins", 4660, RED), ("2 batched queries", 956, GREEN)]
    scale = (w - 380) / 4660
    for i, (lab, v, col) in enumerate(bars):
        by = yy + 8 + i * 38
        b.text(x, by + 6, lab, 13, INK)
        b.rect(x + 250, by, max(6, v * scale), 26, fill=col, stroke=col, sw=1, rounded=False)
        b.text(x + 258 + v * scale, by + 6, f"{v:,} rows", 13, col)
    b.text(x, yy + 166, "a JOIN repeats each customer once per transaction (9.2x), and two to-many JOINs multiply.",
           13, INK)
    yy += 200

    yy += title(b, x, yy, "HOW TO CATCH IT (pg_stat_statements)")
    b.rect(x, yy + 4, w - 20, 56, fill="#0f172a", stroke="#0f172a", sw=1, rounded=False)
    b.text(x + 12, yy + 12, " calls | query", 13, "#94a3b8")
    b.text(x + 12, yy + 32, "   200 | SELECT name FROM merchants WHERE merchant_id = $1", 13, "#fde047")
    b.text(x, yy + 70, "each call is fast, so the slow-query log is empty. Sort by calls, not by time.", 13, NAVY)
    return yy + 100 - y


DIAGRAMS = {"n-plus-1-query-problem": n_plus_1}
