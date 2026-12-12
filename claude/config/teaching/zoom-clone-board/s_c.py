"""6 WebRTC, 7 Data, 8 Frontend, 9 Ship, 10 Scale."""
from zc_lib import *  # noqa: F403
from s_b import msg


def webrtc(b, X, Y, W, H):
    start_frame(b, "f6")
    heading(b, X + 60, Y + 40, 6, "WebRTC mesh: how audio and video flow",
            "Each person holds one RTCPeerConnection per other person. The WebSocket only carries the setup text.")
    # mesh graph
    gx, gy = X + 120, Y + 230
    pos = {7: (gx, gy), 12: (gx + 480, gy), 42: (gx, gy + 380), 51: (gx + 480, gy + 380)}
    names = {7: "host  id 7", 12: "Ravi  id 12", 42: "Asha  id 42", 51: "new  id 51"}
    ew, eh = 200, 80
    ids = list(pos)
    for i in range(4):
        for j in range(i + 1, 4):
            (x1, y1), (x2, y2) = pos[ids[i]], pos[ids[j]]
            b.line([(x1 + ew / 2, y1 + eh / 2), (x2 + ew / 2, y2 + eh / 2)], color=GREEN, sw=3)
    for pid, (x, y) in pos.items():
        e = b.ellipse(x, y, ew, eh, kind=KIND_USER if pid != 51 else "start")
        b.label_in(e, names[pid], 16, INK)
    b.text(gx, gy + 500,
           "4 people → 6 connections. n people → n(n−1)/2.\n"
           "6 → 15, 10 → 45. Each browser uploads n−1\n"
           "copies of its own video. That is the limit.", 17, INK)
    b.text(gx, gy + 590, "Who calls: the one that GETS a hello calls.\nSo the people already in the room call the\nnew one (7, 12 and 42 call 51). The lower id\nwins only on a tie (two hellos at once) or on\nglare (two offers cross).", 17, BLUE)

    # signaling sequence
    D, S, A = X + 1080, X + 1640, X + 2200
    top, bot = Y + 180, Y + 1060
    for x, s, kind in [(D, "new client  id 51", KIND_USER), (S, "server (relay)", KIND_BE), (A, "host  id 7", KIND_USER)]:
        box(b, x - 140, top, 280, 60, s, kind, 17)
        b.line([(x, top + 60), (x, bot)], color=MUTED, sw=2, dashed=True)
    msg(b, Y + 330, D, S, "snapshot connected_ids [7,12,42,51]\n→ signal {kind:'hello'} to each id", ORANGE)
    msg(b, Y + 380, S, A, "signal from 51: hello", NAVY, below=True)
    b.text(A + 20, Y + 440, "createOffer()\nsetLocalDescription()", 15, ORANGE)
    msg(b, Y + 540, A, S, "signal {kind:'offer', sdp}", ORANGE)
    msg(b, Y + 540, S, D, "relay to 51 only. Never reads data.", NAVY)
    b.text(D - 250, Y + 580, "setRemoteDescription(offer)\ncreateAnswer()\nsetLocalDescription()", 15, ORANGE)
    msg(b, Y + 700, D, S, "signal {kind:'answer', sdp}", ORANGE)
    msg(b, Y + 700, S, A, "relay to 7", NAVY)
    msg(b, Y + 800, D, A, "signal {kind:'ice', candidate} both ways (trickle ICE)", ORANGE, both=True)
    b.text(D + 20, Y + 815, "a candidate that comes before the remote description waits in pendingIce", 14, BODY)
    b.line([(D, Y + 920), (A, Y + 920)], color=GREEN, sw=5)
    b.text(D + 20, Y + 930, "ICE picks a path: host → srflx (via STUN) → relay (via TURN)\n"
                            "DTLS-SRTP audio + video flow directly. The server is out of the path.", 15, GREEN)
    box(b, D - 140, Y + 1080, 1480, 60,
        "Glare: two offers cross. The lower id keeps its own offer and ignores the other one (shouldIgnoreOffer).",
        KIND_CHECK, 15)

    # media tricks
    mx = X + 2600
    b.text(mx, Y + 180, "Media tricks (peerManager.ts, useMedia.ts)", 20, SUB)
    b.text(mx, Y + 220,
           "• One getUserMedia() for pre-join and the room. Ask for both\n"
           "  devices, then each alone. echoCancellation, noiseSuppression,\n"
           "  autoGainControl on.\n"
           "• Each connection: one audio + one video transceiver, sendrecv,\n"
           "  even with no track yet.\n"
           "• Mute, camera off, device change = sender.replaceTrack().\n"
           "  No renegotiation. Plus a set_muted event for the icons.\n"
           "• getStats every 500 ms: audioLevel ≥ 0.03 → speaker frame.\n"
           "  No audio bytes for 5 s → 'No audio from <name>'.\n"
           "• ICE failed → one ICE restart → then 'connection problem'.\n"
           "• audio.play() refused by autoplay rules → 'Click to turn on\n"
           "  sound'. The next click plays it.\n"
           "• PeerManager is plain TypeScript. Vitest drives it with a fake\n"
           "  RTCPeerConnection.", 16, INK)
    b.text(mx, Y + 700, "Mesh vs SFU vs MCU", 20, SUB)
    table(b, mx, Y + 740, ["Topology", "Server does", "Upload", "Good for"], [
        ["Mesh (this app)", "signaling only", "n−1 streams", "2 to 6 people"],
        ["SFU (LiveKit,\nmediasoup, Zoom)", "forwards packets,\npicks a simulcast layer", "1 stream\n(2-3 layers)", "big rooms"],
        ["MCU", "decodes + mixes\ninto one stream", "1 stream", "weak clients,\nhigh server CPU"],
    ], [220, 290, 170, 190], size=15, hl_rows=(0,))
    end_frame(b, "f6", "6 WebRTC", X, Y, W, H)


def data(b, X, Y, W, H):
    start_frame(b, "f7")
    heading(b, X + 60, Y + 40, 7, "Data model: three tables",
            "SQLite through SQLAlchemy 2.0. Alembic owns the schema. Times are UTC.")
    ux, uy = X + 80, Y + 200
    uw, uh = mini_table(b, ux, uy, "users", [
        "id  PK", "google_sub  UNIQUE, null for demo", "email  UNIQUE", "name", "avatar_url", "is_demo",
        "created_at"], pk=(0,))
    mx, my = X + 640, Y + 200
    mw, mh = mini_table(b, mx, my, "meetings", [
        "id  PK (internal)", "meeting_code  UNIQUE, 10 digits", "host_id  FK → users", "title, description",
        "type  instant | scheduled", "status  scheduled | live | ended", "access  verified_only | allow_guests",
        "passcode  nullable", "scheduled_start  UTC", "duration_min", "timezone  IANA: convert + show",
        "started_at, ended_at, created_at"], pk=(0,), fk=(2,))
    px, py = X + 1300, Y + 200
    pw, ph = mini_table(b, px, py, "participants", [
        "id  PK", "meeting_id  FK → meetings", "user_id  FK → users, NULL = guest", "display_name",
        "role  host | co_host* | attendee", "joined_at, left_at", "is_muted, is_video_off", "removed  (soft flag)"],
        pk=(0,), fk=(1, 2))
    lh = 15 * LH + 6
    # host_id -> users.id
    arrow(b, [(mx, my + lh + 12 + 2 * lh + 9), (ux + uw + 30, my + lh + 12 + 2 * lh + 9),
              (ux + uw + 30, uy + lh + 21), (ux + uw, uy + lh + 21)], BLUE, label="hosts 1:N",
          at=(ux + uw + 40, uy + 30), size=14)
    # participants.meeting_id -> meetings.id
    arrow(b, [(px, py + lh + 12 + lh + 9), (mx + mw, my + lh + 21)], BLUE, label="has 1:N",
          at=(mx + mw + 10, my + 10), size=14)
    # participants.user_id -> users (route below)
    yb = my + mh + 40
    arrow(b, [(px + 60, py + ph), (px + 60, yb), (ux + uw / 2, yb), (ux + uw / 2, uy + uh)], BLUE, dashed=True,
          label="is (optional): user_id NULL = guest", at=(mx + 20, yb + 6), size=14)

    dy = yb + 70
    b.text(X + 80, dy, "Design choices you must be able to defend", 20, SUB)
    b.text(X + 80, dy + 38,
           "• Public id ≠ primary key. meeting_code is a random 10-digit number with a unique index. Retry on a collision.\n"
           "  The integer id stays internal, so ids cannot be guessed in order.\n"
           "• Guests are rows, not users. users stays clean, and the attendance history still lists them.\n"
           "• removed and left_at are flags, not deletes. History stays. A removed person cannot join again.\n"
           "• status (life cycle) and access (join rule) are separate columns. They change for different reasons.\n"
           "• No cron for Upcoming: the end is scheduled_start + duration_min (15 if null). The query decides.\n"
           "• Indexes: meeting_code UNIQUE, (host_id, scheduled_start) for the dashboard, participants.meeting_id,\n"
           "  participants.user_id (added after BUG-16), meetings.status.", 16, INK)
    code(b, X + 80, dy + 250, """
end = scheduled_start + (duration_min or 15) min
Upcoming: host = me AND status = 'scheduled' AND end > now     -- ascending
Recent:   I hosted or joined, lapsed scheduled ones too
          ORDER BY coalesce(started_at, scheduled_start) DESC LIMIT 20
""", size=15, fg=CODE_FG)
    b.text(px + 80, py + ph + 10, "* co_host passes require_controller(),\n  but no code path sets it yet.", 14, AMBER)
    sx, sy = X + 900, dy + 250
    b.text(sx, sy, "Schedule + invite, one example", 18, SUB)
    b.text(sx, sy + 32,
           "Form: 09:00 on 2031-01-01, timezone Asia/Kolkata (no offset sent)\n"
           "→ local_to_utc() → stored 03:30Z → each viewer sees it in their own zone.\n"
           "invite_link = <FRONTEND_ORIGIN>/j/<code>, + ?pwd=<passcode> for the host only.\n"
           "/j/<code>?pwd= fills the join form. The body sends it as passcode.", 15, INK)
    end_frame(b, "f7", "7 Data model", X, Y, W, H)


def frontend(b, X, Y, W, H):
    start_frame(b, "f8")
    heading(b, X + 60, Y + 40, 8, "Frontend: routes, state and hooks",
            "Next.js App Router, React 19, TypeScript, Tailwind 4, SWR. Hard logic lives in plain TS classes.")
    tree = """frontend/src/
├─ app/                      routes
│  ├─ signin/                Google button + demo button
│  ├─ page.tsx  "/"          dashboard: New, Join, Schedule,
│  │                         Upcoming, Recent
│  ├─ join/ , j/[code]/      join by ID or invite link (?pwd=)
│  ├─ schedule/              schedule form
│  ├─ meeting/[code]/        pre-join preview, then the room
│  └─ api/me/route.ts        guest → 200 null
├─ components/               ui · dashboard · meeting · schedule
├─ lib/
│  ├─ api.ts                 the only fetch wrapper → ApiError(code)
│  ├─ queries.ts, hooks.ts   SWR: me, upcoming, recent
│  ├─ meetingStore.ts        join result + rejoin token
│  ├─ roomSocket.ts          WebSocket + reconnect, no React
│  ├─ useRoom.ts             reducer over server events
│  └─ webrtc/                peerManager.ts (no React), usePeers.ts,
│                            useMedia.ts, signaling.ts, devices.ts
└─ proxy.ts                  optimistic auth redirect"""
    code(b, X + 80, Y + 180, tree, size=15, fg=CODE_FG)

    fx = X + 1120
    b.text(fx, Y + 180, "Who feeds the room screen", 20, SUB)
    box(b, fx, Y + 230, 780, 70, "Components: tiles, control bar, participants + chat panels\nread only: participants, me, status, streams", KIND_FE, 15)
    hy = Y + 360
    for i, s in enumerate(["useRoom\nparticipants, me, status", "usePeers\nstreams via\nuseSyncExternalStore", "useMedia\nlocalStream, mute,\ndevices"]):
        box(b, fx + i * 270, hy, 240, 90, s, KIND_FE, 15)
        arrow(b, [(fx + i * 270 + 120, hy), (fx + i * 270 + 120, Y + 300)], NAVY)
    ly = Y + 520
    box(b, fx, ly, 240, 70, "RoomSocket\n(plain class)", "tertiary", 15)
    box(b, fx + 270, ly, 240, 70, "PeerManager\n(plain class)", "tertiary", 15)
    box(b, fx + 540, ly, 240, 70, "navigator.\nmediaDevices", KIND_EXT, 15, dashed=True)
    for i in range(3):
        arrow(b, [(fx + i * 270 + 120, ly), (fx + i * 270 + 120, hy + 90)], NAVY)
    arrow(b, [(fx + 240, ly + 35), (fx + 270, ly + 35)], NAVY, both=True)
    b.text(fx + 540, ly + 140, "RoomSocket ↔ PeerManager:\nsendSignal, onSignal,\nconnectedIds", 14, BODY)
    box(b, fx, ly + 140, 240, 60, "WebSocket", KIND_BE, 15)
    box(b, fx + 270, ly + 140, 240, 60, "RTCPeerConnection", KIND_USER, 15)
    arrow(b, [(fx + 120, ly + 140), (fx + 120, ly + 70)], NAVY, both=True)
    arrow(b, [(fx + 390, ly + 140), (fx + 390, ly + 70)], NAVY, both=True)
    b.text(fx, ly + 230,
           "Pattern: plain TS classes hold the hard state\n"
           "machines, so Vitest tests them with fakes. Thin\n"
           "hooks connect them to React. REST lists use SWR\n"
           "(cache + revalidate). One fetch wrapper maps\n"
           "every error body to ApiError(status, code).", 16, INK)
    b.text(X + 80, Y + 700, "Live-coding map: to change X, open Y", 20, SUB)
    table(b, X + 80, Y + 740, ["To change", "Open"], [
        ["mute / camera / leave buttons", "components/meeting/ControlBar.tsx"],
        ["a video tile, speaker frame", "components/meeting/ParticipantTile.tsx, VideoGrid.tsx"],
        ["host menu: mute, remove", "components/meeting/ParticipantsPanel.tsx"],
        ["chat UI", "components/meeting/ChatPanel.tsx, lib/chat.ts"],
        ["pre-join preview", "components/meeting/PreJoin.tsx, lib/webrtc/useMedia.ts"],
        ["a new socket event", "lib/types.ts → lib/useRoom.ts (reducer)"],
        ["dashboard lists", "components/dashboard/*, lib/queries.ts"],
    ], [330, 620], size=15)
    end_frame(b, "f8", "8 Frontend", X, Y, W, H)


def ship(b, X, Y, W, H):
    start_frame(b, "f9")
    heading(b, X + 60, Y + 40, 9, "Ship it: CI, deploy, QA",
            "One branch and one PR per task. CI on every PR. main auto-deploys to Vercel and Render.")
    y0 = Y + 200
    steps = [("branch\n+ PR", KIND_USER), ("GitHub Actions CI", "tertiary"), ("review\n+ merge", KIND_USER),
             ("main", KIND_DB)]
    xs = [X + 80, X + 330, X + 900, X + 1150]
    ws = [200, 520, 200, 160]
    for (s, k), x, w in zip(steps, xs, ws):
        box(b, x, y0, w, 80 if k != "tertiary" else 230, s if k != "tertiary" else None, k, 16)
    b.text(xs[1] + 20, y0 + 12, "GitHub Actions CI (.github/workflows/ci.yml)", 16, NAVY)
    b.text(xs[1] + 20, y0 + 48,
           "backend:  uv sync --frozen\n          ruff check · ruff format --check\n          pytest (in-memory SQLite)\n"
           "frontend: npm ci · eslint · vitest\n          next build", 15, INK)
    for i in range(3):
        arrow(b, [(xs[i] + ws[i], y0 + 40), (xs[i + 1], y0 + 40)], NAVY)
    # deploy fan-out
    vx, rx = X + 1400, X + 1400
    box(b, vx, y0 - 30, 520, 110, "Vercel builds frontend/\nBACKEND_URL + NEXT_PUBLIC_WS_URL\nare read at build time → redeploy on change",
        KIND_EXT, 15, dashed=True)
    box(b, rx, y0 + 120, 520, 150, "Render Blueprint (render.yaml)\nDocker: python:3.13-slim, uv sync --frozen,\nnon-root user 10001. start.sh:\nalembic upgrade → seed → uvicorn\n--proxy-headers",
        KIND_EXT, 15, dashed=True)
    arrow(b, [(xs[3] + 160, y0 + 30), (vx, y0 + 25)], NAVY)
    arrow(b, [(xs[3] + 160, y0 + 50), (rx, y0 + 195)], NAVY)
    b.text(rx, y0 + 290, "Free tier: sleeps after ~15 min (first call ~50 s).\nSQLite resets on each deploy or restart.", 15, RED)

    qy = Y + 590
    b.text(X + 80, qy, "QA gate before release", 20, SUB)
    b.text(X + 80, qy + 38,
           "Playwright with 5 browser contexts: host, signed-in user, guest, second guest, phone.\n"
           "Chromium flags --use-fake-device-for-media-stream --use-fake-ui-for-media-stream\n"
           "give a fake camera and mic. Result: 24 bugs in docs/qa-report.md, fixed in PRs #13 to #16.", 16, INK)
    table(b, X + 80, qy + 130, ["Major bug", "Cause", "Fix"], [
        ["BUG-01 ghost participants", "presence began at the REST join", "presence = open socket + reaper"],
        ["BUG-02 burst freeze", "pool 15 < 40 threads (deadlock)", "NullPool, WAL, own WS thread limit"],
        ["BUG-03 open redirect", "next=/%09/evil.example", "safe_next(): decode, strip, check"],
        ["BUG-04 host email leak", "join response had the full user", "PublicUser shape for non-hosts"],
    ], [320, 440, 440], size=15)
    tx, ty = X + 1400, Y + 590
    b.text(tx, ty, "Tests (16 backend files + Vitest)", 20, SUB)
    b.text(tx, ty + 38,
           "pytest, in-memory SQLite, no .env:\n"
           " auth · meetings · join + participants\n"
           " ws · signaling · chat · presence + reaper\n"
           " limits · overload · privacy · migrations\n"
           "Vitest: peerManager (fake RTCPeerConnection),\n"
           " signaling, chat reducer, redirects,\n"
           " ControlBar, audio diagnostics\n"
           "Run: uv run pytest   ·   npm test", 15, INK)
    end_frame(b, "f9", "9 Ship it", X, Y, W, H)


def scale(b, X, Y, W, H):
    start_frame(b, "f10")
    heading(b, X + 60, Y + 40, 10, "Scale it: what breaks first, and the fix",
            "Interview favourite. Every 'in memory' box on this board is a single-process assumption.")
    table(b, X + 80, Y + 190, ["Now (one process, free tier)", "At scale", "Why"], [
        ["Mesh P2P, upload n−1 streams", "SFU (LiveKit, mediasoup)\n+ simulcast", "breaks first: ~6 people\nsaturate a home uplink"],
        ["STUN only", "TURN (coturn) with short-lived\ncredentials from the API", "some networks (strict NATs,\ncompany firewalls) block P2P"],
        ["Rooms + events in memory", "Redis pub/sub per meeting,\nor route by meeting_code", "two servers must see the\nsame room"],
        ["used tickets, rate limits,\npending joins in memory", "Redis keys with TTL\n(SET jti NX EX 60)", "shared across servers"],
        ["SQLite, resets on deploy", "Postgres + a pool (PgBouncer),\nbackups, migrations in CI", "many writers, durable data"],
        ["chat in memory (100 msgs)", "Redis stream or a DB table", "survive restarts"],
        ["reaper inside the web process", "one worker with a lock\n(only one instance runs it)", "N servers = N reapers"],
        ["one free Render instance", "N always-on instances behind a\nload balancer with WebSocket support", "no cold start, no single\npoint of failure"],
    ], [470, 660, 660], size=16, hl_rows=(0,))
    b.text(X + 80, Y + 830, "Likely order of failure as rooms and users grow", 20, SUB)
    b.text(X + 80, Y + 868,
           "1. Each browser's upload (mesh)  →  2. people on networks that need TURN  →\n"
           "3. one process: memory, CPU, one event loop  →  4. SQLite: one writer at a time.", 17, INK)
    end_frame(b, "f10", "10 Scale it", X, Y, W, H)


def build(b, y, FW, GAP, FULL):
    webrtc(b, 0, y, FULL, 1240)
    y += 1240 + GAP
    data(b, 0, y, FW, 1200)
    frontend(b, FW + GAP, y, FW, 1200)
    y += 1200 + GAP
    ship(b, 0, y, FW, 1000)
    scale(b, FW + GAP, y, FW, 1000)
