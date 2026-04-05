"""
Carbon Clash – Multiplayer Web Server  v3
==========================================
Run:  python server.py
Host  →  http://<local-ip>:5000
Join  →  http://<local-ip>:5000/join

Card / topic data lives in cards_data.py — edit that file to change the game content.

Music files go in assets/music/:
    lobby.mp3   picking.mp3   reveal.mp3   result.mp3   winner.mp3
    (also accepts .ogg / .wav)
"""

import random, string, time, os, threading
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_socketio import SocketIO, emit, join_room

# ── Import card/topic data ────────────────────────────────────────────────────
from cards_data import TOPICS, build_cards

app = Flask(__name__)
app.config["SECRET_KEY"] = "carbonclash-secret"
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

BASE      = os.path.dirname(os.path.abspath(__file__))
IMAGE_DIR = os.path.join(BASE, "assets", "images")
MUSIC_DIR = os.path.join(BASE, "assets", "music")
os.makedirs(IMAGE_DIR, exist_ok=True)
os.makedirs(MUSIC_DIR, exist_ok=True)

# Build card dict now that IMAGE_DIR is known
ALL_CARDS = build_cards(IMAGE_DIR)

# ── Music catalogue (served to host browser) ──────────────────────────────────
_MUSIC_SLOTS  = ("lobby", "picking", "reveal", "result", "winner")
_MUSIC_EXTS   = (".mp3", ".ogg", ".wav")

def _music_url(slot):
    for ext in _MUSIC_EXTS:
        if os.path.isfile(os.path.join(MUSIC_DIR, slot + ext)):
            return f"/assets/music/{slot}{ext}"
    return None

MUSIC_URLS = {slot: _music_url(slot) for slot in _MUSIC_SLOTS}


# ── Shared-rank scoreboard ────────────────────────────────────────────────────
def _ranked(players_dict):
    sp = sorted(players_dict.values(), key=lambda p: -p["score"])
    out, rank = [], 1
    for i, p in enumerate(sp):
        if i > 0 and sp[i]["score"] < sp[i-1]["score"]:
            rank = i + 1
        out.append({**p, "rank": rank})
    return out


# ── GameRoom ──────────────────────────────────────────────────────────────────
class GameRoom:
    LOBBY   = "lobby"
    PICKING = "picking"
    REVEAL  = "reveal"
    RESULT  = "result"
    FINAL   = "final"
    TIMER_SECS = 60

    def __init__(self, code):
        self.code         = code
        self.state        = self.LOBBY
        self.players      = {}   # sid -> {sid, name, score}
        self.topic_queue  = []
        self.cur_topic    = None
        self.round_num    = 0
        self.picks        = {}   # sid -> card_id
        self.pick_times   = {}   # sid -> float epoch
        self.timer_end    = None
        self._tepoch      = 0    # incremented each round to cancel stale threads
        self.winner_sid   = None
        self.result_msg   = ""
        self.total_rounds = len(TOPICS)

    def scoreboard(self):
        return _ranked(self.players)

    def public_state(self):
        pp = {
            sid: {"name": self.players[sid]["name"], "card_id": cid}
            for sid, cid in self.picks.items() if sid in self.players
        }
        return {
            "state":        self.state,
            "round_num":    self.round_num,
            "total_rounds": self.total_rounds,
            "topic":        self.cur_topic,
            "picks_count":  len(self.picks),
            "player_count": len(self.players),
            "scoreboard":   self.scoreboard(),
            "picks_public": pp,
            "timer_end":    self.timer_end,
        }

    # ── Game flow ──────────────────────────────────────────────────────────────
    def start_game(self):
        self.topic_queue = random.sample(TOPICS, len(TOPICS))
        self.round_num   = 0
        for p in self.players.values():
            p["score"] = 0
        self._next_topic()

    def _next_topic(self):
        if not self.topic_queue:
            self.state = self.FINAL
            return
        self.cur_topic  = self.topic_queue.pop(0)
        self.round_num += 1
        self.picks      = {}
        self.pick_times = {}
        self.state      = self.PICKING
        self.timer_end  = time.time() + self.TIMER_SECS
        self.winner_sid = None
        self.result_msg = ""
        self._tepoch   += 1
        self._arm_timer(self._tepoch)

    def _arm_timer(self, epoch):
        code = self.code
        def _run():
            time.sleep(self.TIMER_SECS + 0.15)
            r = rooms.get(code)
            if not r or r._tepoch != epoch or r.state != self.PICKING:
                return
            r._auto_fill()
            r._do_reveal()
            socketio.emit("room_state",  r.public_state(), to=code)
            _send_reveal(r)
        threading.Thread(target=_run, daemon=True).start()

    def _auto_fill(self):
        """Assign a random topic card to every player who hasn't picked."""
        ids = self.cur_topic["ids"]
        for sid in list(self.players):
            if sid not in self.picks:
                chosen = random.choice(ids)
                self.picks[sid]      = chosen
                self.pick_times[sid] = time.time()
                socketio.emit("pick_confirmed",
                              {"card_id": chosen, "auto": True}, to=sid)

    def submit_pick(self, sid, card_id):
        if self.state != self.PICKING:                  return False
        if card_id not in self.cur_topic["ids"]:        return False
        if sid in self.picks:                           return False
        self.picks[sid]      = card_id
        self.pick_times[sid] = time.time()
        if len(self.picks) == len(self.players):
            self._do_reveal()
        return True

    def force_reveal(self):
        if self.state == self.PICKING:
            self._auto_fill()
            self._do_reveal()

    def _do_reveal(self):
        self.state     = self.REVEAL
        self.timer_end = None

    def resolve(self):
        if self.state != self.REVEAL:
            return
        valid = {sid: ALL_CARDS[cid] for sid, cid in self.picks.items() if cid}
        if not valid:
            self.result_msg = "Nobody picked — no points awarded."
            self.state = self.RESULT
            return

        min_co2  = min(c["co2_g"] for c in valid.values())
        winners  = [sid for sid, c in valid.items() if c["co2_g"] == min_co2]
        # Tiebreak: earliest timestamp wins
        earliest = min(winners, key=lambda s: self.pick_times.get(s, float("inf")))
        self.players[earliest]["score"] += 1
        self.winner_sid = earliest
        w = self.players[earliest]

        from cards_data import _fmt_co2
        if len(winners) == 1:
            self.result_msg = (
                f"{w['name']} wins this round! "
                f"Lowest CO\u2082e: {_fmt_co2(min_co2)} \u2014 +1 point"
            )
        else:
            others = [self.players[s]["name"] for s in winners if s != earliest]
            self.result_msg = (
                f"{w['name']} wins on tiebreak (answered first)! "
                f"Lowest CO\u2082e: {_fmt_co2(min_co2)} \u2014 +1 point"
                + (f"  (also correct: {', '.join(others)})" if others else "")
            )
        self.state = self.RESULT

    def next_round(self):
        self._next_topic()


# ── Room registry ─────────────────────────────────────────────────────────────
rooms = {}

def make_code():
    while True:
        c = "".join(random.choices(string.ascii_uppercase, k=4))
        if c not in rooms:
            return c


# ── HTTP routes ───────────────────────────────────────────────────────────────
@app.route("/")
def host_page():
    return render_template("host.html")

@app.route("/join")
@app.route("/join/<code>")
def join_page(code=None):
    return render_template("player.html", prefill_code=code or "")

@app.route("/api/create_room", methods=["POST"])
def create_room():
    code = make_code()
    rooms[code] = GameRoom(code)
    return jsonify({"code": code, "music": MUSIC_URLS})

@app.route("/assets/images/<path:filename>")
def serve_image(filename):
    return send_from_directory(IMAGE_DIR, filename)

@app.route("/assets/music/<path:filename>")
def serve_music(filename):
    return send_from_directory(MUSIC_DIR, filename)


# ── Socket events ─────────────────────────────────────────────────────────────
@socketio.on("host_join")
def on_host_join(data):
    code = data.get("code", "").upper()
    if code not in rooms:
        emit("error", {"msg": "Room not found"}); return
    join_room(code)
    join_room(f"host_{code}")
    emit("room_state", rooms[code].public_state())

@socketio.on("player_join")
def on_player_join(data):
    code = data.get("code", "").upper().strip()
    name = (data.get("name") or "").strip()[:20] or "Anonymous"
    if code not in rooms:
        emit("error", {"msg": "Room not found — check your code!"}); return
    room = rooms[code]
    if room.state != GameRoom.LOBBY:
        emit("error", {"msg": "Game already in progress!"}); return
    sid = request.sid
    room.players[sid] = {"sid": sid, "name": name, "score": 0}
    join_room(code)
    join_room(f"player_{code}")
    emit("joined", {"code": code, "name": name})
    socketio.emit("room_state", room.public_state(), to=code)

@socketio.on("host_start")
def on_host_start(data):
    code = data.get("code", "").upper()
    if code not in rooms: return
    room = rooms[code]
    if not room.players:
        emit("error", {"msg": "Need at least 1 player!"}); return
    room.start_game()
    socketio.emit("room_state", room.public_state(), to=code)
    _push_topic(room)

@socketio.on("player_pick")
def on_player_pick(data):
    code    = data.get("code", "").upper()
    card_id = data.get("card_id", "")
    sid     = request.sid
    if code not in rooms: return
    room = rooms[code]
    if not room.submit_pick(sid, card_id):
        emit("error", {"msg": "Invalid pick"}); return
    emit("pick_confirmed", {"card_id": card_id, "auto": False})
    socketio.emit("room_state", room.public_state(), to=code)
    if room.state == GameRoom.REVEAL:
        _send_reveal(room)

@socketio.on("host_reveal")
def on_host_reveal(data):
    code = data.get("code", "").upper()
    if code not in rooms: return
    room = rooms[code]
    room.force_reveal()
    socketio.emit("room_state", room.public_state(), to=code)
    _send_reveal(room)

@socketio.on("host_resolve")
def on_host_resolve(data):
    code = data.get("code", "").upper()
    if code not in rooms: return
    room = rooms[code]
    room.resolve()
    socketio.emit("room_state", room.public_state(), to=code)
    socketio.emit("round_result", {
        "msg":        room.result_msg,
        "winner_sid": room.winner_sid,
        "scoreboard": room.scoreboard(),
    }, to=code)

@socketio.on("host_next_round")
def on_host_next_round(data):
    code = data.get("code", "").upper()
    if code not in rooms: return
    room = rooms[code]
    room.next_round()
    socketio.emit("room_state", room.public_state(), to=code)
    if room.state == GameRoom.PICKING:
        _push_topic(room)

@socketio.on("disconnect")
def on_disconnect():
    sid = request.sid
    for code, room in list(rooms.items()):
        if sid in room.players:
            name = room.players.pop(sid)["name"]
            room.picks.pop(sid, None)
            room.pick_times.pop(sid, None)
            socketio.emit("player_left",  {"name": name},         to=code)
            socketio.emit("room_state",   room.public_state(),    to=code)
            break


# ── Helpers ───────────────────────────────────────────────────────────────────
def _safe_cards(room):
    """Return topic cards without co2_g — value stays hidden during picking."""
    return [
        {k: v for k, v in ALL_CARDS[i].items() if k != "co2_g"}
        for i in room.cur_topic["ids"]
    ]

def _push_topic(room):
    cards   = _safe_cards(room)
    payload = {
        "topic":     room.cur_topic,
        "cards":     cards,
        "round_num": room.round_num,
        "total":     room.total_rounds,
        "timer_end": room.timer_end,
    }
    socketio.emit("new_topic",      payload, to=f"player_{room.code}")
    socketio.emit("host_new_topic", payload, to=f"host_{room.code}")

def _send_reveal(room):
    revealed = []
    for sid, cid in room.picks.items():
        p = room.players.get(sid)
        if not p:
            continue
        revealed.append({
            "sid":    sid,
            "name":   p["name"],
            "card":   ALL_CARDS.get(cid) if cid else None,
            "picked": bool(cid),
        })
    socketio.emit("reveal_picks", {
        "revealed": revealed,
        "topic":    room.cur_topic,
    }, to=room.code)


if __name__ == "__main__":
    import socket as _sock
    try:
        lip = _sock.gethostbyname(_sock.gethostname())
    except Exception:
        lip = "127.0.0.1"
    print(f"\n🌿 Carbon Clash v3")
    print(f"   Host  →  http://{lip}:5000")
    print(f"   Join  →  http://{lip}:5000/join")
    print(f"\n   Music files → assets/music/  (lobby / picking / reveal / result / winner)")
    print(f"   Card images → assets/images/ (01.png … 36.png)\n")
    socketio.run(app, host="0.0.0.0", port=5000, debug=False)