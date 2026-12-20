"""The Telegram content studio: Stick Happens runs by itself, like the Roblox story bot; Telegram is for updates and
optional control.

Fully automatic (user, 2026-12-07, later): TWO videos a day, seven days a week. Each daily slot: 5 ranked ideas at
its idea time (09:00 and 14:00 UK) -> reply 1-5, "new", "skip" or send your own idea; no reply in 60 min = the
top-rated idea -> research + script -> production (the approved plane/cruise method, unchanged) -> automatic quality
gate (technical checks + an independent fact and creative review) -> PUBLIC upload at the slot's time (12:00 and
19:00 UK; a late video goes up when ready) -> the playable video + link in Telegram. The user explicitly authorised
automatic public publishing of routine videos within the limits. A video that fails the gate is never published:
one picture-only correction (no new narration, no credits), then it waits for the user.

Pure logic, no network of its own: it is given a store (store.py), a Telegram client (tg.py), an AI runner
(ai.py) and a dispatcher (starts GitHub workflows). The listener (listen.py) feeds it updates and clock ticks;
the production and publish workflows call its helpers to report back. Tests drive it with fakes (test_bot.py).

Safety rules built in (user, 2026-12-07):
- Only the authorised Telegram user (STUDIO_ADMIN_ID, default TELEGRAM_CHAT_ID) can do anything; others are ignored.
- Every update is processed once (update ids remembered); every button names the episode AND version it acts on and
  only works while the episode is in the state that button belongs to, so a double tap or an old button can never
  start a second production, upload or payment.
- Paid work (one narrator take) starts only inside the monthly credit cap (60,000 ElevenLabs credits (user, 2026-12-10), $0 cash) and
  only if the ElevenLabs account really has the credits; otherwise the slot is skipped and the user is told. The bot
  never raises a limit by itself.
- Automatic uploads only for real productions whose quality gate passed, never mock videos, test cards or
  unfinished work; one active production at a time; one upload per version (tag + state checks).
"""
import json
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
CFG = json.loads((Path(__file__).parent / "channels.json").read_text())
UK = ZoneInfo("Europe/London")

COMMANDS = [          # the visible menu (user, 2026-12-07, later); /ideas /queue /drafts /schedule /help still work
    ("status", "What's happening now"), ("pause", "Pause automatic production and publishing"),
    ("resume", "Resume automatic operation"), ("analytics", "Channel performance"),
    ("costs", "Credits and spending"), ("settings", "Schedule, limits, YouTube, advanced"),
]
REPLY_HELP = ('Reply in plain words: 1-5 to pick an idea, "new" for 5 fresh ones, "skip" to skip this video, or send '
              'your own idea ("Sam finds a mysterious map"). Finished videos that pass the checks publish themselves. For a video '
              'held back for you: "post", "schedule 6pm", "redo", "reject", or describe the changes.')
REDO_NOTE = ("Redo: make a better version. Fix the weakest moments you can find (QC notes, pacing, clarity, mute "
             "test, visuals timed to the voice); keep the approved story, narrator, characters and style.")
PICKS = {"1", "2", "3", "4", "5"}

STAGES = {"started": "Production started", "assets": "Assets prepared", "assembly": "Assembly underway",
          "ready": "Video ready"}

LIVE = ("researching", "script_ready", "queued", "producing", "review", "publish_confirm", "uploading", "scheduled")


def now_uk(clock):
    return datetime.fromtimestamp(clock(), UK)


def fmt_t(ts):
    return datetime.fromtimestamp(ts, UK).strftime("%a %d %b %H:%M") if ts else "-"


class Studio:
    def __init__(self, store, tg, admin_id, ai=None, dispatch=None, clock=time.time, channel=None, log=print):
        self.store, self.tg, self.ai, self.dispatch, self.clock, self.log = store, tg, ai, dispatch, clock, log
        self.admin = str(admin_id)
        self.cid = channel or CFG["default"]
        self.cfg = CFG["channels"][self.cid]
        self.prefix = self.cfg["telegram_prefix"]
        self.connector = None        # webauth.Connector inside the listener (iPhone YouTube connection)
        self.busy = lambda: False    # listener: True while the stickman bot reads the shared bot's replies

    # ------------------------------------------------------------------ state helpers
    def ch(self, st):
        from store import channel_state
        c = st["channels"].setdefault(self.cid, channel_state())
        for k, v in channel_state().items():
            c.setdefault(k, v)
        return c

    def setting(self, c, key):
        if key in c["settings"]:
            return c["settings"][key]
        sch = self.cfg["schedule"]
        defaults = {"slots": sch["slots"], "ideas_enabled": sch["ideas_enabled"],
                    "public_allowed": self.cfg["youtube"]["public_allowed"],
                    "credit_budget": self.cfg["budget"]["monthly_elevenlabs_credits"],
                    "usd_budget": self.cfg["budget"]["monthly_usd"], "test_mode": True,
                    "auto_pick": True, "script_approval": False, "auto_publish": True}
        return defaults[key]

    # ------------------------------------------------------------------ the two daily slots
    def slot_time(self, c, k, date, key="publish"):
        """Timestamp of slot k's idea or publish time on a date ("YYYY-MM-DD", UK)."""
        slots = self.setting(c, "slots")
        if k is None or k >= len(slots):
            return None
        hh, mm = map(int, slots[k][key].split(":"))
        d = datetime.strptime(date, "%Y-%m-%d")
        return int(datetime(d.year, d.month, d.day, hh, mm, tzinfo=UK).timestamp())

    def publish_time(self, c, eid):
        """When a finished video goes public: its slot's time if that is still ahead and free; a late video goes up
        now (None); a video without a slot, or whose slot another video holds, takes the next free publish time.
        Never two videos at the same time."""
        e = c["episodes"][eid]
        soon = self.clock() + 900
        taken = {x.get("publish_target") for x in c["episodes"].values()
                 if x["id"] != eid and x["status"] in ("uploading", "scheduled") and x.get("publish_target")}
        pref = e.get("slot_target")
        if pref and pref not in taken:
            return pref if pref > soon else None
        start = now_uk(self.clock)
        cands = sorted(t for d in range(4) for k in range(len(self.setting(c, "slots")))
                       for t in [self.slot_time(c, k, (start + timedelta(days=d)).strftime("%Y-%m-%d"))]
                       if t > max(soon, pref or 0) and t not in taken)
        return cands[0] if cands else None

    def credits_short(self, c, need):
        """Why `need` credits can't be spent now (the monthly cap or the real ElevenLabs balance), or None."""
        spent, cap = self.month_credits(c), self.setting(c, "credit_budget")
        if cap is not None and spent + need > cap:
            return (f"~{need:,} credits would pass the monthly cap ({spent:,} of {cap:,} used this month; the bot "
                    f"never raises it by itself)")
        el = c.get("elevenlabs") or {}
        if el.get("remaining") is not None and el.get("at", 0) > self.clock() - 12 * 3600 and el["remaining"] < need:
            return (f"the ElevenLabs account has {el['remaining']:,} credits left and this needs ~{need:,} (the "
                    f"stickman bot uses the same account)")
        return None

    def today_note(self, c):
        """Ideas for the second slot must differ from the day's first video."""
        today = now_uk(self.clock).strftime("%Y-%m-%d")
        titles = [e["title"] for e in c["episodes"].values()
                  if datetime.fromtimestamp(e.get("created", 0), UK).strftime("%Y-%m-%d") == today
                  and e["status"] not in ("rejected", "cancelled")]
        return ("Today's other video is: " + "; ".join(titles) + ". Make all 5 clearly different topics (different "
                "setting, kind of danger and kind of science).") if titles else ""

    def next_slot_text(self, c):
        now = self.clock()
        for d in range(2):
            day = (now_uk(self.clock) + timedelta(days=d)).strftime("%Y-%m-%d")
            for k in range(len(self.setting(c, "slots"))):
                t = self.slot_time(c, k, day, "ideas")
                if t > now:
                    return fmt_t(t)
        return ""

    def month_credits(self, c):
        month = now_uk(self.clock).strftime("%Y-%m")
        return sum(x.get("credits", 0) for x in c["ledger"] if x["month"] == month)

    def next_id(self, c, kind):
        c["counter"] += 1
        return f"{kind}{c['counter']}"

    def event(self, ep, text):
        ep.setdefault("history", []).append([int(self.clock()), text])

    def txn(self, fn, msg):
        """Run fn(state, channel, out) in one transaction; then send the outbox (never inside the transaction,
        so a retried transaction can't send twice)."""
        out = []
        res = self.store.transact(lambda st: fn(st, self.ch(st), out), msg)
        self.flush(out)
        return res

    def flush(self, out):
        for item in out:
            kind = item[0]
            try:
                if kind == "send":
                    _, text, buttons, after = (item + (None,))[:4]
                    m = self.tg.send(self.admin, f"{self.prefix}\n{text}", buttons)
                    if after and m:
                        self.store.transact(lambda st, mid=m["message_id"], f=after: f(self.ch(st), mid),
                                            "studio: message id")
                elif kind == "file":
                    _, ftype, path, caption, buttons = item
                    self.tg.send_file(self.admin, ftype, path, f"{self.prefix}\n{caption}", buttons)
                elif kind == "drop":
                    self.tg.drop_buttons(self.admin, item[1])
                elif kind == "dispatch":
                    if self.dispatch:
                        self.dispatch(item[1], item[2])
                    else:
                        self.log(f"(no dispatcher) would start {item[1]} {item[2]}")
            except Exception as e:                       # one failed send must not lose the others
                self.log(f"outbox {kind} failed: {type(e).__name__}: {e}")

    # ------------------------------------------------------------------ entry point
    def handle(self, upd):
        uid = upd.get("update_id")
        cb = upd.get("callback_query")
        msg = upd.get("message") or {}
        frm = str((cb or msg).get("from", {}).get("id", ""))
        if frm != self.admin:
            chat = str((cb or {}).get("message", {}).get("chat", {}).get("id", "") or msg.get("chat", {}).get("id", ""))
            self.log("ignored an update from an unauthorised user" + (
                " in the authorised chat (TELEGRAM_CHAT_ID is a group? set the repo variable STUDIO_ADMIN_ID to "
                "your own user id)" if chat == self.admin else ""))
            if cb:
                self.tg.answer(cb["id"], "Not authorised.")
            return
        if cb:
            self.tg.answer(cb["id"])

        def fresh(st):
            if uid in st["seen_updates"]:
                return False
            st["seen_updates"] = (st["seen_updates"] + [uid])[-500:]
            return True

        if uid is not None and not self.store.transact(fresh, "studio: update seen"):
            return
        if cb:
            self.on_button(cb.get("data", ""), cb.get("message", {}).get("message_id"))
        elif msg.get("text"):
            self.on_text(msg["text"].strip())

    # ------------------------------------------------------------------ text and commands
    def on_text(self, text):
        if text.startswith("/"):
            cmd = text[1:].split()[0].split("@")[0].lower()
            arg = text[len(cmd) + 1:].strip()
            self.store.transact(lambda st: st.__setitem__("pending_input", None), "studio: clear input")
            fn = getattr(self, f"cmd_{cmd}", None)
            return fn(arg) if fn else self.cmd_help("")
        pend = self.store.load().get("pending_input")
        if pend:
            return self.on_input(pend, text)
        self.on_reply(text)

    # ------------------------------------------------------------------ plain replies (the Roblox bot's way)
    def on_reply(self, text):
        t = text.strip().lower().strip(" .!#'\"")
        c = self.ch(self.store.load())
        batch = open_batch(c)
        if t in ("menu", "help", "start", "hi", "hello", "?"):
            return self.cmd_start("")
        if t in PICKS:
            if not batch:
                return self.flush([("send", "No idea list is open right now. /ideas for 5 new ones.", None)])
            n = int(t)
            if n > len(batch["ids"]):
                return self.flush([("send", f"Reply 1-{len(batch['ids'])}, \"new\" or \"skip\".", None)])
            return self.pick(batch["id"], batch["ids"][n - 1], f"you picked #{n}")
        if t in ("new", "more", "new ideas"):
            return self.new_ideas()
        if t in ("skip", "no video", "skip today"):
            return self.skip_today()
        ready = [e for e in c["episodes"].values() if e["status"] == "script_ready"]
        if ready and t in ("approve", "go", "yes", "produce", "ok"):
            e = max(ready, key=lambda e: e["scripts"][-1].get("created", 0))
            return self.script_button("ok", e["id"], len(e["scripts"]), None)
        e = reviewing(c)
        word = t.split()[0] if t else ""
        if e:
            v = len(e["videos"])
            if t in ("post", "publish", "post it", "post now"):
                return self.post_now(e["id"], v)
            if t in ("post private", "upload private", "private"):
                return self.post_now(e["id"], v, private=True)
            if word == "schedule":
                ts = parse_when(t[len("schedule"):], self.clock)
                if not ts:
                    return self.flush([("send", 'I couldn\'t read that time. Try "schedule 6pm", "schedule tomorrow '
                                                '9am" or "schedule 2026-12-24 18:00" (UK time).', None)])
                return self.schedule(e["id"], v, ts)
            if t in ("redo", "redo it", "again"):
                return self.request_changes(e["id"], v, REDO_NOTE, "video_changes")
            if t in ("reject", "discard", "delete", "bin it"):
                return self.video_button("rej", e["id"], v, None)
        elif t in ("post", "publish", "redo", "reject") or word == "schedule":
            return self.flush([("send", "No finished video is waiting for a decision. /status shows what's going on.",
                                None)])
        if looks_like_idea(text) or not e:
            if len(t.split()) < 3 and not looks_like_idea(text):
                return self.flush([("send", REPLY_HELP, None)])
            return self.custom_idea(re.sub(r"(?i)^\s*idea\s*:\s*", "", text.strip()))
        self.flush([("send", f"✍ Changes for \"{e['title']}\": {text[:200]}", None)])
        return self.request_changes(e["id"], len(e["videos"]), text, "video_changes")

    def custom_idea(self, text):
        def f(st, c, out):
            iid = self.next_id(c, "i")
            c["ideas"][iid] = {"id": iid, "title": text[:120], "hook": "", "concept": "Your own idea.",
                               "why": "", "visuals": "", "cost": "", "status": "offered", "own": True,
                               "created": int(self.clock())}
            b = open_batch(c)
            if b:                                  # your idea takes this slot's place (like the Roblox bot)
                b["closed"] = "own idea"
                for i in b["ids"]:
                    if c["ideas"][i]["status"] == "offered":
                        c["ideas"][i]["status"] = "skipped"
                c["ideas"][iid].update(slot=b.get("slot"), date=b.get("date"))
            return iid
        iid = self.txn(f, "studio: custom idea")
        return self.select_idea(iid, "your own idea")

    def pick(self, bid, iid, how):
        def f(st, c, out):
            b = next((b for b in reversed(c["batches"]) if b["id"] == bid), None)
            if not b or b.get("closed"):
                out.append(("send", "That idea list is already handled.", None))
                return False
            b["closed"] = how
            for i in b["ids"]:
                if i != iid and c["ideas"][i]["status"] == "offered":
                    c["ideas"][i]["status"] = "skipped"
            return True
        if self.txn(f, "studio: pick"):
            self.select_idea(iid, how)

    def new_ideas(self):
        def f(st, c, out):
            b = open_batch(c)
            if b:
                b["closed"] = "new"
                for i in b["ids"]:
                    if c["ideas"][i]["status"] == "offered":
                        c["ideas"][i]["status"] = "skipped"
                return b.get("slot"), b.get("date")
            return None, None
        slot, date = self.txn(f, "studio: new ideas")
        self.request_ideas("new", slot=slot, date=date)

    def skip_today(self):
        def f(st, c, out):
            b = open_batch(c)
            if b:
                b["closed"] = "skip"
                for i in b["ids"]:
                    if c["ideas"][i]["status"] == "offered":
                        c["ideas"][i]["status"] = "skipped"
            nxt = self.next_slot_text(c)
            out.append(("send", "OK, no video for this slot. 👍" + (f" Next ideas: {nxt}." if nxt else ""), None))
        self.txn(f, "studio: skip today")

    def post_now(self, eid, v, private=False):
        """The user's "post" for this exact version is the publish approval (no second confirmation)."""
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e or len(e["videos"]) != v or e["status"] not in ("review", "draft", "publish_confirm"):
                out.append(("send", "That video isn't waiting to be posted.", None))
                return
            vid = e["videos"][-1]
            if vid.get("mock"):
                out.append(("send", "That's a test-mode video (the cruise video you publish yourself): not uploaded.",
                            None))
                return
            if not c.get("youtube_channel"):
                out.append(("send", "YouTube isn't connected: /settings -> 📱 Connect YouTube.", None))
                return
            public = self.setting(c, "public_allowed") and not private
            if not public and not private:
                out.append(("send", "Public posting is switched off: /settings -> 🔍 Unlisted visibility test, then "
                                    "🌍 Allow public publishing. Or reply \"post private\" to upload it privately.",
                            None))
                return
            e["approvals"].append({"kind": "publish", "version": v, "at": int(self.clock()),
                                   "privacy": "public" if public else "private"})
            e["status"] = "uploading"
            self.event(e, f"posted v{v} ({'public' if public else 'private'})")
            out.append(("dispatch", "c2-studio-publish.yml",
                        {"ep": eid, "version": str(v), "action": "publish" if public else "private"}))
            out.append(("send", f"📤 Uploading \"{vid.get('title', e['title'])}\" to "
                                f"{c['youtube_channel']['title']} ({'public' if public else 'private'}). "
                                f"I'll send the link.", None))
        self.txn(f, "studio: post")

    def cmd_start(self, _):
        st = self.store.load()
        c = self.ch(st)
        n_rev = sum(1 for e in c["episodes"].values() if e["status"] == "review")
        n_scr = sum(1 for e in c["episodes"].values() if e["status"] == "script_ready")
        act = c["episodes"].get(c["active"]) if c["active"] else None
        lines = [f"Main menu: {self.cfg['name']}{'  (production PAUSED)' if c['paused'] else ''}",
                 f"Producing: {act['title']} ({act.get('stage') or 'starting'})" if act else "Producing: nothing",
                 f"Queue: {len(c['queue'])} · videos waiting for you: {n_rev}" +
                 (f" · scripts waiting: {n_scr}" if n_scr else ""), "", REPLY_HELP]
        self.flush([("send", "\n".join(lines), MENU)])

    def cmd_help(self, _):
        txt = "\n".join(f"/{c} - {d}" for c, d in COMMANDS) + "\n\n" + REPLY_HELP
        txt += ("\n\nHow it works: two videos a day. 5 ideas at each idea time -> you pick (or the top one after "
                "60 min) -> research, script and production run by themselves within your monthly limits -> "
                "quality and fact checks -> public on YouTube at the slot's time, and the video + link come here. "
                "A video that fails the checks is never published. /pause stops everything automatic.")
        self.flush([("send", txt, MENU)])

    def cmd_ideas(self, _):
        self.request_ideas(reason="asked")

    def cmd_custom(self, _):
        self.store.transact(lambda st: st.__setitem__("pending_input", {"kind": "custom"}), "studio: wait custom")
        self.flush([("send", "Send your own idea in one message (for example: Sam hears a strange noise "
                             "at night). /start to cancel.", None)])

    def cmd_queue(self, _):
        c = self.ch(self.store.load())
        if not c["queue"]:
            return self.flush([("send", "The production queue is empty.", MENU)])
        rows, lines = [], ["Production queue (top = next):"]
        for i, eid in enumerate(c["queue"]):
            e = c["episodes"][eid]
            lines.append(f"{i + 1}. {e['title']} ({e['status']})")
            rows.append([(f"⬆ {i + 1}", f"q:up:{eid}"), ("⏫ top", f"q:top:{eid}"), ("⬇", f"q:down:{eid}"),
                         ("✖ remove", f"q:rm:{eid}")])
        self.flush([("send", "\n".join(lines), rows)])

    def cmd_status(self, _):
        st = self.store.load()
        c = self.ch(st)
        lines = ["Studio status" + ("  (production PAUSED)" if c["paused"] else "")]
        if c["active"]:
            e = c["episodes"][c["active"]]
            lines.append(f"Producing: {e['title']} v{len(e['videos']) + 1}, stage: {e.get('stage', 'starting')} "
                         f"(since {fmt_t(e.get('stage_at'))})")
            if e.get("run_url"):
                lines.append(e["run_url"])
        else:
            lines.append("Producing: nothing")
        jobs = [j for j in st["jobs"].values() if j["status"] in ("queued", "running")]
        for j in jobs:
            lines.append(f"Working on: {j['kind']} {j.get('ep') or ''} ({j['status']})")
        lines.append(f"Queue: {len(c['queue'])}")
        for e in c["episodes"].values():
            if e["status"] in ("review", "script_ready", "uploading", "scheduled", "publish_confirm"):
                extra = (f" (public at {fmt_t(e['youtube']['publish_at'])})" if e["status"] == "scheduled" and
                         e["youtube"].get("publish_at") else "")
                lines.append(f"- {e['title']}: {e['status']}{extra}")
        today = now_uk(self.clock).strftime("%Y-%m-%d")
        lines.append("\nToday's slots (UK):")
        for k, sl in enumerate(self.setting(c, "slots")):
            ep = next((e for e in c["episodes"].values() if e.get("slot") == k and
                       datetime.fromtimestamp(e.get("created", 0), UK).strftime("%Y-%m-%d") == today), None)
            state = (f"{ep['title']} ({ep['status']})" if ep else
                     "ideas sent / done" if c.get("slots_done", {}).get(str(k)) == today else "waiting")
            lines.append(f"{k + 1}. ideas {sl['ideas']}, public {sl['publish']}: {state}")
        self.flush([("send", "\n".join(lines), MENU)])

    def cmd_review(self, _):
        c = self.ch(self.store.load())
        eps = [e for e in c["episodes"].values() if e["status"] in ("review", "script_ready", "publish_confirm")]
        if not eps:
            return self.flush([("send", "Nothing is waiting for your approval.", MENU)])
        out = []
        for e in eps:
            out.append(("send",) + (self.script_msg(e) if e["status"] == "script_ready" else self.video_msg(e)))
        self.flush(out)

    def cmd_drafts(self, _):
        c = self.ch(self.store.load())
        saved = [i for i in c["ideas"].values() if i["status"] == "saved"]
        eps = [e for e in c["episodes"].values() if e["status"] in ("saved", "draft", "script_failed")]
        if not saved and not eps:
            return self.flush([("send", "No saved ideas, scripts or draft videos.", MENU)])
        rows, lines = [], ["Saved for later:"]
        for i in saved:
            lines.append(f"💡 {i['title']}")
            rows.append([(f"▶ {i['title'][:28]}", f"i:sel:{i['id']}"), ("✖", f"i:drop:{i['id']}")])
        for e in eps:
            kind = {"draft": "🎬 draft video", "script_failed": "⚠ script failed (Retry)"}.get(e["status"], "📝 script")
            lines.append(f"{kind}: {e['title']}")
            rows.append([(f"▶ {e['title'][:28]}", f"e:open:{e['id']}"), ("✖", f"e:drop:{e['id']}")])
        self.flush([("send", "\n".join(lines), rows)])

    def cmd_schedule(self, _):
        c = self.ch(self.store.load())
        eps = sorted([e for e in c["episodes"].values() if e["status"] == "scheduled"],
                     key=lambda e: e["youtube"].get("publish_at", 0))
        if not eps:
            return self.flush([("send", "No scheduled publications.", MENU)])
        rows, lines = [], ["Scheduled publications (UK time):"]
        for e in eps:
            lines.append(f"{fmt_t(e['youtube']['publish_at'])}  {e['title']}")
            v = len(e["videos"])
            rows.append([(f"🕒 change {e['title'][:20]}", f"v:sch:{e['id']}:{v}")])
        self.flush([("send", "\n".join(lines), rows)])

    def cmd_analytics(self, _):
        c = self.ch(self.store.load())
        pub = [e for e in c["episodes"].values() if e.get("youtube", {}).get("video_id")]
        lines = ["Channel performance (only what YouTube's APIs report; nothing estimated):"]
        for e in pub:
            a = e.get("analytics", {})
            last = a.get(max(a, key=lambda k: a[k].get("at", 0))) if a else None
            lines.append(f"- {e['title']}: " + (fmt_stats(last) if last else "no report yet"))
        if not pub:
            lines.append("No videos uploaded by the studio yet.")
        self.flush([("send", "\n".join(lines), [[("🔄 Fetch fresh numbers", "a:now")]])])

    def cmd_bank(self, arg):
        """The story bank (owner 2026-12-16): /bank = numbers; /bank approve s3 s7 = into the production reserve;
        /bank reject s4 = out. Approving the first batch also lets later scripts that pass the gate in by themselves."""
        import storyroom
        words = arg.split()
        act, ids = (words[0].lower(), [w.strip(",") for w in words[1:]]) if words else ("", [])

        def f(st, c, out):
            out.clear()
            b = storyroom.bank_of(c)
            if act == "room" and ids and ids[0].lower() in ("on", "off"):
                b["room_off"] = ids[0].lower() == "off"
                out.append(("send", "⏸ " + storyroom.ROOM_OFF if b["room_off"] else
                            "▶️ Story room back on: the next test/replenish batch may run.", None))
            if act in ("approve", "reject") and ids:
                done, bad = [], []
                for i in ids:
                    x = b["items"].get(i)
                    if not x or x["status"] not in ("review", "approved", "concept"):
                        bad.append(i)
                        continue
                    if act == "approve" and not x.get("script"):
                        bad.append(i)
                        continue
                    x["status"] = "approved" if act == "approve" else "rejected"
                    x["by_owner"] = int(self.clock())
                    done.append(i)
                if act == "approve" and done:
                    b["auto_approve"] = True
                out.append(("send", f"{'✅ Approved' if act == 'approve' else '❌ Rejected'}: {' '.join(done) or 'none'}"
                            + (f" (not found or not ready: {' '.join(bad)})" if bad else "")
                            + (". They go into production from the next idea slot; later scripts that pass the story "
                               "gate join the reserve by themselves." if act == "approve" and done else ""), None))
            cnt = storyroom.counts(b)
            out.append(("send", f"🗂 Story bank: {cnt.get('approved', 0)} approved scripts (target "
                                f"{storyroom.TARGET_SCRIPTS}), {cnt.get('review', 0)} waiting for you, "
                                f"{cnt.get('concept', 0)} unused concepts (target {storyroom.TARGET_CONCEPTS}), "
                                f"{cnt.get('used', 0)} used, {cnt.get('rejected', 0)} rejected."
                                + f" {storyroom.counts(b).get('manual', 0)} submitted by you (/script)."
                                + (" Story room SUSPENDED (/bank room on to restart)." if b.get("room_off") else "")
                                + ("" if b.get("auto_approve") else " Automatic use starts once you approve the first batch."),
                        None))
        self.txn(f, f"studio: bank {act} {' '.join(ids)}".strip())

    def cmd_script(self, arg):
        """Manual script submission (owner 2026-12-20): '/script Title' + new line + the narration. Saved in the story
        bank as 'manual' (never auto-produced); Claude turns it into storyboard + animation and explains any change.
        /script = how to + the submitted list; /script s21 = show one."""
        import storyroom
        lines = [x for x in arg.splitlines()]
        first = lines[0].strip() if lines else ""

        def f(st, c, out):
            out.clear()
            b = storyroom.bank_of(c)
            mine = [x for x in b["items"].values() if x.get("source") == "owner"]
            if first and len(lines) == 1 and first in b["items"] and b["items"][first].get("source") == "owner":
                x = b["items"][first]
                out.append(("send", f"📝 {x['id']} \"{x['title']}\" ({x.get('words')} words)\n\n{x['script']['narration']}",
                            None))
                return
            body = "\n".join(lines[1:]).strip()
            if not first or not body:
                out.append(("send", "📝 Send a script like this (one message):\n/script The title\nThe narration, "
                                    "exactly as it should be spoken. Optional [tense] style voice tags.\n\n"
                                    "It is saved in the story bank as yours (never produced automatically). Claude "
                                    "turns it into storyboard and animation and explains any change before making it."
                            + ("\n\nSubmitted: " + ", ".join(f"{x['id']} {x['title'][:30]}" for x in mine)
                               if mine else ""), None))
                return
            sid, words = storyroom.manual_script(b, first[:120], body, int(self.clock()))
            secs = round(words / 155 * 60)
            out.append(("send", f"📝 Saved as {sid}: \"{first[:120]}\", {words} words, about {secs} s at the "
                                f"narrator's natural pace. Production stays paused; nothing is voiced, rendered or "
                                f"published without you." + ("" if 120 <= words <= 175 else
                                                              " Note: 55-65 s needs about 140-165 words."), None))
        self.txn(f, "studio: owner script")

    def cmd_costs(self, _):
        c = self.ch(self.store.load())
        month = now_uk(self.clock).strftime("%Y-%m")
        led = c["ledger"]
        m_cr = sum(x.get("credits", 0) for x in led if x["month"] == month)
        m_usd = sum(x.get("usd", 0) for x in led if x["month"] == month)
        lines = [f"Spending this month ({month}): ${m_usd:.2f} cash, {m_cr:,} ElevenLabs credits "
                 f"(cap ${self.setting(c, 'usd_budget')} / {self.setting(c, 'credit_budget'):,} credits)"]
        by_ep = {}
        for x in led:
            by_ep.setdefault(x.get("ep", "-"), [0, 0.0])
            by_ep[x.get("ep", "-")][0] += x.get("credits", 0)
            by_ep[x.get("ep", "-")][1] += x.get("usd", 0)
        for eid, (cr, usd) in by_ep.items():
            t = c["episodes"].get(eid, {}).get("title", eid)
            lines.append(f"- {t}: {cr:,} credits, ${usd:.2f}")
        months = sorted({x["month"] for x in led})
        for mo in months[-6:]:
            lines.append(f"{mo}: {sum(x.get('credits', 0) for x in led if x['month'] == mo):,} credits, "
                         f"${sum(x.get('usd', 0) for x in led if x['month'] == mo):.2f}")
        el = c.get("elevenlabs") or {}
        if el.get("remaining") is not None:
            lines.append(f"ElevenLabs account (shared with the stickman bot): {el['remaining']:,} of "
                         f"{el.get('limit', 0):,} credits left" + (f", resets {fmt_t(el['reset'])}" if el.get("reset")
                                                                   else "") + f" (checked {fmt_t(el['at'])})")
        elif el.get("error"):
            lines.append(f"ElevenLabs balance: not readable ({el['error'][:120]}); the monthly cap still applies.")
        takes = [x["credits"] for x in led if x.get("credits")]
        per = int(sum(takes) / len(takes)) if takes else 800
        left = max(0, self.setting(c, "credit_budget") - m_cr)
        lines.append(f"A video takes ~{per:,} credits: {left // per} more fit in this month's cap. Two a day for a "
                     f"month (~60 videos) needs ~{per * 60:,} credits.")
        lines.append("Free: plates (CPU generator), rendering (GitHub Actions, public repo), Claude (your plan).")
        self.flush([("send", "\n".join(lines), [[("🔄 Check ElevenLabs balance", "s:bal")]])])

    def cmd_settings(self, _):
        c = self.ch(self.store.load())
        on = self.setting(c, "ideas_enabled")
        pub = self.setting(c, "public_allowed")
        slots = ", ".join(f"ideas {x['ideas']} -> public {x['publish']}" for x in self.setting(c, "slots"))
        txt = (f"Settings ({self.cfg['name']})\n"
               f"Daily videos: {'on' if on else 'off'}: {slots} (UK time)\n"
               f"Monthly caps: {self.setting(c, 'credit_budget'):,} ElevenLabs credits, ${self.setting(c, 'usd_budget')}\n"
               f"Public publishing through the API: {'allowed' if pub else 'off (private uploads only)'}\n"
               f"YouTube: {yt_line(c)}\n"
               f"Test mode: {'ON (productions are mock runs on an existing video: nothing spent, nothing uploaded)' if self.setting(c, 'test_mode') else 'off (real productions)'}")
        auto, appr = self.setting(c, "auto_pick"), self.setting(c, "script_approval")
        apub = self.setting(c, "auto_publish")
        txt += (f"\nAuto-publish after the checks: {'on' if apub else 'off (every video waits for your post)'}"
                f"\nAuto-pick after 60 min: {'on' if auto else 'off'}\n"
                f"Script approval before production: {'on' if appr else 'off (straight on within the caps)'}\n"
                f"Credits used this month: {self.month_credits(c):,}")
        rows = [[("🕘 Change times", "s:time"), (("🔕 Daily videos off" if on else "🔔 Daily videos on"), "s:ideas")],
                [(("🤖 Auto-pick: turn off" if auto else "🤖 Auto-pick: turn on"), "s:auto"),
                 (("🌍 Auto-publish: turn off" if apub else "🌍 Auto-publish: turn on"), "s:autopub")],
                [(("📝 Script OK: turn off" if appr else "📝 Ask me before producing"), "s:appr"),
                 ("💡 Ideas now", "m:ideas")],
                [("📋 Queue", "m:queue"), ("🗂 Drafts", "m:drafts"), ("🕒 Scheduled", "m:schedule")],
                [("💷 Change credit cap", "s:cap"), ("💷 Spending", "m:costs")],
                [(("🎬 Real productions" if self.setting(c, "test_mode") else "🧪 Test mode"), "s:test"),
                 ("✖ Cancel a production", "m:cancel")],
                [("📱 Connect YouTube", "y:connect"), ("🔗 Check connection", "y:check")]]
        if c.get("youtube_channel"):
            rows.append([("🔒 Private test upload", "y:test")])
        if c.get("private_test_ok"):
            rows.append([("🔍 Unlisted visibility test", "y:pubcheck")])
            rows.append([(("🔒 Private uploads only" if pub else "🌍 Allow public publishing"), "s:pub")])
        self.flush([("send", txt, rows)])

    def cmd_pause(self, _):
        def f(st, c, out):
            c["paused"] = True
            out.append(("send", "⏸ Paused: no idea lists, auto-picks, productions or automatic uploads start. A "
                                "production already running finishes, and its video waits for you. /resume to "
                                "continue.", MENU))
        self.txn(f, "studio: pause")

    def cmd_resume(self, _):
        def f(st, c, out):
            c["paused"] = False
            nxt = self.next_slot_text(c)
            out.append(("send", "▶ Resumed: automatic ideas, production and publishing are back on." +
                        (f" Next ideas: {nxt}." if nxt else ""), MENU))
        self.txn(f, "studio: resume")
        self.tick()

    def cmd_cancel(self, _):
        c = self.ch(self.store.load())
        eps = [e for e in c["episodes"].values() if e["status"] in ("queued", "producing", "researching", "scheduled")]
        if not eps:
            return self.flush([("send", "Nothing to cancel.", MENU)])
        rows = [[(f"✖ {e['title'][:30]} ({e['status']})", f"x:ask:{e['id']}")] for e in eps]
        self.flush([("send", "Which production should stop?", rows)])

    # ------------------------------------------------------------------ free-text answers
    def on_input(self, pend, text):
        kind = pend["kind"]
        self.store.transact(lambda st: st.__setitem__("pending_input", None), "studio: input used")
        if kind == "custom":
            def f(st, c, out):
                iid = self.next_id(c, "i")
                c["ideas"][iid] = {"id": iid, "title": text[:120], "hook": "", "concept": "Your own idea.",
                                   "why": "", "visuals": "", "cost": "", "status": "offered", "own": True,
                                   "created": int(self.clock())}
                return iid
            iid = self.txn(f, "studio: custom idea")
            return self.select_idea(iid)
        if kind in ("script_changes", "video_changes"):
            return self.request_changes(pend["ep"], pend["v"], text, kind)
        if kind in ("title", "desc"):
            def f(st, c, out):
                e = c["episodes"][pend["ep"]]
                vid = e["videos"][-1]
                vid["title" if kind == "title" else "description"] = text[:100 if kind == "title" else 4500]
                self.event(e, f"{kind} edited")
                out.append(("send",) + self.video_msg(e))
            return self.txn(f, f"studio: edit {kind}")
        if kind == "schedule":
            ts = parse_when(text, self.clock)
            if not ts:
                self.store.transact(lambda st: st.__setitem__("pending_input", pend), "studio: wait again")
                return self.flush([("send", "I couldn't read that time. Use e.g. 2026-12-09 18:00 or tomorrow 18:00 "
                                            "(UK time).", None)])
            return self.schedule(pend["ep"], pend["v"], ts)
        if kind == "ideas_time":
            slots = parse_slots(text)
            if not slots:
                return self.flush([("send", "Please send pairs of times in order, idea time then publish time "
                                            "(at least 2 hours later), e.g.: 09:00 12:00 14:00 19:00", None)])

            def f(st, c, out):
                c["settings"]["slots"] = slots
                out.append(("send", "Daily videos: " + ", ".join(f"ideas {x['ideas']} -> public {x['publish']}"
                                                                 for x in slots) + " (UK time).", MENU))
            return self.txn(f, "studio: slot times")
        if kind == "cap":
            if not text.replace(",", "").isdigit():
                return self.flush([("send", "Please send a whole number of credits, e.g. 10000.", None)])

            def f(st, c, out):
                c["settings"]["credit_budget"] = int(text.replace(",", ""))
                out.append(("send", f"Monthly ElevenLabs cap set to {int(text.replace(',', '')):,} credits.", MENU))
            return self.txn(f, "studio: credit cap")

    # ------------------------------------------------------------------ buttons
    def on_button(self, data, msg_id):
        p = data.split(":")
        k = p[0]
        if k == "m":
            return getattr(self, f"cmd_{p[1]}")("")
        if k == "i":
            return self.idea_button(p[1], p[2] if len(p) > 2 else "", msg_id)
        if k == "s":
            return self.settings_button(p[1])
        if k == "q":
            return self.queue_button(p[1], p[2])
        if k == "x":
            return self.cancel_button(p[1], p[2])
        if k == "e":
            return self.episode_button(p[1], p[2])
        if k == "y":
            return self.youtube_button(p[1], p[2] if len(p) > 2 else "")
        if k == "a":
            return self.analytics_now()
        if k in ("sc", "v"):
            return self.ep_button(k, p[1], p[2], int(p[3]), msg_id)

    # --- ideas
    def request_ideas(self, reason="asked", note="", slot=None, date=None):
        def f(st, c, out):
            if any(j["kind"] == "ideas" and j["status"] in ("queued", "running") for j in st["jobs"].values()):
                out.append(("send", "Already thinking of ideas, they'll arrive in a few minutes.", None))
                return
            jid = f"ideas-{int(self.clock())}-{len(st['jobs'])}"
            st["jobs"][jid] = {"id": jid, "kind": "ideas", "status": "queued", "reason": reason,
                               "note": note or self.today_note(c), "created": int(self.clock()),
                               "slot": slot, "date": date}
            if reason != "daily":
                out.append(("send", "Researching fresh ideas (about 3-6 minutes)...", None))
        self.txn(f, "studio: ideas job")

    def idea_button(self, act, iid, msg_id):
        if act == "more":
            return self.request_ideas("more")
        if act == "custom":
            return self.cmd_custom("")
        if act == "skip":
            def f(st, c, out):
                c["last_ideas_date"] = now_uk(self.clock).strftime("%Y-%m-%d")
                for b in c["batches"][-1:]:
                    for i in b["ids"]:
                        if c["ideas"][i]["status"] == "offered":
                            c["ideas"][i]["status"] = "skipped"
                out.append(("send", "OK, nothing today. /ideas whenever you want new ones.", MENU))
            return self.txn(f, "studio: skip today")
        if act == "sel":
            return self.select_idea(iid)
        if act == "save":
            def f(st, c, out):
                i = c["ideas"].get(iid)
                if not i or i["status"] not in ("offered", "skipped"):
                    out.append(("send", "That idea is already handled.", None))
                    return
                i["status"] = "saved"
                out.append(("send", f"Saved for later: {i['title']} (/drafts).", None))
            return self.txn(f, "studio: save idea")
        if act == "drop":
            def f(st, c, out):
                if iid in c["ideas"] and c["ideas"][iid]["status"] == "saved":
                    c["ideas"][iid]["status"] = "rejected"
                    out.append(("send", "Removed.", None))
            return self.txn(f, "studio: drop idea")

    def select_idea(self, iid, how="you picked it"):
        def f(st, c, out):
            i = c["ideas"].get(iid)
            if not i:
                return
            if i["status"] in ("selected", "produced"):
                out.append(("send", f"Already working on: {i['title']}", None))
                return
            i["status"] = "selected"
            eid = self.next_id(c, "ep")
            c["episodes"][eid] = {"id": eid, "idea": iid, "title": i["title"], "status": "researching",
                                  "scripts": [], "videos": [], "approvals": [], "youtube": {}, "analytics": {},
                                  "created": int(self.clock()), "notes": [], "slot": i.get("slot"),
                                  "slot_target": self.slot_time(c, i.get("slot"), i.get("date") or "1970-01-01")}
            self.event(c["episodes"][eid], "idea selected")
            jid = f"script-{eid}-1"
            st["jobs"][jid] = {"id": jid, "kind": "script", "ep": eid, "status": "queued", "notes": "",
                               "created": int(self.clock())}
            auto = not self.setting(c, "script_approval")
            tgt = c["episodes"][eid]["slot_target"]
            when = (f" It goes public at {fmt_t(tgt)[-5:]} if it passes the checks" if tgt and
                    self.setting(c, "auto_publish") else "")
            out.append(("send", f"✅ Making \"{i['title']}\" ({how}).\nResearching and writing it now" +
                        (f", then straight into production within your monthly limits.{when}." if auto else
                         "; the script comes here for your OK first."), None))
        self.txn(f, "studio: select idea")

    def settings_button(self, act):
        if act == "time":
            self.store.transact(lambda st: st.__setitem__("pending_input", {"kind": "ideas_time"}), "studio: wait")
            return self.flush([("send", "Send the idea time and the publish time of each daily video (UK time), in "
                                        "order, e.g.: 09:00 12:00 14:00 19:00", None)])
        if act == "bal":
            return self.flush([("dispatch", "c2-credits.yml", {}),
                               ("send", "Checking the ElevenLabs balance (about a minute)...", None)])
        if act == "cap":
            self.store.transact(lambda st: st.__setitem__("pending_input", {"kind": "cap"}), "studio: wait")
            return self.flush([("send", "Send the monthly ElevenLabs credit cap, e.g. 10000.", None)])

        def f(st, c, out):
            if act == "ideas":
                c["settings"]["ideas_enabled"] = not self.setting(c, "ideas_enabled")
            if act == "test":
                c["settings"]["test_mode"] = not self.setting(c, "test_mode")
            if act == "auto":
                c["settings"]["auto_pick"] = not self.setting(c, "auto_pick")
            if act == "autopub":
                c["settings"]["auto_publish"] = not self.setting(c, "auto_publish")
            if act == "appr":
                c["settings"]["script_approval"] = not self.setting(c, "script_approval")
            if act == "pub":
                if not self.setting(c, "public_allowed") and not (c.get("private_test_ok") and
                                                                   c.get("public_check") == "ok"):
                    out.append(("send", "Public publishing unlocks after (1) the private test upload and (2) the "
                                        "public-permission check both pass (/settings). Until then videos go up "
                                        "PRIVATE and you publish them in YouTube Studio.", None))
                    return "refused"
                c["settings"]["public_allowed"] = not self.setting(c, "public_allowed")
        if self.txn(f, "studio: settings") != "refused":
            self.cmd_settings("")

    # --- YouTube connection (Stick Happens)
    def youtube_button(self, act, arg):
        if act in ("connect", "cancel"):
            if not self.connector:
                return self.flush([("send", "The connection runs in the studio bot's listener, which isn't "
                                            "running here.", None)])
            return self.connector.start() if act == "connect" else self.connector.cancel()
        if act == "reload":                      # new GitHub secrets are read by a fresh listener run
            return self.flush([("send", "🔄 Restarting the studio bot to load the new secrets (about a minute). "
                                        "Then /settings -> 📱 Connect YouTube.", None),
                               ("dispatch", "c2-studio-bot.yml", {"minutes": "345"})])
        if act == "check":
            return self.flush([("dispatch", "c2-studio-publish.yml", {"ep": "-", "version": "0", "action": "whoami"}),
                               ("send", "Checking the YouTube login (about a minute)...", None)])
        if act == "ok":
            def f(st, c, out):
                pend = c.get("youtube_pending") or {}
                if pend.get("id") != arg:
                    out.append(("send", "That check is out of date. Run Check YouTube connection again.", None))
                    return False
                old = (c.get("youtube_channel") or {}).get("id")
                if old and old != pend["id"]:                # another channel: its tests don't count here
                    for k in ("private_test_ok", "test_video_id", "public_check"):
                        c.pop(k, None)
                    c["settings"]["public_allowed"] = False
                c["youtube_channel"] = {"id": pend["id"], "title": pend["title"], "confirmed_at": int(self.clock())}
                vault = c.pop("youtube_vault_pending", None)
                if vault and vault.get("channel_id") == pend["id"]:
                    c["youtube_vault"] = vault           # the iPhone login: used only from now on
                elif (c.get("youtube_vault") or {}).get("channel_id") not in (None, pend["id"]):
                    c.pop("youtube_vault", None)
                c.pop("youtube_pending", None)
                out.append(("send", f"✅ Confirmed: the studio uploads ONLY to {pend['title']} ({pend['id']}). "
                                    f"Next: /settings -> Private test upload.", None))
                return True
            if self.txn(f, "studio: youtube channel confirmed"):
                self.cmd_settings("")
            return
        if act == "no":
            def f(st, c, out):
                c.pop("youtube_pending", None)
                out.append(("send", "Not confirmed: nothing will be uploaded and that login was discarded. "
                                    "/settings -> 📱 Connect YouTube and pick Stick Happens.", None))
                return c.pop("youtube_vault_pending", None)
            vault = self.txn(f, "studio: youtube channel rejected")
            if vault:
                try:
                    import webauth
                    webauth.revoke(webauth.unseal(vault), fetch=self.connector.fetch if self.connector else
                                   webauth.http)
                except Exception as e:
                    self.log(f"revoke: {type(e).__name__}")
            return
        if act in ("test", "pubcheck"):
            c = self.ch(self.store.load())
            if not c.get("youtube_channel"):
                return self.flush([("send", "Confirm the channel first: /settings -> Check YouTube connection.", None)])
            if act == "test" and c.get("private_test_ok"):
                return self.flush([("send", "The private test upload already passed (no second upload).", None)])
            if act == "pubcheck" and not c.get("private_test_ok"):
                return self.flush([("send", "Do the private test upload first.", None)])
            what = ("upload a 4-second test card as PRIVATE (only you can see it)" if act == "test" else
                    "upload a NEW 4-second test card as UNLISTED (never listed or searchable, only reachable by its "
                    "link), check that YouTube kept it unlisted, then set it to private. Nothing goes public")
            return self.flush([("send", f"Approve: {what} on {c['youtube_channel']['title']}? No cost.",
                                [[("✅ Yes", f"y:{act}go"), ("No", "m:settings")]])])
        if act in ("testgo", "pubcheckgo"):
            def f(st, c, out):
                key = "test_job" if act == "testgo" else "pubcheck_job"
                if c.get(key) and c[key] > self.clock() - 900:
                    out.append(("send", "Already running.", None))
                    return
                if act == "testgo" and c.get("private_test_ok"):
                    return
                c[key] = int(self.clock())
                out.append(("dispatch", "c2-studio-publish.yml", {"ep": "-", "version": "0",
                                                                  "action": "test-private" if act == "testgo"
                                                                  else "check-public"}))
                out.append(("send", "Working on it (a few minutes)...", None))
            return self.txn(f, f"studio: youtube {act}")

    def youtube_checked(self, info, vault=None):
        """Result of a login check (cloud whoami, or a new iPhone sign-in carrying its sealed login in `vault`):
        ask the user to confirm the exact channel. A new login stays pending, unused, until confirmed."""
        yt = self.cfg["youtube"]

        def f(st, c, out):
            if info["id"] in yt.get("forbidden_channel_ids", []):
                out.append(("send", f"⛔ The login belongs to {info['title']} ({info['id']}), which the studio must "
                                    f"never use. Nothing was saved. Connect again and pick Stick Happens.",
                            None))
                return
            c["youtube_pending"] = info
            if vault:
                c["youtube_vault_pending"] = vault
            warn = "" if info["title"].strip().lower() == yt["expected_title"].lower() else (
                f"\n⚠ The name is not \"{yt['expected_title']}\". Only confirm if this really is the right channel.")
            extra = f"\nAnalytics API: {info.get('analytics', 'unknown')}"
            out.append(("send", f"YouTube login check: authorised channel = {info['title']}\nChannel ID: {info['id']}"
                                f"{extra}{warn}\n\nIs this Stick Happens?",
                        [[("✅ Yes, this is Stick Happens", f"y:ok:{info['id']}")], [("✖ No", "y:no")]]))
        self.txn(f, "studio: youtube whoami")

    # --- queue
    def queue_button(self, act, eid):
        def f(st, c, out):
            q = c["queue"]
            if eid not in q:
                out.append(("send", "That episode is no longer in the queue.", None))
                return
            i = q.index(eid)
            if act == "up" and i > 0:
                q[i - 1], q[i] = q[i], q[i - 1]
            elif act == "down" and i < len(q) - 1:
                q[i + 1], q[i] = q[i], q[i + 1]
            elif act == "top":
                q.insert(0, q.pop(i))
            elif act == "rm":
                q.pop(i)
                e = c["episodes"][eid]
                e["status"] = "saved"
                self.event(e, "removed from queue (saved)")
        self.txn(f, f"studio: queue {act}")
        self.cmd_queue("")

    def cancel_button(self, act, eid):
        if act == "ask":
            e = self.ch(self.store.load())["episodes"].get(eid)
            if e:
                self.flush([("send", f"Cancel {e['title']} ({e['status']})? Its records and earlier versions stay.",
                             [[("Yes, cancel it", f"x:yes:{eid}"), ("No", "m:start")]])])
            return

        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e or e["status"] not in ("queued", "producing", "researching", "scheduled"):
                return
            was = e["status"]
            e["status"] = "cancelled"
            self.event(e, f"cancelled while {was}")
            if eid in c["queue"]:
                c["queue"].remove(eid)
            if c["active"] == eid:
                c["active"] = None
                if e.get("run_id"):
                    out.append(("dispatch", "cancel_run", {"run_id": e["run_id"]}))
            if was == "scheduled":
                out.append(("dispatch", "c2-studio-publish.yml",
                            {"ep": eid, "version": str(len(e["videos"])), "action": "unschedule"}))
            out.append(("send", f"Cancelled: {e['title']}." + (" The scheduled video goes back to private."
                                                                if was == "scheduled" else ""), MENU))
        self.txn(f, "studio: cancel")
        self.tick()

    def episode_button(self, act, eid):
        if act == "retry":
            return self.retry_script(eid)
        if act == "open":
            e = self.ch(self.store.load())["episodes"].get(eid)
            if not e:
                return
            if e["status"] == "script_failed" or (e["status"] == "saved" and not e["scripts"]):
                return self.retry_script(eid)
            if e["status"] == "draft":                 # back on the table: plain replies apply to it again
                def g(st, c, out):
                    ee = c["episodes"][eid]
                    if ee["status"] == "draft":
                        ee["status"] = "review"
                        out.append(("send",) + self.video_msg(ee))
                return self.txn(g, "studio: reopen draft")
            if e["status"] == "saved":
                def f(st, c, out):
                    ee = c["episodes"][eid]
                    if ee["status"] == "saved" and ee["scripts"]:
                        ee["status"] = "script_ready"
                        out.append(("send",) + self.script_msg(ee))
                return self.txn(f, "studio: reopen script")
        if act == "drop":
            def f(st, c, out):
                e = c["episodes"].get(eid)
                if e and e["status"] in ("saved", "draft", "script_failed"):
                    e["status"] = "rejected"
                    self.event(e, "dropped from drafts")
                    out.append(("send", "Removed from drafts (records kept).", None))
            return self.txn(f, "studio: drop draft")

    # --- script and video decisions (buttons carry the version: old buttons can't act on a newer version)
    def ep_button(self, k, act, eid, v, msg_id):
        if k == "sc":
            return self.script_button(act, eid, v, msg_id)
        return self.video_button(act, eid, v, msg_id)

    def script_button(self, act, eid, v, msg_id):
        if act in ("chg",):
            def f(st, c, out):
                e = c["episodes"].get(eid)
                if e and e["status"] == "script_ready" and len(e["scripts"]) == v:
                    st["pending_input"] = {"kind": "script_changes", "ep": eid, "v": v}
                    out.append(("send", "What should change? Send it in one message.", None))
                else:
                    out.append(("send", "That script is no longer waiting for a decision.", None))
            return self.txn(f, "studio: wait script changes")
        if act == "rw":
            return self.request_changes(eid, v, "Rewrite the script: a fresh angle, a stronger hook and payoff, "
                                                "same facts standard.", "script_changes")

        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e or e["status"] != "script_ready" or len(e["scripts"]) != v:
                out.append(("send", "That script is no longer waiting for a decision (already handled).", None))
                return
            s = e["scripts"][-1]
            if msg_id:
                out.append(("drop", msg_id))
            if act == "ok":
                e["approvals"].append({"kind": "script+budget", "version": v, "at": int(self.clock()),
                                       "credits": s["cost"]["credits"], "usd": s["cost"]["usd"]})
                e["status"] = "queued"
                c["queue"].append(eid)
                self.event(e, f"script v{v} + budget approved")
                pos = len(c["queue"])
                out.append(("send", f"Approved: {e['title']} (script v{v}, budget ~{s['cost']['credits']:,} "
                                    f"credits, ${s['cost']['usd']:.2f}). Queue position {pos}." +
                            (" Production is paused (/resume)." if c["paused"] else ""), None))
            elif act == "rej":
                e["status"] = "rejected"
                c["ideas"].get(e["idea"], {})["status"] = "rejected"
                self.event(e, f"script v{v} rejected")
                out.append(("send", f"Rejected: {e['title']}. I won't suggest this topic again.", MENU))
            elif act == "save":
                e["status"] = "saved"
                self.event(e, f"script v{v} saved for later")
                out.append(("send", f"Saved for later: {e['title']} (/drafts).", MENU))
        self.txn(f, f"studio: script {act}")
        self.tick()

    def video_button(self, act, eid, v, msg_id):
        st0 = self.store.load()
        e0 = self.ch(st0)["episodes"].get(eid)
        if not e0 or len(e0["videos"]) != v:
            return self.flush([("send", "That button belongs to an older version; use the newest message.", None)])
        if act in ("chg", "title", "desc"):
            kind = {"chg": "video_changes", "title": "title", "desc": "desc"}[act]
            ok = ("review", "draft") if act != "chg" else ("review", "draft", "scheduled")
            if e0["status"] not in ok:
                return self.flush([("send", f"Not possible while the video is {e0['status']}.", None)])
            self.store.transact(lambda st: st.__setitem__("pending_input", {"kind": kind, "ep": eid, "v": v}),
                                "studio: wait input")
            ask = {"chg": "What should change in the video? Send it in one message (it makes a new version; this "
                          "one is kept).",
                   "title": f"Send the new title (now: {e0['videos'][-1].get('title', '')}).",
                   "desc": "Send the new description."}[act]
            return self.flush([("send", ask, None)])
        if act == "sch":
            if e0["status"] not in ("review", "draft", "scheduled"):
                return self.flush([("send", f"Not possible while the video is {e0['status']}.", None)])
            base = now_uk(self.clock)
            opts = []
            for d, h in ((0, 18), (1, 9), (1, 18), (2, 18)):
                t = (base + timedelta(days=d)).replace(hour=h, minute=0, second=0, microsecond=0)
                if t.timestamp() > self.clock() + 1800:
                    opts.append((t.strftime("%a %H:%M"), f"v:at{int(t.timestamp())}:{eid}:{v}"))
            return self.flush([("send", "When should it go public? (UK time)",
                                [opts[:2], opts[2:], [("✍ Type a time", f"v:attype:{eid}:{v}")]])])
        if act == "attype":
            self.store.transact(lambda st: st.__setitem__("pending_input", {"kind": "schedule", "ep": eid, "v": v}),
                                "studio: wait time")
            return self.flush([("send", "Send the date and time (UK), e.g. 2026-12-09 18:00 or tomorrow 18:00.",
                                None)])
        if act.startswith("at"):
            return self.schedule(eid, v, int(act[2:]))

        def f(st, c, out):
            e = c["episodes"][eid]
            if act == "pub":
                if e["status"] not in ("review", "draft"):
                    out.append(("send", f"Not possible while the video is {e['status']}.", None))
                    return
                e["status"] = "publish_confirm"
                public = self.setting(c, "public_allowed")
                chan = (c.get("youtube_channel") or {}).get("title", "the channel")
                if not c.get("youtube_channel"):
                    e["status"] = "review"
                    out.append(("send", "YouTube is not connected yet (/settings -> Check YouTube connection).", None))
                    return
                txt = (f"Publish \"{e['videos'][-1]['title']}\" PUBLICLY on {chan} now?" if public else
                       f"Upload \"{e['videos'][-1]['title']}\" as PRIVATE (public API publishing is off until the "
                       f"test upload and the Google project allow it; you then press Publish in YouTube Studio)?")
                out.append(("send", txt, [[("✅ Yes, go", f"v:yes:{eid}:{v}"), ("No", f"v:no:{eid}:{v}")]]))
            elif act == "yes":
                if e["status"] != "publish_confirm":
                    out.append(("send", "Already handled.", None))
                    return
                if msg_id:
                    out.append(("drop", msg_id))
                public = self.setting(c, "public_allowed")
                e["approvals"].append({"kind": "publish", "version": v, "at": int(self.clock()),
                                       "privacy": "public" if public else "private"})
                e["status"] = "uploading"
                self.event(e, f"publish v{v} approved ({'public' if public else 'private'})")
                out.append(("dispatch", "c2-studio-publish.yml",
                            {"ep": eid, "version": str(v), "action": "publish" if public else "private"}))
                out.append(("send", "Uploading to YouTube; I'll confirm with the link.", None))
            elif act == "no":
                if e["status"] == "publish_confirm":
                    e["status"] = "review"
                    out.append(("send", "OK, not published. The video is still waiting in /review.", None))
            elif act == "draft":
                if e["status"] in ("review",):
                    e["status"] = "draft"
                    self.event(e, f"video v{v} saved as draft")
                    out.append(("send", "Saved as a draft (/drafts).", MENU))
            elif act == "rej":
                if e["status"] in ("review", "draft"):
                    e["status"] = "rejected"
                    self.event(e, f"video v{v} rejected")
                    out.append(("send", f"Rejected: {e['title']}. All versions stay in the records.", MENU))
        self.txn(f, f"studio: video {act}")

    def schedule(self, eid, v, ts):
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e or len(e["videos"]) != v or e["status"] not in ("review", "draft", "scheduled"):
                out.append(("send", "That video can't be scheduled now.", None))
                return
            if ts < self.clock() + 900:
                out.append(("send", "Pick a time at least 15 minutes ahead.", None))
                return
            if not self.setting(c, "public_allowed"):
                out.append(("send", "Scheduling needs public API publishing, which is off until the private test "
                                    "upload succeeds and the Google project may publish publicly (/settings).", None))
                return
            e["approvals"].append({"kind": "schedule", "version": v, "at": int(self.clock()), "publish_at": ts})
            e["status"] = "uploading"
            e["youtube"]["publish_at"] = ts
            self.event(e, f"v{v} scheduled for {fmt_t(ts)}")
            out.append(("dispatch", "c2-studio-publish.yml", {"ep": eid, "version": str(v), "action": "schedule",
                                                              "publish_at": str(ts)}))
            out.append(("send", f"Scheduling for {fmt_t(ts)} UK time...", None))
        self.txn(f, "studio: schedule")

    def request_changes(self, eid, v, notes, kind):
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e:
                return
            if kind == "script_changes":
                if e["status"] != "script_ready" or len(e["scripts"]) != v:
                    out.append(("send", "That script is no longer waiting for a decision.", None))
                    return
                e["status"] = "researching"
                jid = f"script-{eid}-{v + 1}"
                st["jobs"][jid] = {"id": jid, "kind": "script", "ep": eid, "status": "queued", "notes": notes,
                                   "created": int(self.clock())}
                e["notes"].append({"for": f"script v{v}", "text": notes})
                self.event(e, f"changes requested on script v{v}")
                out.append(("send", "Got it, rewriting the script (a few minutes)...", None))
            else:
                if len(e["videos"]) != v or e["status"] not in ("review", "draft", "scheduled"):
                    out.append(("send", "That video is no longer waiting for a decision.", None))
                    return
                if e["status"] == "scheduled":
                    out.append(("dispatch", "c2-studio-publish.yml",
                                {"ep": eid, "version": str(v), "action": "unschedule"}))
                e["status"] = "queued"
                e["revision"] = {"of": v, "notes": notes}
                e["notes"].append({"for": f"video v{v}", "text": notes})
                c["queue"].insert(0, eid)
                self.event(e, f"changes requested on video v{v}")
                out.append(("send", f"Revision queued first: v{v + 1} of {e['title']}. v{v} is kept. The new "
                                    f"version will need your approval again.", None))
        self.txn(f, "studio: changes")
        self.tick()

    def analytics_now(self):
        self.flush([("dispatch", "c2-studio-publish.yml", {"ep": "-", "version": "0", "action": "analytics"}),
                    ("send", "Fetching numbers from YouTube...", None)])

    # ------------------------------------------------------------------ messages
    def ideas_msg(self, ideas, auto, slot=None, publish_at=None):
        head = (f"🎬 Video {slot + 1} of today: ideas" + (f" (goes public at {fmt_t(publish_at)[-5:]})" if publish_at
                                                         else "") if slot is not None else "🎬 Video ideas")
        lines = [head + "\n"]
        for n, i in enumerate(ideas, 1):
            lines.append(f"{n}. {i['title']}\n    {i.get('hook', '')}")
        lines.append("\nReply 1-5 to pick, \"new\" for fresh ideas, or \"skip\" for no video. Or send your own idea.")
        lines.append("No reply in 60 minutes = I make the top-rated idea (#1) and publish it when it passes the "
                     "checks, within your monthly limits." if auto else
                     "Auto-pick is off: nothing is made until you reply.")
        return "\n".join(lines), None

    def script_msg(self, e):
        s = e["scripts"][-1]
        v = len(e["scripts"])
        src = "\n".join(f"- {x.get('claim', '')}: {x.get('url', '')}" for x in s.get("sources", [])[:10])
        plan = "\n".join(f"{n}. {b}" for n, b in enumerate(s.get("plan", []), 1))
        txt = (f"SCRIPT v{v} for approval: {s['title']}\n({s.get('words', '?')} words, ~{s.get('seconds', '?')} s)\n\n"
               f"{s['narration']}\n\nVISUAL PLAN:\n{plan}\n\nSOURCES:\n{src}\n\n"
               f"COST ESTIMATE: {s['cost']['text']}")
        cr = s["cost"]["credits"]
        rows = [[(f"✅ Approve + produce (~{cr:,} cr)", f"sc:ok:{e['id']}:{v}")],
                [("🔁 Rewrite", f"sc:rw:{e['id']}:{v}"), ("✍ Request changes", f"sc:chg:{e['id']}:{v}")],
                [("💾 Save for later", f"sc:save:{e['id']}:{v}"), ("✖ Reject", f"sc:rej:{e['id']}:{v}")]]
        return txt, rows

    def video_msg(self, e, draft=False):
        vid = e["videos"][-1]
        v = len(e["videos"])
        txt = (f"{'💾 DRAFT' if draft else '✅ Video finished'}: {e['title']}" + (f" (version {v})" if v > 1 else "") +
               f"\nDuration: {vid.get('duration', 0):.0f} seconds · Credits used: {vid.get('cost_text', '-')}\n\n"
               f"TITLE: {vid.get('title', '')}\n\nDESCRIPTION:\n{vid.get('description', '')}\n\n"
               f"HASHTAGS: {' '.join(vid.get('hashtags', []))}\n\n"
               f"SOURCES:\n" + "\n".join(f"- {x.get('url', '')}" for x in vid.get("sources", [])[:10]) +
               f"\n\nKNOWN ISSUES: {vid.get('issues') or 'none found in QC'}" +
               (f"\nEarlier versions kept: v1-v{v - 1}" if v > 1 else ""))
        txt += ("\n\nReply \"post\" to publish now, \"schedule 6pm\", \"redo\", \"reject\", or just tell me what to "
                "change. Nothing goes to YouTube until you do.")
        return txt, None

    # ------------------------------------------------------------------ results from jobs and workflows
    def ideas_ready(self, jid, ideas):
        def f(st, c, out):
            j = st["jobs"].get(jid)
            if not j or j["status"] == "done":
                return
            from ai import check_ideas
            errs = check_ideas({"ideas": ideas})
            if errs:
                return errs
            j["status"] = "done"
            ids = []
            slot, date = j.get("slot"), j.get("date")
            for i in sorted(ideas[:5], key=lambda i: -int(i.get("score", 0))):     # #1 = the top-rated idea
                iid = self.next_id(c, "i")
                c["ideas"][iid] = dict(i, id=iid, status="offered", created=int(self.clock()), slot=slot, date=date)
                ids.append(iid)
            for b in c["batches"]:                     # only the newest list is open
                if not b.get("closed"):
                    b["closed"] = "replaced"
            c["batches"].append({"id": jid, "ids": ids, "at": int(self.clock()), "reason": j.get("reason"),
                                 "sent_at": None, "slot": slot, "date": date})
            self.send_batch(c, out)
        errs = self.txn(f, "studio: ideas ready")
        if errs:
            self.job_failed(jid, "invalid ideas: " + "; ".join(errs), json.dumps({"ideas": ideas}, ensure_ascii=False))

    def send_batch(self, c, out):
        """Send the open idea list unless the stickman bot is reading the shared bot's replies right now (a "1" sent
        then would go to the wrong bot); tick() sends it as soon as that is over. The 60 minutes start on sending."""
        b = c["batches"][-1] if c["batches"] else None
        if not b or b.get("closed") or b.get("sent_at") is not None or "sent_at" not in b or self.busy():
            return
        b["sent_at"] = int(self.clock())
        tgt = self.slot_time(c, b.get("slot"), b.get("date") or "1970-01-01")
        txt, rows = self.ideas_msg([c["ideas"][i] for i in b["ids"]], self.setting(c, "auto_pick"),
                                   slot=b.get("slot"), publish_at=tgt)
        out.append(("send", txt, rows))

    def script_ready(self, jid, script):
        def f(st, c, out):
            j = st["jobs"].get(jid)
            if not j or j["status"] == "done":
                return
            j["status"] = "done"
            e = c["episodes"][j["ep"]]
            if e["status"] != "researching":
                return
            from ai import check_hybrid_script, check_script, check_stick_script
            errs = {"stickman": check_stick_script, "hybrid": check_hybrid_script}.get(script.get("engine"), check_script)(script)
            if errs:                                   # never pass an invalid script on (defence in depth)
                j["status"] = "running"
                return errs
            script["cost"] = self.estimate(script)
            script["created"] = int(self.clock())
            e["scripts"].append(script)
            e["title"] = script["title"]
            e["status"] = "script_ready"
            v = len(e["scripts"])
            self.event(e, f"script v{v} ready")
            spent, cap = self.month_credits(c), self.setting(c, "credit_budget")
            need = script["cost"]["credits"]
            short = self.credits_short(c, need)
            if self.setting(c, "script_approval"):
                out.append(("send",) + self.script_msg(e))
            elif short:                        # not enough credits: skip, never raise a limit by itself
                e["status"] = "saved"
                self.event(e, f"skipped: {short}")
                out.append(("send", f"⏭ Skipped \"{e['title']}\": {short}. Nothing was spent and nothing will be "
                                    f"published for this slot. The script is kept in /drafts.", None))
            else:                                             # within the pre-approved limits: straight on
                e["approvals"].append({"kind": "script+budget", "version": v, "at": int(self.clock()), "auto": True,
                                       "credits": need, "usd": script["cost"]["usd"]})
                e["status"] = "queued"
                c["queue"].append(e["id"])
                self.event(e, f"script v{v} auto-approved within the monthly limits")
                out.append(("send", f"📝 Script done: \"{e['title']}\" ({script.get('words', '?')} words, "
                                    f"~{script.get('seconds', '?')} s, {len(script.get('sources', []))} sources "
                                    f"checked). Production " +
                            ("is next in the queue" if c["active"] or c["paused"] or len(c["queue"]) > 1
                             else "starts now") +
                            f" (~{need:,} credits; this month {spent:,}/{cap:,}). /status to follow it.", None))
        errs = self.txn(f, "studio: script ready")
        self.tick()
        if errs:
            self.job_failed(jid, "invalid script: " + "; ".join(errs), json.dumps(script, ensure_ascii=False))

    def job_failed(self, jid, why, draft=None):
        """A failed ideas/script job: the first failure retries once FROM THE DRAFT (no new research); the second
        parks the episode as script_failed (idea and draft kept) with a Retry button. Never a paid step."""
        def f(st, c, out):
            j = st["jobs"].get(jid)
            if not j or j["status"] == "done":
                return
            j["tries"] = j.get("tries", 0) + 1
            j["error"] = why[:400]
            if draft:
                j["draft"] = draft[:60000]
            if j["tries"] < 2:
                j["status"] = "queued"
                return
            j["status"] = "done"
            if j.get("ep"):
                e = c["episodes"][j["ep"]]
                if e["status"] == "researching":
                    e["status"] = "script_ready" if e["scripts"] else "script_failed"
                    e["failed_job"] = jid
                    self.event(e, f"script job failed: {why[:150]}")
                retry = [[("🔁 Retry", f"e:retry:{j['ep']}")]]
                what = f"The script for \"{e['title']}\" could not be completed"
            else:
                retry = [[("🔁 Retry", "m:ideas")]]
                what = "The ideas could not be completed"
            kept = " The draft is kept: Retry continues from it." if j.get("draft") else ""
            out.append(("send", f"⚠ {what}. Your selection is saved.{kept}\nReason: {why[:300]}\nNothing was "
                                f"spent and nothing was produced.", retry))
        self.txn(f, "studio: job failed")

    def job_limited(self, jid, reset):
        """An ideas/script job hit the Claude plan's usage limit: it waits, unchanged, and runs after the reset."""
        def f(st, c, out):
            j = st["jobs"].get(jid)
            if not j or j["status"] == "done":
                return
            j["status"] = "queued"
            j.pop("owner", None)
            first = not self.claude_waiting(c)
            c["claude_wait_until"] = max(c.get("claude_wait_until") or 0, reset)
            if first:
                what = "ideas" if j["kind"] == "ideas" else "the script"
                out.append(("send", f"⏳ Your Claude plan's usage limit was reached while writing {what}. It continues "
                                    f"by itself at {fmt_t(c['claude_wait_until'])} UK. Nothing is lost.", None))
        self.txn(f, "studio: job waits for the claude limit")

    def retry_script(self, eid):
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e:
                return
            if any(j["kind"] == "script" and j.get("ep") == eid and j["status"] in ("queued", "running")
                   for j in st["jobs"].values()):
                out.append(("send", f"Already working on the script for {e['title']}.", None))
                return
            if e["status"] not in ("script_failed", "saved") or e["scripts"]:
                out.append(("send", f"Nothing to retry for {e['title']} ({e['status']}).", None))
                return
            old = st["jobs"].get(e.get("failed_job") or "", {})
            e["status"] = "researching"
            jid = f"script-{eid}-r{int(self.clock())}"
            st["jobs"][jid] = {"id": jid, "kind": "script", "ep": eid, "status": "queued",
                               "notes": old.get("notes", ""), "created": int(self.clock())}
            if old.get("draft") and not old.get("draft_failed"):
                st["jobs"][jid]["draft"] = old["draft"]
                old["draft_failed"] = True          # if this repair fails too, the next Retry researches afresh
            self.event(e, "script retry")
            out.append(("send", f"Retrying the script for {e['title']}" +
                        (" from the saved draft" if st["jobs"][jid].get("draft") else "") + " (a few minutes)...", None))
        self.txn(f, "studio: retry script")

    def estimate(self, script):
        text = re.sub(r"\[[^\]]*\]", "", script.get("voice_text") or script.get("narration", ""))
        cm = self.cfg["cost_model"]
        credits = int(len(text) * cm["elevenlabs_credits_per_char"] * cm["retake_margin"] + 0.5)
        if script.get("engine") == "stickman":       # wordless stickman (owner 2026-12-14): no narrator, 0 credits
            return {"credits": 0, "usd": 0.0, "text": "$0.00 cash, 0 ElevenLabs credits (wordless stickman animation). "
                    "Animation, rendering (free GitHub Actions minutes) and Claude (your existing plan) cost nothing extra."}
        if script.get("engine") == "hybrid":         # narrated hybrid stickman (owner 2026-12-15): one Joey take, no music
            return {"credits": credits, "usd": 0.0,
                    "text": f"$0.00 cash. ~{credits:,} ElevenLabs credits from your existing plan (one narrator take). "
                            f"Licensed 3D assets and sound effects (CC0/CC BY, credited), rendering (free GitHub Actions "
                            f"minutes) and Claude (your existing plan) cost nothing extra."}
        return {"credits": credits, "usd": 0.0,
                "text": f"${0:.2f} cash. ~{credits:,} ElevenLabs credits from your existing plan (one narrator "
                        f"take). Plates (free CPU generator), rendering (free GitHub Actions minutes) and Claude "
                        f"(your existing plan) cost nothing extra."}

    def progress(self, eid, stage, run_url=None, run_id=None):
        """Called by the production workflow: one message per stage, never more."""
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e or e["status"] != "producing" or e.get("stage") == stage:
                return
            e["stage"] = stage
            e["stage_at"] = int(self.clock())
            if run_url:
                e["run_url"] = run_url
            if run_id:
                e["run_id"] = run_id
            self.event(e, f"stage {stage}")
            if stage in ("started", "assets", "assembly"):           # "ready" = the delivery message itself
                out.append(("send", f"{STAGES.get(stage, stage)}: {e['title']}", None))
        self.txn(f, f"studio: {eid} {stage}")

    def video_ready(self, eid, video, credits_spent, usd_spent=0.0):
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e or e["status"] != "producing":
                return
            video["created"] = int(self.clock())
            video["cost_text"] = f"{credits_spent:,} ElevenLabs credits, ${usd_spent:.2f}"
            e["videos"].append(video)
            e["status"] = "review"
            e.pop("revision", None)
            c["active"] = None
            month = now_uk(self.clock).strftime("%Y-%m")
            e.pop("resume_run", None)
            book = 0 if e.pop("take_ledgered", None) else credits_spent   # booked when an earlier try failed
            if book or usd_spent:
                c["ledger"].append({"ep": eid, "month": month, "credits": book, "usd": usd_spent,
                                    "item": f"video v{len(e['videos'])}", "at": int(self.clock())})
            v = len(e["videos"])
            self.event(e, f"video v{v} ready")
            gate = video.get("gate") or {}
            auto = (self.setting(c, "auto_publish") and not video.get("mock") and not self.setting(c, "test_mode")
                    and c.get("youtube_channel") and self.setting(c, "public_allowed"))
            if auto and gate.get("pass") and not c["paused"]:
                # the user's standing authorisation (2026-12-07): routine videos that pass the gate go public
                at = self.publish_time(c, eid)
                kind = "schedule" if at else "publish"
                e["approvals"].append({"kind": kind, "version": v, "at": int(self.clock()), "auto": True,
                                       "by": "standing authorisation (user, 2026-12-07)", "gate": gate.get("summary", ""),
                                       **({"publish_at": at} if at else {})})
                e["status"] = "uploading"
                e["publish_target"] = at
                if at:
                    e["youtube"]["publish_at"] = at
                self.event(e, f"v{v} passed the quality gate: auto-{kind}")
                inputs = {"ep": eid, "version": str(v), "action": kind}
                if at:
                    inputs["publish_at"] = str(at)
                out.append(("dispatch", "c2-studio-publish.yml", inputs))
                out.append(("send", f"✅ \"{e['title']}\" passed the quality and fact checks"
                                    f"{' (' + gate['summary'][:200] + ')' if gate.get('summary') else ''}. Uploading "
                                    f"to {c['youtube_channel']['title']}: " +
                            (f"public at {fmt_t(at)} UK." if at else "public now.") +
                            " The video and link follow.", None))
                return
            if auto and not gate.get("pass") and not c["paused"] and not e.get("auto_fixed") and gate.get("fix_notes") \
                    and not gate.get("error"):
                # one targeted correction, pictures only (same narration, no credits), then the gate again
                e["auto_fixed"] = True
                e["status"] = "queued"
                e["revision"] = {"of": v, "notes": "Automatic correction after the quality gate (pictures, timing "
                                                   "and metadata only; keep the approved narration): " +
                                                   gate["fix_notes"], "auto": True}
                e["notes"].append({"for": f"video v{v}", "text": "quality gate: " + gate["fix_notes"]})
                c["queue"].insert(0, eid)
                self.event(e, f"v{v} failed the quality gate: automatic correction queued")
                out.append(("send", f"🔧 \"{e['title']}\" didn't pass the checks yet, so it is NOT published:\n"
                                    + gate_lines(gate) + "\nMaking one corrected version now (no new narration, no "
                                    "credits).", None))
                return
            txt, rows = self.video_msg(e)
            if auto and not gate.get("pass"):
                txt = ("⚠ NOT published: it didn't pass the quality checks" +
                       (" after one automatic correction" if e.get("auto_fixed") else "") + ".\n" +
                       gate_lines(gate) + "\n\n" + txt)
            elif auto and c["paused"]:
                txt = "⏸ Automatic publishing is paused, so this one waits for you.\n\n" + txt
            if video.get("telegram_path"):
                out.append(("file", "video", video["telegram_path"], f"{e['title']} v{v}", None))
            out.append(("send", txt, rows))
        self.txn(f, f"studio: {eid} video ready")
        self.tick()

    def production_failed(self, eid, why, run_url="", run_id=""):
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e or e["status"] != "producing":
                return
            e["status"] = "queued"
            e["failures"] = e.get("failures", 0) + 1
            if "write=success" in why and run_id:
                # the story folder and the (paid) voice take exist: a retry resumes from them, never pays twice
                e["resume_run"] = str(run_id)
                first = not e.get("revision")
                if first and not e.get("take_ledgered"):
                    credits = e["scripts"][-1]["cost"]["credits"]
                    c["ledger"].append({"ep": eid, "month": now_uk(self.clock).strftime("%Y-%m"),
                                        "credits": credits, "usd": 0.0, "at": int(self.clock()),
                                        "item": f"voice take (production run {run_id})"})
                    e["take_ledgered"] = True
            c["active"] = None
            self.event(e, f"production failed: {why[:200]}")
            if e["failures"] >= 2:
                c["queue"].remove(eid) if eid in c["queue"] else None
                e["status"] = "saved"
                out.append(("send", f"⚠ Production of {e['title']} failed twice and is parked in /drafts (nothing "
                                    f"retries on its own). Last error: {why[:300]}\n{run_url}", MENU))
            else:
                c["queue"].insert(0, eid)
                out.append(("send", f"⚠ Production of {e['title']} failed ({why[:200]}). It will retry once from "
                                    f"its checkpoints.\n{run_url}", None))
        self.txn(f, f"studio: {eid} failed")
        self.tick()

    def story_failed(self, eid, why, run_url=""):
        """The pre-production story gate (hybrid, owner 2026-12-14/15) rejected the story after its bounded rewrites.
        Nothing was voiced, rendered or published, no credits were spent: park it in /drafts and tell the owner why.
        Never retried by itself (a retry would only spend Claude usage on the same weak story)."""
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e or e["status"] != "producing":
                return
            e["status"] = "saved"
            e["story_gate"] = why[:1500]
            e["story_gate_at"] = int(self.clock())    # a later manual approval of this episode = the owner's override
            if c["active"] == eid:
                c["active"] = None
            if eid in c["queue"]:
                c["queue"].remove(eid)
            self.event(e, "story gate failed: parked in drafts, nothing spent")
            out.append(("send", f"🛑 \"{e['title']}\" did not pass the pre-production story gate, so nothing was voiced, "
                                f"rendered or published (0 credits). It is parked in /drafts: open it there to "
                                f"produce it anyway or ask for changes.\n{why[:1200]}\n{run_url}", MENU))
        self.txn(f, f"studio: {eid} story gate failed")
        self.tick()

    def claude_limited(self, eid, stage, reset, run_id, resumable):
        """The Claude plan's usage limit stopped a production (shared with the user's own Claude Code sessions).
        Not a failure: everything finished is kept and the production resumes from this run after the reset."""
        def f(st, c, out):
            reset_ts = reset or int(self.clock()) + 3600
            c["claude_wait_until"] = max(c.get("claude_wait_until") or 0, reset_ts)
            e = c["episodes"].get(eid)
            if not e or e["status"] != "producing":
                return
            e["status"] = "queued"
            if resumable and run_id:              # story folder + paid take (+ plates, film) exist in this run
                e["resume_run"] = str(run_id)
                if not e.get("revision") and not e.get("take_ledgered") and e["scripts"]:
                    c["ledger"].append({"ep": eid, "month": now_uk(self.clock).strftime("%Y-%m"), "at":
                                        int(self.clock()), "credits": e["scripts"][-1]["cost"]["credits"],
                                        "usd": 0.0, "item": f"voice take (production run {run_id})"})
                    e["take_ledgered"] = True
            if c["active"] == eid:
                c["active"] = None
            if eid not in c["queue"]:
                c["queue"].insert(0, eid)
            self.event(e, f"Claude usage limit at {stage}: waits until {fmt_t(reset_ts)}")
            kept = {"write": "nothing paid yet", "film": "story, voice take and plates kept",
                    "gate": "the finished video kept; only the checks are left"}.get(stage, "finished parts kept")
            out.append(("send", f"⏳ Your Claude plan's usage limit was reached during \"{e['title']}\" ({stage}). "
                                f"Paused, not failed: {kept}. It resumes by itself at {fmt_t(c['claude_wait_until'])} "
                                f"UK, from where it stopped. No credits are spent again and nothing is published "
                                f"until it passes the checks.", None))
        self.txn(f, f"studio: {eid} claude limit")

    def claude_waiting(self, c):
        return (c.get("claude_wait_until") or 0) > self.clock()

    def stalled(self, eid, why):
        """The listener's watchdog: an episode marked producing has no workflow run (a dispatch was lost). Put it
        back at the front of the queue; tick() starts it again, resuming from its checkpoints."""
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e or e["status"] != "producing" or c["active"] != eid:
                return False
            e["status"] = "queued"
            c["active"] = None
            c["queue"].insert(0, eid)
            self.event(e, f"watchdog: {why}")
            out.append(("send", f"🔧 \"{e['title']}\" had stalled ({why}). Restarting it from its checkpoints"
                                + (" (story, voice take and plates reused; no new credits)." if e.get("resume_run")
                                   else "."), None))
            return True
        if self.txn(f, f"studio: {eid} stalled"):
            self.tick()

    def no_credits(self, eid, why):
        """The production workflow found too few ElevenLabs credits before paying for the take: skip, tell."""
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e or e["status"] != "producing":
                return
            e["status"] = "saved"
            c["active"] = None
            self.event(e, f"skipped, not enough ElevenLabs credits: {why[:200]}")
            out.append(("send", f"⏭ Skipped \"{e['title']}\": {why[:300]}. Nothing was spent and nothing will be "
                                f"published for it. It's kept in /drafts; the bot never buys credits or raises a "
                                f"limit by itself.", None))
        self.txn(f, f"studio: {eid} no credits")
        self.tick()

    def balance(self, info):
        """The real ElevenLabs balance (c2-credits.yml / the production's credit check)."""
        def f(st, c, out):
            c["elevenlabs"] = dict(info, at=int(self.clock()))
        self.txn(f, "studio: elevenlabs balance")

    def revision_blocked(self, eid, why):
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e or e["status"] != "producing":
                return
            e["status"] = "review"
            c["active"] = None
            e.pop("revision", None)
            self.event(e, "revision needs new narration: stopped before spending")
            out.append(("send", f"✋ Your changes to {e['title']} need NEW narration, which means a new voice take "
                                f"(credits). Nothing was spent. Reason: {why[:400]}\nIf you want that, press Request "
                                f"changes again and say which words to change; otherwise ask for picture-only "
                                f"changes.", None))
            out.append(("send",) + self.video_msg(e))
        self.txn(f, f"studio: {eid} revision blocked")
        self.tick()

    def published(self, eid, video_id, privacy, publish_at=None, note="", video_path=None):
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e:
                return
            if e["youtube"].get("video_id") == video_id and e["status"] in ("published", "scheduled"):
                return                                  # a repeated report: never announce twice
            e["youtube"].update({"video_id": video_id, "privacy": privacy, "uploaded_at": int(self.clock())})
            if publish_at:
                e["youtube"]["publish_at"] = publish_at
            e["status"] = "scheduled" if publish_at else ("published" if privacy == "public" else "uploaded_private")
            if e["status"] == "published":
                e["youtube"]["published_at"] = int(self.clock())
            c["ideas"].get(e["idea"], {})["status"] = "produced"
            if privacy == "private" and not publish_at:
                c["private_test_ok"] = True
            self.event(e, f"youtube {e['status']} {video_id}")
            link = f"https://youtube.com/shorts/{video_id}"
            txt = {"published": f"✅ Published: {e['title']}\n{link}",
                   "scheduled": f"🕒 Uploaded; goes public at {fmt_t(publish_at)} UK: {e['title']}\n{link} (private "
                                f"until then)",
                   "uploaded_private": f"🔒 Uploaded as PRIVATE: {e['title']}\n{link}\nPublish it in YouTube "
                                       f"Studio when you're ready."}[e["status"]]
            vid = e["videos"][-1] if e["videos"] else {}
            info = (f"\n\nTITLE: {vid.get('title', e['title'])}\n\nDESCRIPTION:\n{vid.get('description', '')}\n"
                    f"{' '.join(vid.get('hashtags', []))}\n\nDuration: {vid.get('duration', 0):.0f} s · Cost: "
                    f"{vid.get('cost_text', '-')} · This month: {self.month_credits(c):,}/"
                    f"{self.setting(c, 'credit_budget'):,} credits")
            if (vid.get("gate") or {}).get("summary"):
                info += f"\nChecks: {vid['gate']['summary'][:300]}"
            if video_path:
                out.append(("file", "video", video_path, f"{e['title']}\n{link}", None))
            out.append(("send", txt + info + (f"\n{note}" if note else ""), MENU))
        self.txn(f, f"studio: {eid} on youtube")

    def publish_failed(self, eid, why):
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e or e["status"] != "uploading":
                return
            last = e["approvals"][-1] if e["approvals"] else {}
            if last.get("auto") and not e.get("upload_retried") and "refus" not in why:
                e["upload_retried"] = True          # one automatic retry (the tag check prevents a 2nd copy)
                self.event(e, f"upload failed, retrying once: {why[:200]}")
                inputs = {"ep": eid, "version": str(last["version"]), "action": last["kind"]}
                if last.get("publish_at"):
                    if last["publish_at"] < self.clock() + 900:
                        inputs["action"] = "publish"
                        e["approvals"].append(dict(last, kind="publish", at=int(self.clock())))
                    else:
                        inputs["publish_at"] = str(last["publish_at"])
                out.append(("dispatch", "c2-studio-publish.yml", inputs))
                out.append(("send", f"⚠ Upload of {e['title']} failed ({why[:200]}); trying once more.", None))
                return
            e["status"] = "review"
            self.event(e, f"upload failed: {why[:200]}")
            out.append(("send", f"⚠ Upload of {e['title']} failed: {why[:300]}\nThe video is back in /review; "
                                f"nothing was published.", None))
        self.txn(f, f"studio: {eid} upload failed")

    def analytics_report(self, eid, label, stats):
        def f(st, c, out):
            e = c["episodes"].get(eid)
            if not e:
                return
            first = label not in e["analytics"]
            e["analytics"][label] = dict(stats, at=int(self.clock()))
            if first:
                out.append(("send", f"📊 {e['title']} after {label}: {fmt_stats(stats)}", None))
        self.txn(f, f"studio: {eid} analytics {label}")

    # ------------------------------------------------------------------ clock
    def tick(self):
        """The two daily slots (ideas, the 60-minute auto-pick), starting the next production, scheduled videos
        going public, analytics reports. Safe to call often."""
        def f(st, c, out):
            now = now_uk(self.clock)
            paused = c["paused"]
            if not paused:
                self.send_batch(c, out)                # a list held back while the stickman bot was listening
            b = open_batch(c)
            if b and b.get("sent_at") and self.clock() >= b["sent_at"] + 3600 and not paused:
                if not self.setting(c, "auto_pick"):
                    b["closed"] = "no reply (auto-pick off)"
                else:
                    top = c["ideas"][b["ids"][0]]
                    m = re.search(r"([\d,]{3,})\s*(?:ElevenLabs\s*)?credits", top.get("cost", ""))
                    need = int(m[1].replace(",", "")) if m else 1000
                    short = self.credits_short(c, need)
                    if short:
                        b["closed"] = "no reply (not enough credits)"
                        out.append(("send", f"⏭ No video for this slot: \"{top['title']}\" needs ~{need:,} "
                                            f"credits and {short}. Nothing was started or spent.", None))
                    else:
                        b["closed"] = "no reply: top-rated"
                        for i in b["ids"][1:]:
                            if c["ideas"][i]["status"] == "offered":
                                c["ideas"][i]["status"] = "skipped"
                        pick.append(b["ids"][0])
            # the daily slots: ideas at each slot's time; a slot whose time passed while a later one is also due
            # (the bot was down) is skipped rather than made late
            today = now.strftime("%Y-%m-%d")
            done = c.setdefault("slots_done", {})
            slots = self.setting(c, "slots")
            for k in range(len(slots)):
                if done.get(str(k)) == today or self.clock() < self.slot_time(c, k, today, "ideas"):
                    continue
                if self.clock() > self.slot_time(c, k, today, "publish") - 3600:     # too late for this slot
                    done[str(k)] = today
                    continue
                if any(self.clock() >= self.slot_time(c, j, today, "ideas") for j in range(k + 1, len(slots))):
                    done[str(k)] = today
                    continue
                if paused or not self.setting(c, "ideas_enabled"):
                    continue
                done[str(k)] = today
                c["last_ideas_date"] = today
                jid = f"ideas-{int(self.clock())}-{len(st['jobs'])}"
                st["jobs"][jid] = {"id": jid, "kind": "ideas", "status": "queued", "reason": "daily",
                                   "created": int(self.clock()), "slot": k, "date": today,
                                   "note": self.today_note(c)}
                if not self.setting(c, "test_mode"):
                    out.append(("dispatch", "c2-credits.yml", {}))     # the real ElevenLabs balance, free
            if not paused and not c["active"] and c["queue"] and not self.claude_waiting(c):
                eid = c["queue"][0]
                e = c["episodes"][eid]
                s = e["scripts"][-1]
                need = 0 if e.get("revision") and not e["revision"].get("revoice") else s["cost"]["credits"]
                short = self.credits_short(c, need) if need and not e.get("take_ledgered") else None
                if short:                                  # skip it: never wait for, or raise, a limit by itself
                    c["queue"].pop(0)
                    e["status"] = "saved"
                    self.event(e, f"skipped before production: {short}")
                    out.append(("send", f"⏭ Skipped \"{e['title']}\": {short}. Nothing was spent or published. "
                                        f"It's kept in /drafts.", None))
                else:
                    c["queue"].pop(0)
                    c["active"] = eid
                    e["status"] = "producing"
                    e["stage"] = None
                    e["dispatched_at"] = int(self.clock())
                    v = len(e["videos"]) + 1
                    self.event(e, f"production v{v} dispatched")
                    inputs = {"ep": eid, "version": str(v),
                              "mode": "mock" if self.setting(c, "test_mode") else "real"}
                    if e.get("resume_run") and inputs["mode"] == "real":
                        inputs["resume_run"] = e["resume_run"]
                    eng = e["scripts"][-1].get("engine")
                    if eng == "hybrid" and inputs["mode"] == "real":   # narrated hybrid stickman: its own job in the same workflow
                        inputs["engine"] = "hybrid"
                    wf = ("c2-stick-produce.yml" if eng == "stickman" and inputs["mode"] == "real"
                          else "c2-studio-produce.yml")       # stickman (wordless, 0 credits); test mode keeps the mock job
                    out.append(("dispatch", wf, inputs))
            for e in c["episodes"].values():
                if e["status"] == "scheduled" and e["youtube"].get("publish_at", 9e18) <= self.clock():
                    e["status"] = "published"
                    e["youtube"]["published_at"] = e["youtube"]["publish_at"]
                    out.append(("send", f"🌍 Now public: {e['title']}\nhttps://youtube.com/shorts/"
                                        f"{e['youtube']['video_id']}", None))
                pub = e["youtube"].get("published_at")
                if e["status"] == "published" and pub:
                    for label, hrs in (("24 hours", 24), ("72 hours", 72), ("7 days", 168)):
                        key = f"report_{hrs}"
                        if self.clock() >= pub + hrs * 3600 and not e.get(key):
                            e[key] = int(self.clock())
                            out.append(("dispatch", "c2-studio-publish.yml",
                                        {"ep": e["id"], "version": "0", "action": f"analytics:{label}"}))
        pick = []
        self.txn(f, "studio: tick")
        for iid in dict.fromkeys(pick):                # a retried transaction may list it twice
            self.select_idea(iid, "no reply in 60 minutes: the top-rated idea")


MENU = None     # plain replies, like the Roblox bot: no button rows under every message (the / menu has the 8)


def open_batch(c):
    """The idea list waiting for a reply (newest, sent, not closed); lists from before 2026-12-07 never count."""
    b = c["batches"][-1] if c["batches"] else None
    return b if b and "sent_at" in b and not b.get("closed") else None


def reviewing(c):
    """The finished video a plain reply ("post", "redo", changes...) is about: the newest one waiting."""
    eps = [e for e in c["episodes"].values() if e["status"] in ("review", "publish_confirm") and e["videos"]]
    return max(eps, key=lambda e: e["videos"][-1].get("created", 0)) if eps else None


IDEA_START = re.compile(r"(?i)^\s*(idea\s*:|what\s+(if|would|happens|happened)|how\s+(long|would|do|does|did|"
                        r"much|many|deep|far|fast)|could\s+you|would\s+you|why\s+(do|does|did|is|are|can)|"
                        r"can\s+you\s+survive)")


def looks_like_idea(text):
    return bool(IDEA_START.match(text))


def gate_lines(g):
    """The quality gate's findings, short."""
    if g.get("error"):
        return f"- the checks could not run: {g['error'][:300]}"
    probs = [f"- {x}" for x in (g.get("technical_problems") or []) + (g.get("fact_problems") or []) +
             (g.get("creative_problems") or [])][:8]
    if "creative_score" in g:
        probs.append(f"- creative score {g['creative_score']}/100 (needs {g.get('min_score', 60)})")
    return "\n".join(probs) or "- no report from the checks"


def yt_line(c):
    ch = c.get("youtube_channel")
    if not ch:
        return "not connected yet"
    steps = [f"{ch['title']} ({ch['id']})", "private test ✅" if c.get("private_test_ok") else "private test pending"]
    pc = c.get("public_check")
    steps.append({"ok": "public permission ✅", "failed": "visibility test failed (see /settings)"}.get(
        pc, "public permission not checked"))
    return ", ".join(steps)


def fmt_stats(s):
    keys = [("views", "views"), ("likes", "likes"), ("comments", "comments"), ("subscribersGained", "subs gained"),
            ("estimatedMinutesWatched", "minutes watched"), ("averageViewDuration", "avg view s"),
            ("averageViewPercentage", "avg % viewed"), ("completion", "completion (curve, last 10 %)"),
            ("watchRatio3s", "watch ratio at 3 s (incl. replays, not swipe-aways)"),
            ("rewatchEst", "rewatch ESTIMATE"), ("biggestDropS", "s = biggest drop")]
    parts = [f"{s[k]:,} {lab}" if isinstance(s[k], int) else f"{s[k]} {lab}" for k, lab in keys if k in s]
    if s.get("unavailable"):
        parts.append(f"(not available: {', '.join(s['unavailable'])})")
    return ", ".join(parts) or "no data yet"


def parse_slots(text):
    """ "09:00 12:00 14:00 19:00" -> [{"ideas": "09:00", "publish": "12:00"}, ...]; None if unreadable."""
    ts = re.findall(r"\b(\d{1,2})[:.](\d{2})\b", text)
    if not ts or len(ts) % 2 or len(ts) > 8 or any(int(h) > 23 or int(m) > 59 for h, m in ts):
        return None
    mins = [int(h) * 60 + int(m) for h, m in ts]
    if any(mins[i + 1] - mins[i] < 120 for i in range(0, len(mins), 2)) or mins != sorted(mins):
        return None
    hm = [f"{int(h):02d}:{m}" for h, m in ts]
    return [{"ideas": hm[i], "publish": hm[i + 1]} for i in range(0, len(hm), 2)]


def parse_when(text, clock):
    t = re.sub(r"\s+", " ", text.strip().lower().replace(" at ", " "))
    t = re.sub(r"^(for|at) ", "", t)
    base = datetime.fromtimestamp(clock(), UK)
    m = re.fullmatch(r"(?:(today|tomorrow|tonight) )?(\d{1,2})(?:[:.](\d{2}))? ?(am|pm)?", t)
    if m and (m[3] or m[4]) or (m and m[1]):
        h, mi = int(m[2]), int(m[3] or 0)
        if m[4] == "pm" and h < 12:
            h += 12
        if m[4] == "am" and h == 12:
            h = 0
        if h > 23 or mi > 59:
            return None
        d = base + timedelta(days=1 if m[1] == "tomorrow" else 0)
        ts = int(d.replace(hour=h, minute=mi, second=0, microsecond=0).timestamp())
        if not m[1] and ts <= clock():                  # "6pm" when 6pm has passed = tomorrow
            ts += 86400
        return ts
    m = re.fullmatch(r"(today|tomorrow)\s+(\d{1,2})[:.](\d{2})", t)
    if m:
        d = base + timedelta(days=1 if m[1] == "tomorrow" else 0)
        return int(d.replace(hour=int(m[2]), minute=int(m[3]), second=0, microsecond=0).timestamp())
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})\s+(\d{1,2})[:.](\d{2})", t)
    if m:
        try:
            return int(datetime(int(m[1]), int(m[2]), int(m[3]), int(m[4]), int(m[5]), tzinfo=UK).timestamp())
        except ValueError:
            return None
    return None
