"""Header, 1 System map, 2 Auth."""
from zc_lib import *  # noqa: F403


def header(b, X, Y, W, H):
    start_frame(b, "f0")
    b.text(X + 60, Y + 40, "Zoom Clone: the whole project, end to end", 60, BLUE)
    b.text(X + 64, Y + 125,
           "Next.js 16 + FastAPI + SQLite + one WebSocket per room + a WebRTC mesh.  "
           "Live on Vercel (frontend) and Render (backend).", 24, BODY)
    b.text(X + 64, Y + 175,
           "One-line pitch: REST for meetings, a WebSocket for room state and signaling, "
           "and browser-to-browser WebRTC for audio and video. The server never touches media.",
           20, INK)
    # legend
    lx, ly = X + 64, Y + 240
    b.text(lx, ly, "Colour key", 20, BLUE)
    items = [
        ("person / browser", KIND_USER, False), ("frontend code", KIND_FE, False),
        ("backend code", KIND_BE, False), ("durable: SQLite", KIND_DB, False),
        ("in memory: lost on restart", KIND_MEM, False), ("third-party service", KIND_EXT, True),
        ("check / decision", KIND_CHECK, False),
    ]
    cx = lx + 150
    for s, kind, dashed in items:
        w, h = fit_box(b, cx, ly - 6, s, kind, 16, padx=14, pady=8, dashed=dashed,
                       color="#ffffff" if kind == KIND_BE else None)
        cx += w + 18
    w, _ = code(b, cx, ly - 6, "real payload", size=16, pad=9)
    b.text(lx, ly + 60,
           "Read in order:  1 System map  →  2 Auth  →  3 Join to room  →  4 Backend inside  →  "
           "5 Realtime protocol  →  6 WebRTC  →  7 Data  →  8 Frontend  →  9 Ship  →  10 Scale it",
           19, SUB)
    gy = Y + 360
    b.text(lx, gy, "Words you need first", 20, BLUE)
    left = [("JWT", "a signed JSON token. Anyone can read it. Only the server can sign it."),
            ("WebSocket", "one long two-way connection. The server can push events."),
            ("ws ticket", "a JWT that lives 60 s and opens one socket, one time."),
            ("jti", "a random id in the ticket. The server remembers it, so a replay fails."),
            ("presence", "'in the room' = at least one open socket.")]
    right = [("snapshot", "the first socket message: who is here now + chat history."),
             ("SDP", "text that describes the media (codecs, keys). Offer and answer are SDP."),
             ("ICE", "the search for a network path between two browsers."),
             ("STUN / TURN", "find my public address / relay the media if no direct path works."),
             ("SFU", "a media server that forwards streams. This app has none (mesh).")]
    for col, items in ((lx, left), (lx + 1150, right)):
        for i, (k, v) in enumerate(items):
            b.text(col, gy + 40 + i * 28, k, 17, ORANGE)
            b.text(col + 150, gy + 40 + i * 28, v, 17, INK)
    end_frame(b, "f0", "Zoom Clone study board", X, Y, W, H)


def system_map(b, X, Y, W, H):
    start_frame(b, "f1")
    heading(b, X + 60, Y + 40, 1, "System map",
            "Three places run code: your browser, Vercel, Render. Media goes browser to browser.")
    # Browser A
    ax, ay, aw, ah = X + 80, Y + 220, 480, 440
    b.rect(ax, ay, aw, ah, kind=KIND_USER)
    b.text(ax + 20, ay + 14, "Browser (you)", 22, ORANGE)
    subs = ["Next.js pages · React 19 · SWR", "lib/api.ts → fetch('/api/…')",
            "RoomSocket → one WebSocket", "PeerManager → RTCPeerConnection × (n−1)",
            "useMedia → getUserMedia (camera, mic)"]
    for i, s in enumerate(subs):
        box(b, ax + 30, ay + 60 + i * 74, aw - 60, 58, s, KIND_FE, 16)
    api_y = ay + 60 + 1 * 74 + 29
    sock_y = ay + 60 + 2 * 74 + 29

    # Vercel
    vx, vy, vw, vh = X + 720, Y + 240, 470, 200
    b.rect(vx, vy, vw, vh, kind=KIND_EXT, dashed=True)
    b.text(vx + 20, vy + 14, "Vercel · Next.js server", 20, NAVY)
    b.text(vx + 20, vy + 52,
           "next.config.ts rewrites:\n/api/:path* → BACKEND_URL/api/:path*\n\n"
           "proxy.ts: no session cookie → /signin\nBACKEND_URL is baked in at build time", 15, INK)

    # Google
    gx, gy = X + 1440, Y + 160
    box(b, gx, gy, 420, 80, "Google OAuth 2.0\naccounts.google.com", KIND_EXT, 16, dashed=True)

    # Render
    rx, ry, rw, rh = X + 1320, Y + 300, 640, 640
    b.rect(rx, ry, rw, rh, kind=KIND_EXT, dashed=True, fill="#f8fafc")
    b.text(rx + 20, ry + 12, "Render · Docker · free plan · Singapore", 18, NAVY)
    fx, fy = rx + 40, ry + 60
    box(b, fx, fy, 540, 150, "FastAPI + uvicorn (one process)\nREST  /api/*\nWebSocket  /ws/meetings/{code}",
        KIND_BE, 18)
    box(b, fx, fy + 180, 540, 120,
        "In memory: rooms, used tickets, pending joins,\nchat history, rate-limit counters", KIND_MEM, 16)
    box(b, fx, fy + 330, 540, 110, "SQLAlchemy 2.0 → SQLite file (WAL)\nresets on every deploy (no disk)",
        KIND_DB, 16)
    b.text(fx, fy + 460, "start.sh:  alembic upgrade head → python -m app.seed → uvicorn", 15, BODY)
    b.text(fx, fy + 490, "Health check: GET /api/health (async, no DB)", 15, BODY)
    arrow(b, [(fx + 270, fy + 150), (fx + 270, fy + 180)], NAVY)
    arrow(b, [(fx + 540, fy + 110), (fx + 575, fy + 110), (fx + 575, fy + 385), (fx + 540, fy + 385)], NAVY)
    # FastAPI <-> Google
    arrow(b, [(gx + 210, fy), (gx + 210, gy + 80)], PURPLE, both=True, dashed=True,
          label="code → tokens\n(authlib)", at=(gx + 225, gy + 100), size=15)

    # arrows from browser
    arrow(b, [(ax + aw, api_y), (vx, api_y)], ORANGE, label="HTTPS /api/*\ncookie: session",
          at=(ax + aw + 12, api_y - 48), size=15)
    arrow(b, [(vx + vw, vy + 120), (fx, fy + 60)], NAVY, label="rewrite\n(server side)",
          at=(vx + vw + 10, vy + 40), size=15)
    arrow(b, [(ax + aw, sock_y), (fx, sock_y)], ORANGE, sw=3,
          label="WSS /ws/meetings/{code}?ticket=…\ndirect to Render: Vercel cannot proxy a WebSocket",
          at=(ax + aw + 50, sock_y + 10), size=15)

    # Browser B + STUN
    bx, by = ax, Y + 800
    box(b, bx, by, aw, 130, "Browser (another person)\nsame app, same PeerManager", KIND_USER, 18)
    arrow(b, [(ax + 240, ay + ah), (ax + 240, by)], GREEN, sw=3, both=True)
    b.text(ax + 260, ay + ah + 22, "WebRTC audio + video, browser to browser\n"
                                    "the server only relays offer / answer / ICE", 15, GREEN)
    sx, sy = X + 720, Y + 830
    box(b, sx, sy, 440, 80, "STUN  stun.l.google.com:19302\nTURN only if set in env", KIND_EXT, 16,
        dashed=True)
    arrow(b, [(bx + aw, sy + 40), (sx, sy + 40)], MUTED, dashed=True, label="ICE: find my\npublic address",
          at=(bx + aw + 12, sy - 20), size=14, lcolor=BODY)

    # why
    wy = Y + 990
    b.text(X + 80, wy, "Why this shape?", 22, BLUE)
    b.text(X + 80, wy + 38,
           "• REST goes through Vercel. The session cookie is first-party, so SameSite=Lax works and REST has no CORS preflight.\n"
           "• The WebSocket goes straight to Render. It cannot carry the cookie there, so it carries a 60 s, single-use ticket.\n"
           "• Media is peer to peer. The server stays cheap, but each browser uploads one copy of its video to each peer.",
           17, INK)
    end_frame(b, "f1", "1 System map", X, Y, W, H)


def auth(b, X, Y, W, H):
    start_frame(b, "f2")
    heading(b, X + 60, Y + 40, 2, "Auth: who are you?",
            "Google OAuth code flow or the demo button → our own JWT in an httpOnly cookie. Guests have no account.")
    tx, ty = X + 90, Y + 190
    b.text(tx - 10, ty - 10, "Google sign-in, step by step", 20, SUB)
    timeline(b, tx, ty + 40, [
        "Click 'Continue with Google'\nGET /api/auth/google/login?next=/",
        "authlib keeps state + next in the 'oauth_state' cookie\n(SessionMiddleware, 10 min) → 302 to Google",
        "User agrees → Google sends a 302 to\n<vercel>/api/auth/google/callback?code=…&state=…",
        "FastAPI checks state, swaps the code for tokens,\nreads the id_token: sub, email, name, picture",
        "upsert_google_user() → one users row per Google sub",
        "set_session_cookie(): JWT HS256, httpOnly, SameSite=Lax,\nSecure in prod → 302 to safe_next(next)",
    ], size=16)
    fit_box(b, tx - 10, Y + 590,
            "Demo path: POST /api/auth/demo → the same cookie\n"
            "for demo@zoomclone.test. Only when\nENABLE_DEMO_LOGIN=true · 30 per minute per IP", KIND_USER, 15)
    fit_box(b, tx - 10, Y + 700,
            "Guest: no account, no cookie. Joins with a name\n"
            "only when access=allow_guests. In a meeting,\nidentity = the participant row + the ticket.", "white", 15)

    # tokens table
    kx, ky = X + 900, Y + 190
    b.text(kx, ky - 10, "Three tokens, three jobs (all HS256 JWTs with a 'typ' claim)", 20, SUB)
    table(b, kx, ky + 30, ["Token", "Where it lives", "Life", "Job"], [
        ["session", "httpOnly cookie", "7 days", "Who you are (user id)."],
        ["ws ticket", "URL ?ticket=", "60 s, used once", "Open one WebSocket. The\nbrowser cannot send the\ncookie to Render."],
        ["rejoin", "sessionStorage", "12 h", "After a drop, get the SAME\nparticipant row back."],
    ], [130, 190, 180, 300], size=15)
    code(b, kx, ky + 330, """
# core/security.py
def create_ws_ticket(participant_id, meeting_id):
    return _encode(
        {"typ": "ws", "pid": participant_id,
         "mid": meeting_id, "jti": uuid4().hex},
        timedelta(seconds=60))

# ws.py → take_seat(): verify, then
# used_tickets.claim(jti) is False the 2nd time → 4401
""", size=15, fg=CODE_FG)

    # guards
    gx, gy = X + 900, Y + 750
    b.text(gx, gy, "Guards around auth", 20, SUB)
    b.text(gx, gy + 36,
           "• proxy.ts: no cookie → /signin at once. Only an optimistic check.\n"
           "• app/api/me/route.ts: a guest gets 200 null, not a red 401 (BUG-19).\n"
           "• safe_next(): blocks /%09/evil.example and other open redirects (BUG-03).\n"
           "• CORS and the WebSocket Origin must equal FRONTEND_ORIGIN.\n"
           "• The server refuses to start in production with the default JWT_SECRET.",
           15, INK)

    # cookie vs localStorage
    cy = Y + 950
    b.text(X + 80, cy, "Why a cookie and not localStorage?", 20, SUB)
    box(b, X + 80, cy + 40, 860, 110,
        "httpOnly cookie: page JavaScript cannot read it, so an XSS bug\n"
        "cannot steal it. SameSite=Lax: a POST from another site does not\ncarry it, so basic CSRF fails.",
        KIND_DB, 15)
    box(b, X + 980, cy + 40, 860, 110,
        "localStorage: any script on the page can read the token and send\n"
        "it away. You must also add the Authorization header by hand\non every request.",
        KIND_MEM, 15)
    end_frame(b, "f2", "2 Auth", X, Y, W, H)
