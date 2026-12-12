import random, sys
from zc_lib import Board
import s_a
random.seed(7)
OUT = sys.argv[1] if len(sys.argv) > 1 else "zoom.excalidraw"
FW, GAP, FULL = 2000, 120, 4120
b = Board()
y = 0
s_a.header(b, 0, y, FULL, 540); y += 540 + GAP
s_a.system_map(b, 0, y, FW, 1150); s_a.auth(b, FW + GAP, y, FW, 1150); y += 1150 + GAP
try:
    import s_b
    s_b.build(b, y, FW, GAP, FULL)
except ImportError:
    pass
b.save(OUT)
print("elements", len(b.elements))
