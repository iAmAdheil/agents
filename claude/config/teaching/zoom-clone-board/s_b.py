"""3 Join to room (hero), 4 Backend inside, 5 Realtime protocol. Then calls s_c."""
from zc_lib import *  # noqa: F403


def msg(b, y, x1, x2, label, color=NAVY, dashed=False, size=15, sw=2, both=False, below=False):
    arrow(b, [(x1, y), (x2, y)], color, sw=sw, dashed=dashed, both=both)
    lx = min(x1, x2) + 16
    ly = y + 6 if below else y - th(label, size) - 6
    b.text(lx, ly, label, size, color)


def join_flow(b, X, Y, W, H):
    start_frame(b, "f3")
    heading(b, X + 60, Y + 40, 3, "Join to room: one person's full journey",
            "The REST join hands out a ticket. The WebSocket spends it. You are 'in the room' only while a socket is open.")
    L1, L2, L3, L4 = X + 300, X + 1000, X + 1800, X + 2560
    top, bot = Y + 180, Y + 1440
    actors = [(L1, "Browser (you)", KIND_USER), (L2, "FastAPI REST", KIND_BE),
              (L3, "FastAPI WebSocket\n+ room_manager", KIND_BE), (L4, "Others in the room", KIND_USER)]
    for x, s, kind in actors:
        box(b, x - 150, top, 300, 70, s, kind, 18)
        b.line([(x, top + 70), (x, bot)], color=MUTED, sw=2, dashed=True)

    msg(b, Y + 300, L1, L2, "1  GET /api/meetings/{code}   (public lookup, 404 if unknown)", ORANGE)
    msg(b, Y + 340, L2, L1, "{title, host_name, status, access, requires_passcode}", NAVY, dashed=True, below=True)
    box(b, L1 - 200, Y + 400, 400, 60, "2  Pre-join: camera + mic preview\n(getUserMedia, reused in the room)",
        KIND_FE, 15)
    msg(b, Y + 510, L1, L2, "3  POST /join {display_name, passcode?, rejoin_token?}", ORANGE, sw=3)

    # checks at REST
    cx, cy = L2 + 30, Y + 540
    b.text(cx, cy, "join_meeting(): checks in this order", 16, AMBER)
    rows = [
        ("meeting ended?  → 410 meeting_ended", KIND_CHECK),
        ("verified_only and no session?  → 403 guests_not_allowed", KIND_CHECK),
        ("removed before?  → 403 removed_from_meeting", KIND_CHECK),
        ("passcode wrong?  → 403 bad_passcode  (10 wrong / 5 min → 429)", KIND_CHECK),
        ("reuse the row (rejoin token, or your open row) or INSERT one.\nHost joins → status=live, started_at=now", KIND_DB),
        ("pending_joins.add(pid): 60 s grace, not yet 'in the room'", KIND_MEM),
    ]
    yy = cy + 30
    for s, kind in rows:
        h = th(s, 15) + 16
        box(b, cx, yy, 700, h, s, kind, 15)
        yy += h + 8
    msg(b, Y + 920, L2, L1, "4  200 {participant, ws_ticket, rejoin_token, meeting}", NAVY, dashed=True, sw=3,
        below=True)
    b.text(L1 - 250, Y + 965, "rejoin_token → sessionStorage", 15, ORANGE)
    msg(b, Y + 1030, L1, L3, "5  open  WSS /ws/meetings/{code}?ticket=<ws_ticket>", ORANGE, sw=3)

    # ws steps
    wx, wy = L3 + 30, Y + 1050
    steps = ["accept(), then check Origin == FRONTEND_ORIGIN",
             "take_seat(): verify JWT, claim jti  (used → close 4401)",
             "room_manager.connect(): max 3 sockets per person",
             "enter_room(): pending → connected, read the snapshot"]
    for i, s in enumerate(steps):
        box(b, wx, wy + i * 52, 640, 44, s, KIND_BE if i != 2 else KIND_MEM, 15,
            color="#ffffff" if i != 2 else None)
    msg(b, Y + 1280, L3, L1, "6  snapshot {participants, connected_ids, chat_history}  (always first)", NAVY, sw=3)
    msg(b, Y + 1280, L3, L4, "7  participant_joined (first socket only)", NAVY, below=True)
    msg(b, Y + 1350, L1, L3, "8  set_muted · set_video_off · signal · chat", ORANGE, both=True)
    msg(b, Y + 1350, L3, L4, "participant_updated · signal · chat", NAVY, below=True)
    msg(b, Y + 1420, L1, L3, "9  leave → close 1000.  Last socket gone → left_at=now", ORANGE)
    msg(b, Y + 1420, L3, L4, "participant_left", NAVY, below=True)

    # evidence column
    ex = X + 2860
    code(b, ex, Y + 180, """
// POST /api/meetings/4398418723/join  → 200
{
  "participant": {"id": 42, "display_name": "Asha",
                  "role": "attendee", "is_muted": false},
  "ws_ticket": "eyJhbGciOiJIUzI1NiJ9…",   // 60 s, once
  "rejoin_token": "eyJhbGciOi…",          // 12 h
  "meeting": {"meeting_code": "4398418723",
              "passcode": null, "host": {"id": 7, "name": "…"}}
}
// a guest never gets the passcode or the host email (BUG-04)
""", size=15)
    code(b, ex, Y + 500, """
// first message on the socket
{"type": "snapshot",
 "participants": [{"id": 7, …}, {"id": 42, …}],
 "connected_ids": [7, 42],     // sorted, includes you
 "chat_history": [ …last 100 you may see ]}
""", size=15)
    rx, ry = ex, Y + 700
    b.rect(rx, ry, 1180, 200, kind=KIND_MEM)
    b.text(rx + 20, ry + 16, "Background reaper: an asyncio task, every 15 s (cleans up after 3 and 9)", 19, RED)
    b.text(rx + 20, ry + 56,
           "• A row with no socket that is not pending → left_at. So a guest who\n"
           "  closes the pre-join tab leaves after 60 to 75 s. No event is sent.\n"
           "• A live meeting with nobody for 10 min, or live for 24 h → ended.\n"
           "  Open sockets get meeting_ended and close with 4410.\n"
           "• Started in the FastAPI lifespan. Cancelled at shutdown.", 16, INK)
    b.text(ex, Y + 990, "Why presence starts at step 5, not step 3 (BUG-01)", 19, BLUE)
    b.text(ex, Y + 1024,
           "Before: the REST join put you in the room at once. A guest who\n"
           "closed the tab before the socket opened stayed as a ghost forever.\n"
           "Now: participant_joined goes out when your first socket opens, and\n"
           "the WebRTC offers only start after that. No ghosts, no bad_target.", 16, INK)
    b.text(ex, Y + 1150, "Reconnect = steps 3 to 6 again", 19, BLUE)
    b.text(ex, Y + 1184,
           "Socket drops → wait 1, 2, 4, 8, 16 s → POST /join with rejoin_token\n"
           "→ same participant row, new ticket → new socket → new snapshot.", 16, INK)
    hy = Y + 1260
    b.text(ex, hy, "Host controls are REST, then a broadcast on the socket", 19, BLUE)
    b.text(ex, hy + 34,
           "host clicks Remove → POST /api/meetings/{code}/participants/{pid}/remove\n"
           "→ require_controller(): host or co_host, else 403 → row.removed = true\n"
           "→ that person: you_were_removed, then close 4403 · others: participant_left\n"
           "Same shape: /mute → participant_updated · /mute-all → mute_all ·\n"
           "/end → status=ended, meeting_ended to all, close 4410, chat cleared.", 16, INK)
    end_frame(b, "f3", "3 Join to room", X, Y, W, H)


def backend_inside(b, X, Y, W, H):
    start_frame(b, "f4")
    heading(b, X + 60, Y + 40, 4, "Backend inside: layers and concurrency",
            "Routers stay thin, services hold the rules. Sync DB work runs in threads. Sockets live on the event loop.")
    lx, ly, lw = X + 80, Y + 190, 860
    layers = [
        ("Middleware, outer → inner: SessionMiddleware (oauth_state)\n→ CORS (FRONTEND_ORIGIN only) → BodySizeLimit (64 KB → 413)", "secondary"),
        ("Routers: auth · meetings · participants · ws\nparse input → call one service → return a schema", KIND_BE),
        ("Services: meeting · participant · room · auth · presence\nall business rules + permission checks live here", KIND_BE),
        ("Pydantic v2 schemas (in / out) · SQLAlchemy 2.0 models\nAlembic migrations 0001_initial, 0002_indexes", "tertiary"),
        ("SQLite: NullPool · WAL · busy_timeout 5000 ms · foreign_keys=ON", KIND_DB),
    ]
    yy = ly
    for i, (s, kind) in enumerate(layers):
        h = th(s, 16) + 28
        box(b, lx, yy, lw, h, s, kind, 16, color="#ffffff" if kind == KIND_BE else None)
        if i < len(layers) - 1:
            arrow(b, [(lx + lw / 2, yy + h), (lx + lw / 2, yy + h + 30)], NAVY)
        yy += h + 30
    b.text(lx, yy, "Errors: AppError(status, code) → {\"detail\": \"…\", \"code\": \"…\"}.\n"
                   "A DB lock timeout → 503 server_busy + Retry-After: 2.", 15, BODY)

    # socket concurrency
    sx = X + 1020
    b.text(sx, ly - 10, "One socket = two tasks + one queue", 20, SUB)
    box(b, sx, ly + 40, 220, 80, "Browser\nsocket", KIND_USER, 16)
    rx = sx + 300
    box(b, rx, ly + 30, 600, 60, "reader task: _read_loop()\nvalidate JSON (Pydantic union) → else bad_event", KIND_BE, 15)
    box(b, rx, ly + 130, 600, 60, "writer task: _write_loop()\nqueue.get() → send_json(); a Close item closes", KIND_BE, 15)
    box(b, rx, ly + 250, 600, 50, "asyncio.Queue, one per connection", KIND_MEM, 15)
    box(b, rx, ly + 360, 600, 70, "room_service in a worker thread\nown CapacityLimiter: 20 threads (ws_db_threads)", "tertiary", 15)
    arrow(b, [(sx + 220, ly + 60), (rx, ly + 60)], ORANGE)
    arrow(b, [(rx, ly + 160), (sx + 220, ly + 100)], NAVY)
    arrow(b, [(rx + 300, ly + 250), (rx + 300, ly + 190)], NAVY)
    arrow(b, [(rx + 600, ly + 60), (rx + 640, ly + 60), (rx + 640, ly + 395), (rx + 600, ly + 395)], NAVY,
          label="_with_db()", at=(rx + 560, ly + 440), size=14)
    arrow(b, [(rx + 150, ly + 360), (rx + 150, ly + 300)], NAVY)
    b.text(sx, ly + 300, "broadcast() →\nconn.push() →\nloop.call_soon_\nthreadsafe()", 14, NAVY)
    b.text(sx, ly + 480,
           "Why a queue? Many threads may send to one socket. One writer per socket\n"
           "keeps the event order and never writes to a socket from two places.\n"
           "asyncio.Queue is not thread-safe, so a worker thread asks the event loop\n"
           "to do the put: loop.call_soon_threadsafe(queue.put_nowait, event).\n"
           "Why sync SQLAlchemy in threads? The code stays simple, and SQLite has\n"
           "one writer anyway. Async would not make SQLite faster.", 15, INK)

    # BUG-02
    by = Y + 830
    b.text(X + 80, by, "BUG-02: a burst of requests froze the whole backend", 20, RED)
    box(b, X + 80, by + 40, 880, 150,
        "Before: a pool of 15 DB connections, 40 threads.\n"
        "40 threads waited for a connection. The 15 holders waited for\n"
        "a thread to finish the response. Nothing moved until the 30 s\n"
        "pool timeout → 500s, and /api/health was down too.", KIND_MEM, 15)
    box(b, X + 1000, by + 40, 900, 150,
        "After: NullPool. A SQLite connection is a cheap file handle.\n"
        "WAL lets readers run while one writer writes. busy_timeout waits.\n"
        "WebSocket DB work gets its own thread limit.\n"
        "/api/health is async and does not touch the DB.", KIND_DB, 15)
    arrow(b, [(X + 960, by + 115), (X + 1000, by + 115)], GREEN, sw=3)
    my = by + 230
    box(b, X + 80, my, 1820, 70,
        "In-memory singletons (one process only): room_manager · used_tickets · pending_joins · "
        "chat_history (100 per meeting) · rate-limit sliding windows · reaper task", KIND_MEM, 16)
    end_frame(b, "f4", "4 Backend inside", X, Y, W, H)


def realtime(b, X, Y, W, H):
    start_frame(b, "f5")
    heading(b, X + 60, Y + 40, 5, "Realtime protocol: the room WebSocket",
            "JSON events with a 'type' field. The server is the one source of truth for who is in the room.")
    code(b, X + 60, Y + 180, """
// client → server  (strict types: JSON true/false, integer ids)
{"type": "set_muted", "value": true}
{"type": "set_video_off", "value": false}
{"type": "signal", "to": 7, "data": {"kind": "offer", "sdp": "v=0…"}}
{"type": "chat", "text": "hi all", "to": null}
{"type": "leave"}
""", size=15)
    b.text(X + 60, Y + 370, "server → client", 18, SUB)
    table(b, X + 60, Y + 400, ["Event", "Sent to"], [
        ["snapshot", "the new socket, always first"],
        ["participant_joined", "everyone except the new person"],
        ["participant_left", "everyone"],
        ["participant_updated", "everyone (mute, video, host mute)"],
        ["mute_all", "everyone"],
        ["you_were_removed", "only that person, then close 4403"],
        ["meeting_ended", "everyone, then close 4410"],
        ["signal", "only the target (all its sockets)"],
        ["chat", "everyone, or only target + sender"],
        ["error", "the sender. The socket stays open."],
    ], [230, 400], size=15)

    cx = X + 820
    b.text(cx, Y + 150, "Close codes = 4000 + the HTTP status of the error. The server\naccepts first, so the browser can read the code and reason.", 17, SUB)
    table(b, cx, Y + 200, ["Code", "Reason", "Client does"], [
        ["1000", "left", "stop: status 'left'"],
        ["4401", "invalid_ticket, ticket_used", "join again → new ticket"],
        ["4403", "removed_from_meeting,\nwrong_meeting, not_participant,\ntoo_many_connections,\norigin_not_allowed", "removed → 'removed'\nothers → 'failed'"],
        ["4404", "meeting_not_found", "stop (final)"],
        ["4410", "meeting_ended", "stop: status 'ended'"],
    ], [90, 400, 300], size=15)

    # state machine
    sy = Y + 660
    b.text(cx, sy - 40, "RoomSocket status (lib/roomSocket.ts, no React)", 18, SUB)
    xs = [cx, cx + 290, cx + 580, cx + 870]
    names = ["connecting", "live", "reconnecting", "failed"]
    kinds = [KIND_FE, KIND_DB, KIND_CHECK, KIND_MEM]
    for x, n, k in zip(xs, names, kinds):
        box(b, x, sy, 200, 60, n, k, 17)
    arrow(b, [(xs[0] + 200, sy + 30), (xs[1], sy + 30)], NAVY, label="snapshot", at=(xs[0] + 205, sy - 2), size=15)
    arrow(b, [(xs[1] + 200, sy + 18), (xs[2], sy + 18)], NAVY, label="drop / 4401", at=(xs[1] + 202, sy - 14), size=15)
    arrow(b, [(xs[2], sy + 44), (xs[1] + 200, sy + 44)], NAVY, label="snapshot", at=(xs[1] + 212, sy + 48), size=15)
    arrow(b, [(xs[2] + 200, sy + 30), (xs[3], sy + 30)], NAVY, label="5 tries", at=(xs[2] + 210, sy - 2), size=15)
    fy = sy + 170
    finals = [("left (1000)", xs[0]), ("ended (4410)", xs[1]), ("removed (4403)", xs[2])]
    for s, x in finals:
        box(b, x + 10, fy, 220, 56, s, "white", 16)
        arrow(b, [(xs[1] + 100, sy + 60), (x + 120, fy)], MUTED)
    b.text(xs[3] - 10, fy - 6, "retry() button\nstarts again\nwith 5 tries", 14, BODY)
    arrow(b, [(xs[3] + 100, sy + 60), (xs[3] + 100, fy - 16)], MUTED, dashed=True)
    b.text(cx, fy + 90,
           "Reconnect: wait 1, 2, 4, 8, 16 s. Each try calls POST /join with the rejoin_token\n"
           "to get a fresh ticket, because a ticket works only once.\n"
           "Events are applied as an upsert by id: an event can repeat what the snapshot said.", 15, INK)
    b.text(cx, fy + 180, "Signal error order (first rule that fails wins)", 18, SUB)
    b.text(cx, fy + 212,
           "1. raw message > 17 KB → payload_too_large (not parsed)\n"
           "2. not JSON / unknown shape → bad_event\n"
           "3. sender left or removed → dropped, no reply\n"
           "4. data > 16 KB → payload_too_large\n"
           "5. target not connected, or yourself → bad_target", 15, INK)
    chy = Y + 900
    b.text(X + 60, chy, "Chat rides the same socket", 18, SUB)
    b.text(X + 60, chy + 32,
           "• Public (to: null) → everyone, the sender too.\n"
           "  Private (to: id) → target + sender only.\n"
           "• Server sets from, from_name, at. It removes\n"
           "  control + bidi characters. 1 to 500 characters.\n"
           "• 10 messages per 10 s per person → error\n"
           "  rate_limited (a WS error, not HTTP 429).\n"
           "• Last 100 per meeting, in memory only. Sent in\n"
           "  the snapshot. Cleared when the meeting ends.\n"
           "• The client de-duplicates by message id and\n"
           "  renders plain text (no HTML), so no XSS.", 15, INK)
    end_frame(b, "f5", "5 Realtime protocol", X, Y, W, H)


def build(b, y, FW, GAP, FULL):
    join_flow(b, 0, y, FULL, 1520)
    y += 1520 + GAP
    backend_inside(b, 0, y, FW, 1250)
    realtime(b, FW + GAP, y, FW, 1250)
    y += 1250 + GAP
    try:
        import s_c
        s_c.build(b, y, FW, GAP, FULL)
    except ImportError as e:
        if "s_c" not in str(e):
            raise
