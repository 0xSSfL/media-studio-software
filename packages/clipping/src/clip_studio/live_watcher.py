#!/usr/bin/env python3
"""Smart Clip Studio live watcher.

Go-live poll -> max 3 recorders (yt-dlp, stream-copy HLS mpegts, restart
on session rotation = gap handling) + per-message uncapped chat
(Twitch anon IRC / Kick Pusher WS) -> chat-velocity triggers.
RAM gate, storage quota + rolling prune, heartbeat status.json.
Rights NONE internal only. No publishing/outreach/spending.
"""
import argparse, json, os, random, re, signal, socket, subprocess
import sys, threading, time, urllib.request
from collections import deque
from pathlib import Path

ROOT = Path(os.environ.get("CLIP_STUDIO_ROOT", "live-watcher-data"))
YTDLP = os.environ.get("YTDLP_PATH", "yt-dlp")
# Creator watchlist is operational config, supplied via a JSON file:
#   CLIP_STUDIO_CREATORS=/path/to/creators.json
# Format: [{"name": "example", "platform": "twitch|kick", "slug": "example"}]
# Kick chatroom_id is discovered at runtime when omitted.
_creators_file = os.environ.get("CLIP_STUDIO_CREATORS")
CREATORS = json.loads(Path(_creators_file).read_text()) if _creators_file else []
MAX_RECORDERS = 3
POLL_S = 60
QUOTA_BYTES = 20 * 1024**3          # per creator
PRUNE_AGE_S = 2 * 3600              # untriggered parts older than this go
RAM_MIN_AVAIL_MB = 400
PUSHER_KEY = os.environ.get("KICK_PUSHER_KEY", "")  # public client key; discovery POST refreshes
STOP = threading.Event()
STATE = {"started": None, "creators": {}}
LOCK = threading.Lock()

def now(): return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
def log(msg): print(f"[{now()}] {msg}", flush=True)

def http_json(url, timeout=15):
    last=None
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 clip-studio-watcher"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8", "ignore"))
        except Exception as e:
            last=e; time.sleep(2*(i+1))
    raise last

def http_text(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 clip-studio-watcher"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")

def mem_avail_mb():
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    return 9999

# ---------- go-live checks ----------
def twitch_live(slug):
    try:
        t = http_text(f"https://decapi.me/twitch/uptime/{slug}").strip()
        return not t.lower().startswith(("offline", "error")) and "not live" not in t.lower(), t[:80]
    except Exception as e:
        return False, f"check-err {e}"

def curl_json(url, post=None):
    cmd = ["curl","-s","-m","20","-A","Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131",
           "-H","Accept: application/json"]
    if post is not None:
        cmd += ["-X","POST","-H","Content-Type: application/json","-d",json.dumps(post)]
    out = subprocess.run(cmd+[url], capture_output=True, text=True, timeout=30).stdout
    return json.loads(out)

def kick_live(slug):
    try:
        d = curl_json(f"https://kick.com/api/v2/channels/{slug}")
        ls = d.get("livestream")
        return bool(ls), {"chatroom_id": (d.get("chatroom") or {}).get("id"),
                           "viewers": (ls or {}).get("viewer_count"),
                           "title": (ls or {}).get("session_title")}
    except Exception as e:
        return False, {"err": str(e)}

# ---------- velocity trigger ----------
class Velocity:
    def __init__(self, name, outdir):
        self.name, self.outdir = name, outdir
        self.times = deque(); self.windows = deque(maxlen=60); self.last_fire = 0
    def add(self, ts):
        self.times.append(ts)
        while self.times and self.times[0] < ts - 10: self.times.popleft()
    def tick(self, ts):
        n = len(self.times); self.windows.append(n)
        if len(self.windows) < 12 or ts - self.last_fire < 120: return
        med = sorted(self.windows)[len(self.windows)//2] or 1
        if n >= max(30, 3 * med):
            self.last_fire = ts
            rec = {"t": now(), "creator": self.name, "msgs_10s": n, "median_10s": med,
                   "window_start_offset_s": -120, "window_end_offset_s": 180}
            with open(self.outdir / "triggers.jsonl", "a") as f: f.write(json.dumps(rec) + "\n")
            log(f"TRIGGER {self.name} {n}/10s vs median {med}")

# ---------- chat: Twitch anon IRC (fixed) ----------
def twitch_chat(slug, outdir, vel, stats):
    # FIX 2026-12-26: raw IRC :6667 reset by peer on this box (and old code
    # broke on 20s recv timeout). Use Twitch WebSocket IRC :443, wait for
    # 001 before JOIN, buffer partial lines, PING on idle, reconnect backoff.
    try:
        from websockets.sync.client import connect
    except Exception as e:
        log(f"twitch chat unavailable: {e}"); return
    backoff = 5
    while not STOP.is_set():
        try:
            nick = f"justinfan{random.randint(10000,99999)}"
            with connect("wss://irc-ws.chat.twitch.tv:443", open_timeout=20) as ws:
                ws.send("CAP REQ :twitch.tv/tags twitch.tv/commands")
                ws.send("PASS SCHMOOPIIE"); ws.send(f"NICK {nick}")
                joined = False
                with open(outdir / "chat.jsonl", "a") as f:
                    while not STOP.is_set():
                        try: raw = ws.recv(timeout=30)
                        except TimeoutError:
                            ws.send("PING :tmi.twitch.tv"); continue
                        for line in str(raw).splitlines():
                            if line.startswith("PING"):
                                ws.send("PONG :tmi.twitch.tv")
                            elif " 001 " in line and not joined:
                                ws.send(f"JOIN #{slug}"); joined = True
                                log(f"chat twitch #{slug} joined as {nick}"); backoff = 5
                            elif "PRIVMSG" in line:
                                clean = line.split(" :",1)[-1] if line.startswith("@") else line
                                m = re.search(r"([^!]+)![^ ]+ PRIVMSG #\S+ :(.*)$", clean)
                                ts = time.time()
                                rec = {"t": now(), "ts": ts, "user": m.group(1) if m else "?",
                                       "msg": (m.group(2) if m else line)[:500]}
                                f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
                                vel.add(ts); stats["msgs"] = stats.get("msgs", 0) + 1
                                stats["last_msg"] = now()
        except Exception as e:
            log(f"chat twitch {slug} err {e}; reconnect {backoff}s")
            STOP.wait(backoff); backoff = min(backoff * 2, 120)

# ---------- chat: Kick Pusher WS ----------
def kick_chat(slug, chatroom_id, outdir, vel, stats):
    try:
        from websockets.sync.client import connect
    except Exception as e:
        log(f"kick chat unavailable: {e}"); return
    backoff = 5
    while not STOP.is_set():
        try:
            if not chatroom_id:
                _, info = kick_live(slug); chatroom_id = info.get("chatroom_id")
            if not chatroom_id: raise RuntimeError("no chatroom_id")
            # Kick rotates Pusher credentials; fetch current key/cluster
            key, cluster = PUSHER_KEY, "us2"
            try:
                cred = curl_json("https://web.kick.com/api/v1/realtime/connection",
                    post={"capabilities":{"accepted_providers":[{"provider":"pusher"}]}})
                d = cred.get("data") or cred
                cfg = d.get("config") or d.get("pusher") or d
                if isinstance(cfg, dict):
                    key = cfg.get("app_key") or cfg.get("key") or cfg.get("pusher_key") or key
                    cluster = cfg.get("cluster") or cfg.get("pusher_cluster") or cluster
                log(f"kick pusher creds key={str(key)[:6]}.. cluster={cluster} raw_keys={list(d)[:8]}")
            except Exception as e:
                log(f"kick cred fetch err {e}, fallback key/cluster")
            url = (f"wss://ws-{cluster}.pusher.com/app/{key}"
                   "?protocol=7&client=js&version=8.4.0&flash=false")
            with connect(url, open_timeout=20) as ws:
                ws.send(json.dumps({"event": "pusher:subscribe",
                                    "data": {"auth": "", "channel": f"chatrooms.{chatroom_id}.v2"}}))
                log(f"chat kick {slug} subscribed room {chatroom_id}"); backoff = 5
                with open(outdir / "chat.jsonl", "a") as f:
                    while not STOP.is_set():
                        try: raw = ws.recv(timeout=30)
                        except TimeoutError:
                            ws.send(json.dumps({"event": "pusher:ping", "data": {}})); continue
                        d = json.loads(raw)
                        if d.get("event") == "App\\Events\\ChatMessageEvent":
                            payload = json.loads(d.get("data") or "{}")
                            ts = time.time()
                            rec = {"t": now(), "ts": ts,
                                   "user": (payload.get("sender") or {}).get("username", "?"),
                                   "msg": (payload.get("content") or "")[:500]}
                            f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
                            vel.add(ts); stats["msgs"] = stats.get("msgs", 0) + 1
                            stats["last_msg"] = now()
        except Exception as e:
            log(f"chat kick {slug} err {e}; reconnect {backoff}s")
            chatroom_id = None; STOP.wait(backoff); backoff = min(backoff * 2, 120)

# ---------- recorder with gap handling ----------
def recorder(creator, outdir, stats):
    url = (f"https://www.twitch.tv/{creator['slug']}" if creator["platform"] == "twitch"
           else f"https://kick.com/{creator['slug']}")
    part = 0
    while not STOP.is_set():
        if mem_avail_mb() < RAM_MIN_AVAIL_MB:
            log(f"recorder {creator['name']} RAM gate {mem_avail_mb()}MB, wait 60s"); STOP.wait(60); continue
        part += 1
        stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
        out = str(outdir / f"part-{stamp}-{part:03d}.%(ext)s")
        fmt = ("bestvideo[height<=1080]+bestaudio/best[height<=1080]"
               if creator["platform"] == "twitch" else "best[height<=1080]")  # Kick merge lagged 0.26x
        cmd = [YTDLP, "--no-playlist", "--hls-use-mpegts", "--no-part",
               "-f", fmt, "-o", out, url]
        log(f"recorder {creator['name']} start part {part}")
        stats["recording"] = True; stats["part"] = part
        with open(outdir / "record.log", "a") as lf:
            p = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT)
            stats["pid"] = p.pid
            while p.poll() is None and not STOP.is_set(): STOP.wait(2)
            if STOP.is_set() and p.poll() is None:
                p.terminate()
                try: p.wait(timeout=10)
                except Exception: p.kill()
        stats["recording"] = False
        log(f"recorder {creator['name']} part {part} ended rc={p.returncode} (session rotation/gap -> restart)")
        prune(outdir)
        STOP.wait(10)  # gap bridge; next part continues archive

def prune(outdir):
    files = sorted(outdir.glob("part-*"), key=lambda p: p.stat().st_mtime)
    total = sum(p.stat().st_size for p in files); t = time.time()
    for p in files[:-1]:  # never delete newest (may be writing)
        if t - p.stat().st_mtime > PRUNE_AGE_S or total > QUOTA_BYTES:
            total -= p.stat().st_size; p.unlink(missing_ok=True); log(f"pruned {p.name}")

def write_status():
    with LOCK:
        STATE["heartbeat"] = now(); STATE["ram_avail_mb"] = mem_avail_mb()
        (ROOT / "status.json").write_text(json.dumps(STATE, indent=1))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-chat", type=int, default=0, help="chat-only test seconds (any live channel)")
    ap.add_argument("--once-poll", action="store_true")
    args = ap.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True)
    STATE["started"] = now()
    (ROOT / "watcher.pid").write_text(str(os.getpid()))

    if args.test_chat:
        # prove both chat routes on whoever is live; fall back to big channels
        threads = []
        for c in CREATORS + [{"name": "xqc-test", "platform": "twitch", "slug": "xqc"}]:
            outdir = ROOT / c["name"]; outdir.mkdir(exist_ok=True)
            vel, stats = Velocity(c["name"], outdir), {}
            if c["platform"] == "twitch":
                live, info = twitch_live(c["slug"]); log(f"poll {c['name']} live={live} {info}")
                th = threading.Thread(target=twitch_chat, args=(c["slug"], outdir, vel, stats), daemon=True)
            else:
                live, info = kick_live(c["slug"]); log(f"poll {c['name']} live={live} {info}")
                th = threading.Thread(target=kick_chat, args=(c["slug"], info.get("chatroom_id") or c.get("chatroom_id"), outdir, vel, stats), daemon=True)
            th.start(); threads.append((c["name"], stats, vel))
        end = time.time() + args.test_chat
        while time.time() < end:
            time.sleep(5)
            for n, st, vel in threads: vel.tick(time.time())
        STOP.set(); time.sleep(1)
        for n, st, vel in threads: log(f"TEST {n} msgs={st.get('msgs',0)} last={st.get('last_msg')}")
        return

    active = {}  # name -> stats
    while not STOP.is_set():
        for c in CREATORS:
            if c["platform"] == "twitch":
                live, info = twitch_live(c["slug"])
            else:
                live, info = kick_live(c["slug"])
            with LOCK:
                STATE["creators"][c["name"]] = {"live": live, "info": str(info)[:200],
                    "msgs": active.get(c["name"], {}).get("msgs", 0),
                    "recording": active.get(c["name"], {}).get("recording", False)}
            log(f"poll {c['name']} live={live}")
            if live and c["name"] not in active and len(active) < MAX_RECORDERS:
                outdir = ROOT / c["name"]; outdir.mkdir(exist_ok=True)
                vel, stats = Velocity(c["name"], outdir), {"msgs": 0}
                active[c["name"]] = stats; stats["vel"] = vel
                if c["platform"] == "twitch":
                    threading.Thread(target=twitch_chat, args=(c["slug"], outdir, vel, stats), daemon=True).start()
                else:
                    threading.Thread(target=kick_chat, args=(c["slug"], info.get("chatroom_id") or c.get("chatroom_id"), outdir, vel, stats), daemon=True).start()
                threading.Thread(target=recorder, args=(c, outdir, stats), daemon=True).start()
                log(f"LAUNCHED watcher lane {c['name']}")
            if c["name"] in active:
                active[c["name"]]["vel"].tick(time.time())
                prune(ROOT / c["name"])
        write_status()
        if args.once_poll: break
        STOP.wait(POLL_S)

if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *a: STOP.set())
    signal.signal(signal.SIGINT, lambda *a: STOP.set())
    main()
