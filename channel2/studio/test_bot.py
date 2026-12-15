"""Offline end-to-end tests of the studio logic (no network, no spending): fake Telegram, file store, mock AI,
recording dispatcher, controllable clock.   python3 channel2/studio/test_bot.py"""
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from ai import MockAI  # noqa: E402
from bot import UK, Studio  # noqa: E402
from store import FileStore  # noqa: E402

ADMIN = "111"


class FakeTG:
    def __init__(self):
        self.sent, self.files, self.n = [], [], 100

    def send(self, chat, text, buttons=None):
        assert chat == ADMIN
        self.n += 1
        self.sent.append((text, buttons))
        return {"message_id": self.n}

    def send_file(self, chat, kind, path, caption, buttons=None):
        self.files.append((kind, path))

    def answer(self, *a):
        pass

    def drop_buttons(self, *a):
        pass

    def last(self):
        return self.sent[-1]

    def data(self, label_start, back=1):
        """callback data of the button whose label starts with label_start in the last `back`-th message"""
        for row in self.sent[-back][1] or []:
            for lab, d in row:
                if lab.startswith(label_start):
                    return d
        raise KeyError(label_start)


class Clock:
    def __init__(self, dt):
        self.t = dt.timestamp()

    def __call__(self):
        return self.t


def setup(approval=False):
    d = tempfile.mkdtemp()
    tg = FakeTG()
    disp = []
    clock = Clock(datetime(2026, 12, 8, 8, 0, tzinfo=UK))
    s = Studio(FileStore(Path(d) / "state.json"), tg, ADMIN, dispatch=lambda w, i: disp.append((w, i)), clock=clock,
               log=lambda *a: None)
    if approval:                                       # the optional "ask me before producing" mode
        s.store.transact(lambda st: s.ch(st)["settings"].__setitem__("script_approval", True))
    return s, tg, disp, clock


uid = [0]


def msg(s, text, frm=ADMIN):
    uid[0] += 1
    s.handle({"update_id": uid[0], "message": {"from": {"id": int(frm)}, "chat": {"id": int(frm)}, "text": text}})


def tap(s, data, frm=ADMIN, update_id=None):
    if update_id is None:
        uid[0] += 1
        update_id = uid[0]
    s.handle({"update_id": update_id, "callback_query": {"id": "cb", "from": {"id": int(frm)}, "data": data,
                                                          "message": {"message_id": 5}}})


def run_jobs(s, ai=MockAI()):
    """What the listener's worker thread does."""
    while True:
        st = s.store.load()
        q = [j for j in st["jobs"].values() if j["status"] == "queued"]
        if not q:
            return
        j = q[0]
        c = s.ch(st)
        if j["kind"] == "ideas":
            s.ideas_ready(j["id"], ai.ideas(c, s.cfg))
        else:
            e = c["episodes"][j["ep"]]
            s.script_ready(j["id"], ai.script(c["ideas"][e["idea"]], e, j.get("notes", "")))


def ep_of(s, eid="ep6"):
    return s.ch(s.store.load())["episodes"][eid]


def test_flow():
    """The simplified daily workflow (user, 2026-12-07), Roblox-bot style: plain replies, no script approval."""
    s, tg, disp, clock = setup()
    msg(s, "/start", frm="999")                                     # unauthorised users get nothing
    assert not tg.sent
    msg(s, "/start")
    assert "Main menu" in tg.last()[0] and tg.last()[0].startswith("🗝️ CHANNEL 2") and "1-5" in tg.last()[0]
    n = len(tg.sent)
    s.handle({"update_id": uid[0], "message": {"from": {"id": 111}, "text": "/start"}})   # duplicate update id
    assert len(tg.sent) == n
    # 09:00: five ideas, top-rated first, plain text, no buttons
    s.tick()
    assert not s.store.load()["jobs"]
    clock.t = datetime(2026, 12, 8, 9, 0, 30, tzinfo=UK).timestamp()
    s.tick()
    s.tick()
    assert len(s.store.load()["jobs"]) == 1
    run_jobs(s)
    text, rows = tg.last()
    assert "of today: ideas" in text and rows is None and "60 minutes" in text
    first = text.split("\n1. ")[1].split("\n")[0]
    assert first.startswith("Test idea") and first.endswith(".5: What if the Moon vanished?")   # score 85 = #1
    # "new" -> a fresh list; the old one is closed (a late "1" can't pick from it)
    msg(s, "new")
    run_jobs(s)
    assert "of today: ideas" in tg.last()[0]
    c = s.ch(s.store.load())
    assert c["batches"][-2]["closed"] == "new" and not c["batches"][-1].get("closed")
    # "2" picks; a double "2" does nothing more
    msg(s, "2")
    msg(s, "2")
    c = s.ch(s.store.load())
    assert len(c["episodes"]) == 1 and "No idea list is open" in tg.last()[0]
    eid = next(iter(c["episodes"]))
    # research + script run by themselves and production starts within the limits (no approval message)
    run_jobs(s)
    prods = [d for d in disp if d[0] == "c2-studio-produce.yml"]
    assert len(prods) == 1 and prods[0][1] == {"ep": eid, "version": "1", "mode": "mock"}, prods
    assert "Script done" in tg.last()[0] and ep_of(s, eid)["status"] == "producing"
    assert ep_of(s, eid)["approvals"][-1]["auto"] is True
    for stg in ("started", "started", "assets", "assembly"):
        s.progress(eid, stg)
    assert sum("Production started" in t for t, _ in tg.sent) == 1
    s.video_ready(eid, {"title": "T", "description": "D", "hashtags": ["#shorts"], "duration": 60.4,
                        "telegram_path": "x.mp4"}, 785)
    text = tg.last()[0]
    assert tg.files[-1] == ("video", "x.mp4") and "Video finished" in text and "785" in text and '"post"' in text
    # natural-language changes -> v2 (v1 kept); "redo" works the same way
    msg(s, "Make the ending brighter and the title punchier")
    assert ep_of(s, eid)["status"] == "producing" and ep_of(s, eid)["revision"]["notes"].startswith("Make the")
    s.video_ready(eid, {"title": "T2", "description": "D", "hashtags": [], "duration": 59.0}, 0)
    assert "version 2" in tg.last()[0]
    # "post": refused until the channel is connected, then public needs the switch, "post private" works
    msg(s, "post")
    assert "isn't connected" in tg.last()[0] and ep_of(s, eid)["status"] == "review"
    s.store.transact(lambda st: s.ch(st).__setitem__("youtube_channel", {"id": "UCmm", "title": "MinuteMayhemTV"}))
    msg(s, "post")
    assert "switched off" in tg.last()[0] and not [d for d in disp if d[0] == "c2-studio-publish.yml"]
    s.store.transact(lambda st: s.ch(st)["settings"].__setitem__("public_allowed", True))
    msg(s, "post")
    msg(s, "post")                                                  # twice = one upload
    ups = [d for d in disp if d[0] == "c2-studio-publish.yml"]
    assert len(ups) == 1 and ups[0][1] == {"ep": eid, "version": "2", "action": "publish"}
    assert "No finished video is waiting" in tg.last()[0]
    s.published(eid, "abc123", "public")
    assert "youtube.com/shorts/abc123" in tg.last()[0]
    print("flow ok")


def test_auto_pick_skip_custom_schedule():
    s, tg, disp, clock = setup()
    clock.t = datetime(2026, 12, 8, 9, 0, 30, tzinfo=UK).timestamp()
    # the stickman bot is reading the shared bot: the list waits, the 60 minutes start when it's sent
    busy = [True]
    s.busy = lambda: busy[0]
    s.tick()
    run_jobs(s)
    assert not any("of today: ideas" in t for t, _ in tg.sent)
    clock.t += 1800
    busy[0] = False
    s.tick()
    assert "of today: ideas" in tg.last()[0]
    clock.t += 3500
    s.tick()
    assert not s.ch(s.store.load())["episodes"]                     # not yet 60 minutes since sending
    clock.t += 200
    s.tick()
    c = s.ch(s.store.load())
    e = next(iter(c["episodes"].values()))
    assert ".5: What if" in e["title"] and "top-rated" in tg.last()[0]
    s.tick()
    assert len(s.ch(s.store.load())["episodes"]) == 1
    # next day: "skip" -> nothing; auto-pick off -> nothing after 60 min
    clock.t = (datetime.fromtimestamp(clock.t, UK).replace(hour=9, minute=0, second=30) + timedelta(days=1)).timestamp()
    s.tick()
    run_jobs(s)
    msg(s, "skip")
    assert "no video for this slot" in tg.last()[0]
    clock.t += 7200
    s.tick()
    assert len(s.ch(s.store.load())["episodes"]) == 1
    tap(s, "s:auto")
    assert s.setting(s.ch(s.store.load()), "auto_pick") is False
    clock.t = (datetime.fromtimestamp(clock.t, UK).replace(hour=9, minute=0, second=30) + timedelta(days=1)).timestamp()
    s.tick()
    run_jobs(s)
    assert "Auto-pick is off" in tg.last()[0]
    clock.t += 7200
    s.tick()
    assert len(s.ch(s.store.load())["episodes"]) == 1
    # over the monthly cap: no auto-production, the user is told
    tap(s, "s:auto")
    s.store.transact(lambda st: s.ch(st)["settings"].__setitem__("credit_budget", 100))
    clock.t = (datetime.fromtimestamp(clock.t, UK).replace(hour=9, minute=0, second=30) + timedelta(days=1)).timestamp()
    s.tick()
    run_jobs(s)
    clock.t += 3700
    s.tick()
    assert "monthly cap" in tg.last()[0] and len(s.ch(s.store.load())["episodes"]) == 1
    # a custom idea by ordinary message; over the cap -> skipped (never a budget increase by itself), kept in drafts
    msg(s, "What if you were stuck in a lift for a week?")
    run_jobs(s)
    c = s.ch(s.store.load())
    e = [x for x in c["episodes"].values() if "lift" in c["ideas"][x["idea"]]["title"]][0]
    assert e["status"] == "saved" and "Skipped" in tg.last()[0] and "Nothing was spent" in tg.last()[0]
    s.store.transact(lambda st: s.ch(st)["settings"].__setitem__("credit_budget", 100000))
    tap(s, f"e:open:{e['id']}")                                     # the user may still make it later
    msg(s, "approve")
    assert ep_of(s, e["id"])["status"] in ("queued", "producing")
    # short unclear text with nothing waiting -> help, not a production
    n = len(s.ch(s.store.load())["episodes"])
    msg(s, "hmm ok")
    assert "Reply in plain words" in tg.last()[0] and len(s.ch(s.store.load())["episodes"]) == n
    # schedule 6pm (public on), reject
    s.store.transact(lambda st: s.ch(st).update(youtube_channel={"id": "UCmm", "title": "MinuteMayhemTV"}))
    s.store.transact(lambda st: s.ch(st)["settings"].__setitem__("public_allowed", True))
    first = next(iter(s.ch(s.store.load())["episodes"]))
    s.store.transact(lambda st: s.ch(st)["episodes"][first].update(status="producing"))
    s.video_ready(first, {"title": "A", "description": "D", "hashtags": [], "duration": 60}, 785)
    msg(s, "schedule 6pm")
    sch = [d for d in disp if d[0] == "c2-studio-publish.yml"][-1][1]
    assert sch["action"] == "schedule" and datetime.fromtimestamp(int(sch["publish_at"]), UK).hour == 18
    s.store.transact(lambda st: s.ch(st)["episodes"][first].update(status="review"))
    msg(s, "reject")
    assert ep_of(s, first)["status"] == "rejected"
    print("auto-pick/skip/custom/schedule ok")


def test_queue_budget_pause_schedule():
    s, tg, disp, clock = setup(approval=True)
    clock.t = datetime(2026, 12, 8, 7, 0, tzinfo=UK).timestamp()
    eids = []
    for k in range(4):
        msg(s, "/custom")
        msg(s, f"What if test {k}?")
        run_jobs(s)
        eids.append(sorted(s.ch(s.store.load())["episodes"], key=lambda x: int(x[2:]))[-1])
    msg(s, "/pause")
    for k in range(4):
        tap(s, f"sc:ok:{eids[k]}:1")
    assert not [d for d in disp if d[0] == "c2-studio-produce.yml"]
    c = s.ch(s.store.load())
    assert c["queue"] == eids
    tap(s, f"q:top:{eids[2]}")
    tap(s, f"q:rm:{eids[1]}")
    tap(s, f"q:top:{eids[3]}")
    assert s.ch(s.store.load())["queue"] == [eids[3], eids[2], eids[0]]
    # budget: cap below the estimate -> that production is skipped (kept in drafts), the user is told
    def cap(st):
        s.ch(st)["settings"]["credit_budget"] = 10
    s.store.transact(cap)
    msg(s, "/resume")
    assert not [d for d in disp if d[0] == "c2-studio-produce.yml"]
    assert sum("⏭ Skipped" in t for t, _ in tg.sent) == 1 and ep_of(s, eids[3])["status"] == "saved"
    s.store.transact(lambda st: s.ch(st)["settings"].__setitem__("credit_budget", 100000))
    s.tick()
    prods = [d for d in disp if d[0] == "c2-studio-produce.yml"]
    assert len(prods) == 1 and prods[0][1]["ep"] == eids[2]
    # cancel the active production -> the next one starts
    tap(s, f"x:yes:{eids[2]}")
    prods = [d for d in disp if d[0] == "c2-studio-produce.yml"]
    assert len(prods) == 2 and prods[1][1]["ep"] == eids[0]
    # failure after the paid take (write=success): the retry resumes from that run; the take is booked once
    s.store.transact(lambda st: s.ch(st)["settings"].__setitem__("test_mode", False))
    led0 = len(s.ch(s.store.load())["ledger"])
    s.production_failed(eids[0], "write=success plates=failure film=skipped", "url", "4711")
    e0 = ep_of(s, eids[0])
    prods = [d for d in disp if d[0] == "c2-studio-produce.yml"]
    assert e0["status"] == "producing" and prods[-1][1]["resume_run"] == "4711" and prods[-1][1]["mode"] == "real"
    led = s.ch(s.store.load())["ledger"]
    assert len(led) == led0 + 1 and led[-1]["credits"] == e0["scripts"][-1]["cost"]["credits"]
    # a failure in the writing stage (nothing paid) retries from scratch; the second failure parks it
    s.production_failed(eids[0], "write=failure plates=skipped film=skipped", "url", "4712")
    assert ep_of(s, eids[0])["status"] == "saved" and len(s.ch(s.store.load())["ledger"]) == led0 + 1
    def again(st):                                                         # the resumed run delivers
        c = s.ch(st)
        c["episodes"][eids[0]].update(status="producing")
        c["active"] = eids[0]
    s.store.transact(again)
    s.video_ready(eids[0], {"title": "t"}, 785)
    assert len(s.ch(s.store.load())["ledger"]) == led0 + 1 and "take_ledgered" not in ep_of(s, eids[0])
    s.store.transact(lambda st: s.ch(st)["episodes"][eids[0]].update(status="saved", videos=[]))
    s.store.transact(lambda st: s.ch(st)["settings"].__setitem__("test_mode", True))
    # scheduling is refused while public publishing is off
    s.store.transact(lambda st: s.ch(st)["episodes"][eids[0]].update(status="review", videos=[{"title": "x"}]))
    tap(s, f"v:at{int(clock.t) + 86400}:{eids[0]}:1")
    assert "Scheduling needs public" in tg.last()[0]
    s.store.transact(lambda st: s.ch(st)["settings"].__setitem__("public_allowed", True))
    tap(s, f"v:at{int(clock.t) + 86400}:{eids[0]}:1")
    assert [d for d in disp if d[0] == "c2-studio-publish.yml"][-1][1]["action"] == "schedule"
    s.published(eids[0], "vid9", "private", publish_at=int(clock.t) + 86400)
    assert ep_of(s, eids[0])["status"] == "scheduled"
    # after publication time + 24 h: one analytics report dispatch
    clock.t += 86400 * 2 + 60
    s.tick()
    s.tick()
    an = [d for d in disp if d[0] == "c2-studio-publish.yml" and d[1]["action"].startswith("analytics")]
    assert len(an) == 1 and an[0][1]["action"] == "analytics:24 hours", an
    s.analytics_report(eids[0], "24 hours", {"views": 120, "likes": 9, "unavailable": ["retention"]})
    assert "120 views" in tg.last()[0]
    for cmd in ("/status", "/queue", "/review", "/drafts", "/schedule", "/analytics", "/costs", "/settings",
                "/help", "/cancel"):
        msg(s, cmd)
        assert tg.last()[0].startswith("🗝️ CHANNEL 2"), cmd
    print("queue/budget/pause/schedule ok")


def test_script_failure_retry():
    """The meteorite incident: the script fails twice -> the idea and draft are kept, a Retry button appears, a retry
    continues from the draft, double taps make one job, nothing is dispatched (no spending) until approval."""
    s, tg, disp, clock = setup(approval=True)
    msg(s, "/custom")
    msg(s, "What if a meteorite crashed through your roof?")
    st = s.store.load()
    jid = next(iter(st["jobs"]))
    eid = next(iter(s.ch(st)["episodes"]))
    s.job_failed(jid, "malformed JSON: Expecting ':' delimiter", draft='{"title": "draft one"')
    j = s.store.load()["jobs"][jid]
    assert j["status"] == "queued" and j["draft"].startswith('{"title"')      # retried from the draft
    s.job_failed(jid, "malformed JSON again", draft='{"title": "draft two"')
    e = ep_of(s, eid)
    assert e["status"] == "script_failed" and e["idea"] in s.ch(s.store.load())["ideas"]
    text = tg.last()[0]
    assert "Your selection is saved" in text and "Nothing was spent" in text and "Retry continues" in text
    retry = tg.data("🔁 Retry")
    msg(s, "/drafts")
    assert "script failed" in tg.last()[0]
    tap(s, retry)
    tap(s, retry)                                                             # double tap
    jobs = [j for j in s.store.load()["jobs"].values() if j["status"] == "queued"]
    assert len(jobs) == 1 and jobs[0]["draft"] == '{"title": "draft two"', jobs
    # invalid output is never passed on: a bad script goes back to repair, not to the user
    bad = MockAI().script({"title": "x"}, e)
    bad["voice_text"] = "[x] other words entirely"
    s.script_ready(jobs[0]["id"], bad)
    assert ep_of(s, eid)["status"] == "researching" and s.store.load()["jobs"][jobs[0]["id"]]["status"] == "queued"
    run_jobs(s)
    e = ep_of(s, eid)
    assert e["status"] == "script_ready" and len(e["scripts"]) == 1
    assert not disp                                                           # nothing started before approval
    tap(s, tg.data("✅ Approve"))
    assert [d[0] for d in disp] == ["c2-studio-produce.yml"] and disp[0][1]["mode"] == "mock"
    print("failure/retry ok")


def test_youtube_connection():
    s, tg, disp, clock = setup()
    msg(s, "/settings")
    assert "not connected yet" in tg.last()[0]
    tap(s, "y:test")                                                       # test before confirming: refused
    assert "Confirm the channel first" in tg.last()[0]
    tap(s, "y:check")
    assert disp[-1] == ("c2-studio-publish.yml", {"ep": "-", "version": "0", "action": "whoami"})
    s.youtube_checked({"id": "UCHFDT1uFqnRunOdmbb1Mm6Q", "title": "Never Solved"})   # Channel 1: refused outright
    assert "never use" in tg.last()[0] and not s.ch(s.store.load()).get("youtube_pending")
    s.youtube_checked({"id": "UCother", "title": "Something Else", "analytics": "ok"})
    assert "⚠" in tg.last()[0]
    s.youtube_checked({"id": "UCmm123", "title": "Minute Mayhem", "analytics": "ok"})
    assert "Channel ID: UCmm123" in tg.last()[0] and "⚠" not in tg.last()[0]
    tap(s, "y:ok:UCother")                                                 # stale button: refused
    assert "out of date" in tg.last()[0]
    tap(s, "y:ok:UCmm123")
    assert s.ch(s.store.load())["youtube_channel"]["id"] == "UCmm123"
    tap(s, "s:pub")                                                        # public: refused before the tests
    assert "unlocks after" in tg.last()[0]
    tap(s, "y:test")
    assert "PRIVATE" in tg.last()[0]
    n = len(disp)
    tap(s, "y:testgo")
    tap(s, "y:testgo")                                                     # double tap: one test upload
    assert len(disp) == n + 1 and disp[-1][1]["action"] == "test-private"
    s.store.transact(lambda st: s.ch(st).__setitem__("private_test_ok", True))
    tap(s, "y:test")
    assert "already passed" in tg.last()[0]
    tap(s, "y:pubcheckgo")
    assert disp[-1][1]["action"] == "check-public"
    s.store.transact(lambda st: s.ch(st).__setitem__("public_check", "ok"))
    tap(s, "s:pub")
    assert s.setting(s.ch(s.store.load()), "public_allowed") is True
    print("youtube connection ok")


class FakeWeb:
    """Google + the callback page + ntfy.sh, as seen by webauth.Connector."""
    def __init__(self, page=True):
        self.page, self.msgs, self.revoked, self.calls = page, [], [], []

    def __call__(self, url, data=None):
        import json
        import webauth
        self.calls.append(url.split("?")[0])
        if url == webauth.REDIRECT:
            return (200, b"<!-- minute-mayhem-oauth -->") if self.page else (404, b"")
        if url.startswith("https://accounts.google.com"):
            return 200, b"Sign in"
        if url.startswith(webauth.RELAY):
            return 200, "\n".join(json.dumps({"event": "message", "message": m}) for m in self.msgs).encode()
        if url.endswith("/token"):
            return 200, json.dumps({"access_token": "AT", "refresh_token": "RT-" + data["code"],
                                    "scope": webauth.SCOPES}).encode()
        if url.endswith("/revoke"):
            self.revoked.append(data["token"])
            return 200, b""
        raise AssertionError(url)

    def google_redirect(self, session, code=None, error=None):
        """What the callback page posts after Google sends Safari back (see e2e_webauth.py for the real page)."""
        import json
        import webauth
        _, nonce, pub = session.state.split(".")[:3]
        body = {"code": code, "state": session.state} if code else {"error": error, "state": session.state}
        self.msgs.append(webauth.encrypt_to(webauth.unb64u(pub), webauth.unb64u(nonce), json.dumps(body)))


class FakeChannelAPI:
    def __init__(self, cid, title):
        self.me = {"id": cid, "title": title}

    def whoami(self):
        return dict(self.me)

    def analytics_ok(self):
        return "ok"


def test_iphone_connect():
    import os
    os.environ.update(C2_YT_WEB_CLIENT_ID="web.apps.googleusercontent.com", C2_YT_WEB_CLIENT_SECRET="WEB-SECRET-xyz",
                      TELEGRAM_BOT_TOKEN="1:tok")
    import webauth
    s, tg, disp, clock = setup()
    web, login = FakeWeb(page=False), {"who": ("UCmm123", "Minute Mayhem")}
    s.connector = webauth.Connector(s, "StudioBot", fetch=web, youtube=lambda at: FakeChannelAPI(*login["who"]),
                                    clock=clock, run="run1")
    tap(s, "y:connect")                                                    # Pages not on yet: told what to fix
    assert "not online yet" in tg.last()[0] and not s.connector.session
    web.page = True
    tap(s, "y:connect")
    text, rows = tg.last()
    url = rows[0][0][1]
    assert url.startswith("https://accounts.google.com/o/oauth2/v2/auth?") and "never passes through Telegram" in text
    sess = s.connector.session
    assert sess.verifier not in url and "WEB-SECRET" not in url
    s.connector.step()
    assert s.connector.session and not sess.done                           # nothing posted yet: waits
    # 1. the user picked Never Solved: revoked, nothing stored
    web.google_redirect(sess, code="4/ns")
    login["who"] = ("UCHFDT1uFqnRunOdmbb1Mm6Q", "Never Solved")
    clock.t += 7
    s.connector.step()
    c = s.ch(s.store.load())
    assert "never use" in tg.last()[0] and web.revoked == ["RT-4/ns"]
    assert not c.get("youtube_vault_pending") and not c.get("youtube_connect")
    # 2. a second attempt with Minute Mayhem: pending until confirmed, the refresh token sealed
    tap(s, "y:connect")
    sess = s.connector.session
    web.msgs.clear()
    web.google_redirect(sess, code="4/mm")
    login["who"] = ("UCmm123", "Minute Mayhem")
    clock.t += 7
    s.connector.step()
    c = s.ch(s.store.load())
    assert "Channel ID: UCmm123" in tg.last()[0] and c["youtube_vault_pending"]["channel_id"] == "UCmm123"
    assert "RT-4/mm" not in str(s.store.load()) and "4/mm" not in str(tg.sent)    # never in state or Telegram
    assert not c.get("youtube_vault")
    clock.t += 7
    s.connector.step()                                                     # the same message again: no 2nd run
    assert "Channel ID" in tg.last()[0]
    tap(s, "y:ok:UCmm123")
    c = s.ch(s.store.load())
    assert c["youtube_channel"]["id"] == "UCmm123" and webauth.unseal(c["youtube_vault"]) == "RT-4/mm"
    assert not c.get("youtube_vault_pending")
    # 3. expiry, cancel, and a listener restart mid-sign-in
    tap(s, "y:connect")
    clock.t += 16 * 60
    s.connector.step()
    assert "expired" in tg.last()[0] and not s.ch(s.store.load()).get("youtube_connect")
    tap(s, "y:connect")
    tap(s, "y:cancel")
    assert "Cancelled" in tg.last()[0]
    tap(s, "y:connect")
    s2 = webauth.Connector(s, "StudioBot", fetch=web, clock=clock, run="run2")
    s2.recover()
    assert "restarted" in tg.last()[0] and not s.ch(s.store.load()).get("youtube_connect")
    # 4. rejecting a pending login revokes it
    s.connector.session = None
    tap(s, "y:connect")
    sess = s.connector.session
    web.msgs.clear()
    web.google_redirect(sess, code="4/x")
    login["who"] = ("UCzzz", "Other Channel")
    clock.t += 7
    s.connector.step()
    assert "⚠ The name is not" in tg.last()[0]
    tap(s, "y:no")
    c = s.ch(s.store.load())
    assert "RT-4/x" in web.revoked and not c.get("youtube_vault_pending")
    assert webauth.unseal(c["youtube_vault"]) == "RT-4/mm"                 # the confirmed login is untouched
    # 5. denied on Google's page
    tap(s, "y:connect")
    web.msgs.clear()
    web.google_redirect(s.connector.session, error="access_denied")
    clock.t += 7
    s.connector.step()
    assert "access_denied" in tg.last()[0]
    print("iphone connect ok")


PASS = {"pass": True, "facts_ok": True, "fact_problems": [], "creative_score": 82, "creative_problems": [],
        "technical_problems": [], "fix_notes": "", "summary": "Facts check out; strong hook; score 82."}


def real_setup():
    s, tg, disp, clock = setup()
    s.store.transact(lambda st: s.ch(st).update(youtube_channel={"id": "UCmm", "title": "MinuteMayhemTV"}))
    s.store.transact(lambda st: s.ch(st)["settings"].update(public_allowed=True, test_mode=False))
    return s, tg, disp, clock


def at(clock, h, m=0, day=8):
    clock.t = datetime(2026, 12, day, h, m, tzinfo=UK).timestamp()


def produce(s, eid, gate, clock=None, path="v.mp4"):
    """What c2-studio-produce.yml reports at the end."""
    s.video_ready(eid, {"title": "T", "description": "D", "hashtags": ["#shorts"], "duration": 61,
                        "telegram_path": path, "gate": gate}, 0 if ep_of(s, eid)["videos"] else 790)


def test_two_slots_autopublish():
    """Fully automatic (user, 2026-12-07): two slots a day, auto-pick, quality gate, automatic public upload at
    12:00 / 19:00 (late = when ready), one picture-only correction on a failed gate, never a mock video."""
    s, tg, disp, clock = real_setup()
    at(clock, 8, 59)
    s.tick()
    assert not s.store.load()["jobs"]
    at(clock, 9, 0)
    s.tick()
    s.tick()
    jobs = list(s.store.load()["jobs"].values())
    assert len(jobs) == 1 and jobs[0]["slot"] == 0 and jobs[0]["date"] == "2026-12-08"
    assert ("c2-credits.yml", {}) in disp                                    # the real balance, at each slot
    run_jobs(s)
    assert "Video 1 of today" in tg.last()[0] and "12:00" in tg.last()[0]
    # nobody answers: the top-rated idea after 60 minutes, production starts by itself (real mode)
    at(clock, 10, 1)
    s.tick()
    run_jobs(s)
    c = s.ch(s.store.load())
    e1 = next(iter(c["episodes"].values()))
    assert e1["slot"] == 0 and datetime.fromtimestamp(e1["slot_target"], UK).hour == 12
    prods = [d for d in disp if d[0] == "c2-studio-produce.yml"]
    assert len(prods) == 1 and prods[0][1]["mode"] == "real"
    # finished at 11:20 and passed the gate: scheduled public for 12:00, no "post" needed
    at(clock, 11, 20)
    produce(s, e1["id"], PASS)
    ups = [d for d in disp if d[0] == "c2-studio-publish.yml"]
    assert len(ups) == 1 and ups[0][1]["action"] == "schedule"
    assert datetime.fromtimestamp(int(ups[0][1]["publish_at"]), UK).strftime("%H:%M") == "12:00"
    e = ep_of(s, e1["id"])
    assert e["status"] == "uploading" and e["approvals"][-1]["auto"] is True and "passed the quality" in tg.last()[0]
    assert not tg.files                                         # the video is sent with the link, after the upload
    s.published(e1["id"], "yt1", "private", publish_at=int(ups[0][1]["publish_at"]), video_path="/tmp/v.mp4")
    s.published(e1["id"], "yt1", "private", publish_at=int(ups[0][1]["publish_at"]), video_path="/tmp/v.mp4")
    assert tg.files == [("video", "/tmp/v.mp4")] and "goes public at" in tg.last()[0]
    assert "TITLE: T" in tg.last()[0] and "790" in tg.last()[0]
    at(clock, 12, 1)
    s.tick()
    s.tick()
    assert sum("Now public" in t for t, _ in tg.sent) == 1 and ep_of(s, e1["id"])["status"] == "published"
    # 14:00: the second slot; its ideas are told to differ from today's first video
    at(clock, 14, 0)
    s.tick()
    j2 = [j for j in s.store.load()["jobs"].values() if j.get("slot") == 1][0]
    assert e1["title"] in j2["note"]
    run_jobs(s)
    assert "Video 2 of today" in tg.last()[0] and "19:00" in tg.last()[0]
    msg(s, "3")
    run_jobs(s)
    e2 = [e for e in s.ch(s.store.load())["episodes"].values() if e["slot"] == 1][0]
    # the gate fails: NOT published; one picture-only correction (same narration, no credits) starts by itself
    at(clock, 17, 0)
    bad = dict(PASS, **{"pass": False, "creative_score": 61, "creative_problems": ["8-12 s: static wide shot"],
                       "fix_notes": "Replace the static wide at 8-12 s with a tracking shot."})
    produce(s, e2["id"], bad)
    e = ep_of(s, e2["id"])
    prods = [d for d in disp if d[0] == "c2-studio-produce.yml"]
    assert e["status"] == "producing" and e["revision"]["auto"] and "tracking shot" in e["revision"]["notes"]
    assert prods[-1][1] == {"ep": e2["id"], "version": "2", "mode": "real", "engine": "hybrid"} and "NOT published" in tg.last()[0]
    assert len([d for d in disp if d[0] == "c2-studio-publish.yml"]) == 1
    # the corrected version passes at 19:40 (late): public now, when ready
    at(clock, 19, 40)
    produce(s, e2["id"], PASS)
    up = [d for d in disp if d[0] == "c2-studio-publish.yml"][-1][1]
    assert up == {"ep": e2["id"], "version": "2", "action": "publish"}
    # an upload failure retries once by itself, then waits for the user
    s.publish_failed(e2["id"], "HTTPError 503")
    assert [d for d in disp if d[0] == "c2-studio-publish.yml"][-1][1]["action"] == "publish"
    s.publish_failed(e2["id"], "HTTPError 503")
    assert ep_of(s, e2["id"])["status"] == "review" and "nothing was published" in tg.last()[0]
    ups_of = lambda: [d for d in disp if d[0] == "c2-studio-publish.yml" and d[1]["action"] in ("publish", "schedule")]
    n_up = len(ups_of())
    # next day: the bot was down until 14:30 -> the 09:00 slot is skipped, never made late; 14:00 runs
    at(clock, 14, 30, day=9)
    s.tick()
    jobs = [j for j in s.store.load()["jobs"].values() if j.get("date") == "2026-12-09"]
    assert [j["slot"] for j in jobs] == [1]
    run_jobs(s)
    # a second gate failure after the correction, and a gate that couldn't run: never published, user told
    msg(s, "1")
    run_jobs(s)
    e3 = [e for e in s.ch(s.store.load())["episodes"].values() if e.get("slot") == 1 and e["id"] != e2["id"]][0]
    s.store.transact(lambda st: s.ch(st)["episodes"][e3["id"]].update(auto_fixed=True))
    produce(s, e3["id"], bad)
    assert ep_of(s, e3["id"])["status"] == "review" and "after one automatic correction" in tg.last()[0]
    assert len(ups_of()) == n_up
    # pause: no ideas at the slot time, nothing auto-picked, finished videos wait
    msg(s, "/pause")
    at(clock, 9, 5, day=10)
    s.tick()
    assert not [j for j in s.store.load()["jobs"].values() if j.get("date") == "2026-12-10"]
    msg(s, "/resume")
    assert [j for j in s.store.load()["jobs"].values() if j.get("date") == "2026-12-10"]
    print("two slots / auto-publish / gate ok")


def test_credits_and_mock():
    s, tg, disp, clock = real_setup()
    # the real ElevenLabs balance is too low (the stickman bot shares the account): the slot is skipped
    at(clock, 9, 0)
    s.balance({"remaining": 300, "limit": 30000})
    s.tick()
    run_jobs(s)
    at(clock, 10, 1)
    s.tick()
    assert not s.ch(s.store.load())["episodes"] and "ElevenLabs account has 300" in tg.last()[0]
    # enough again; the production's own check before the paid take finds too few: skipped, nothing booked
    s.balance({"remaining": 30000, "limit": 30000})
    msg(s, "What if the Sun went out for a minute?")
    run_jobs(s)
    eid = next(iter(s.ch(s.store.load())["episodes"]))
    assert ep_of(s, eid)["status"] == "producing"
    s.no_credits(eid, "the ElevenLabs account has 200 credits left")
    c = s.ch(s.store.load())
    assert ep_of(s, eid)["status"] == "saved" and not c["active"] and not c["ledger"] and "Skipped" in tg.last()[0]
    # test mode: a mock video is never published, even with a passed gate
    s.store.transact(lambda st: s.ch(st)["settings"].update(test_mode=True))
    tap(s, f"e:open:{eid}")
    msg(s, "approve")
    produce(s, eid, PASS)
    assert ep_of(s, eid)["status"] == "review" and not [d for d in disp if d[0] == "c2-studio-publish.yml"]
    # auto-publish off: it waits for "post"
    s.store.transact(lambda st: s.ch(st)["settings"].update(test_mode=False, auto_publish=False))
    # publish times never collide: two finished videos for the same slot get 12:00 and 19:00
    s2, tg2, disp2, clock2 = real_setup()
    at(clock2, 8, 0)
    def two(st):
        c = s2.ch(st)
        for k, eid in enumerate(("ep1", "ep2")):
            c["episodes"][eid] = {"id": eid, "status": "uploading" if k == 0 else "producing", "slot": 0,
                                  "slot_target": s2.slot_time(c, 0, "2026-12-08"), "youtube": {}, "videos": [],
                                  "publish_target": s2.slot_time(c, 0, "2026-12-08") if k == 0 else None}
    s2.store.transact(two)
    c = s2.ch(s2.store.load())
    assert datetime.fromtimestamp(s2.publish_time(c, "ep2"), UK).hour == 19
    from bot import parse_slots
    assert parse_slots("09:00 12:00 14:00 19:00") == [{"ideas": "09:00", "publish": "12:00"},
                                                       {"ideas": "14:00", "publish": "19:00"}]
    assert parse_slots("09:00 09:30") is None and parse_slots("14:00 19:00 09:00 12:00") is None
    print("credits / mock / times ok")


def test_claude_limit_resume():
    """The Claude plan's usage limit (shared with the user's own sessions) pauses, never fails, a production; it
    resumes from the same run after the reset, the voice take is booked once, nothing is re-paid or published."""
    from ai import ClaudeAI, ClaudeLimit
    s, tg, disp, clock = real_setup()
    at(clock, 10, 0)
    msg(s, "What if the Sun went out for a minute?")
    run_jobs(s)
    eid = s.ch(s.store.load())["active"]
    # the film step hits the limit: paused, the run is the checkpoint, the take booked once
    s.claude_limited(eid, "film", int(clock.t) + 3 * 3600, "555", True)
    s.production_failed(eid, "write=success plates=success film=failure", "u", "555")   # ignored: not a failure
    c = s.ch(s.store.load())
    e = ep_of(s, eid)
    assert e["status"] == "queued" and e["resume_run"] == "555" and not e.get("failures") and not c["active"]
    assert len(c["ledger"]) == 1 and "usage limit" in tg.last()[0] and "resumes by itself" in tg.last()[0]
    n = len([d for d in disp if d[0] == "c2-studio-produce.yml"])
    clock.t += 3600
    s.tick()
    assert len([d for d in disp if d[0] == "c2-studio-produce.yml"]) == n                 # waits for the reset
    clock.t += 2 * 3600 + 60
    s.tick()
    prods = [d for d in disp if d[0] == "c2-studio-produce.yml"]
    assert len(prods) == n + 1 and prods[-1][1]["resume_run"] == "555"
    # the gate hits it on the resumed run: the finished film is the checkpoint now; still booked once
    s.claude_limited(eid, "gate", int(clock.t) + 600, "556", True)
    assert ep_of(s, eid)["resume_run"] == "556" and len(s.ch(s.store.load())["ledger"]) == 1
    clock.t += 1000
    s.tick()
    assert [d for d in disp if d[0] == "c2-studio-produce.yml"][-1][1]["resume_run"] == "556"
    produce(s, eid, PASS)
    assert len(s.ch(s.store.load())["ledger"]) == 1                                       # never twice
    # the watchdog: producing without a run -> back in the queue, restarted from the checkpoint
    s2, tg2, disp2, clock2 = real_setup()
    at(clock2, 10, 0)
    msg(s2, "What if the Moon split in two?")
    run_jobs(s2)
    e2 = s2.ch(s2.store.load())["active"]
    s2.stalled(e2, "its production run had stopped")
    assert len([d for d in disp2 if d[0] == "c2-studio-produce.yml"]) == 2 and "stalled" in tg2.sent[-1][0]
    # ideas/script jobs wait too, and ClaudeAI never "repairs" a limit message
    jid = "ideas-x"
    s2.store.transact(lambda st: st["jobs"].__setitem__(jid, {"id": jid, "kind": "ideas", "status": "running",
                                                              "created": 1, "owner": "r"}))
    s2.job_limited(jid, int(clock2.t) + 600)
    assert s2.store.load()["jobs"][jid]["status"] == "queued" and s2.claude_waiting(s2.ch(s2.store.load()))
    calls = []
    ai = ClaudeAI(runner=lambda *a: calls.append(1) or "You've hit your 5-hour limit · resets 1:20am (UTC)")
    try:
        ai.ideas(s2.ch(s2.store.load()), s2.cfg)
        raise AssertionError("no ClaudeLimit")
    except ClaudeLimit as ex:
        assert ex.reset and len(calls) == 1
    # a slot is never started in its last hour (the first deploy started yesterday's 14:00 slot at midnight)
    s3, tg3, disp3, clock3 = real_setup()
    at(clock3, 23, 57)
    s3.tick()
    assert not s3.store.load()["jobs"]
    print("claude limit / resume / watchdog ok")


def test_claude_run_usage():
    from claude_run import parse_run
    from ai import limit_reset
    ok = '{"type":"result","result":"DONE","num_turns":40,"duration_ms":61000,"total_cost_usd":3.2,' \
         '"usage":{"input_tokens":10,"cache_read_input_tokens":900000,"output_tokens":20000}}'
    text, u = parse_run(ok, "")
    assert text.startswith("DONE") and u["turns"] == 40 and u["output_tokens"] == 20000 and u["seconds"] == 61
    assert limit_reset(text) is None
    lim = '{"type":"result","is_error":true,"result":"You\'ve hit your weekly limit · resets 4pm (UTC)","usage":{}}'
    text, u = parse_run(lim, "")
    assert limit_reset(text)                       # the limit is still detected through the JSON answer
    text, u = parse_run("plain old text", "err")
    assert u is None and text == "plain old texterr"
    print("claude_run usage ok")


class StickAI(MockAI):
    """A stickman beat sheet (engine 'stickman'): wordless, 0 credits."""
    def script(self, idea, episode, notes="", draft=None):
        s = super().script(idea, episode, notes, draft)
        s.update(narration="", voice_text="", sources=[], words=0, seconds=30, engine="stickman", kit="house",
                 cast=["sam", "mia"], key_object="donut")
        return s


def test_stickman_routing():
    """Stickman episodes (owner pivot 2026-12-14): 0 credits, real mode -> c2-stick-produce.yml, test mode -> the mock job."""
    s, tg, disp, clock = setup()
    s.store.transact(lambda st: s.ch(st)["settings"].update(test_mode=False))
    clock.t = datetime(2026, 12, 8, 9, 0, 30, tzinfo=UK).timestamp()
    s.tick()
    s.tick()
    run_jobs(s, StickAI())
    msg(s, "1")
    run_jobs(s, StickAI())
    prods = [d for d in disp if "produce" in d[0]]
    assert len(prods) == 1 and prods[0][0] == "c2-stick-produce.yml" and prods[0][1]["mode"] == "real", prods
    e = next(iter(s.ch(s.store.load())["episodes"].values()))
    assert e["scripts"][-1]["cost"]["credits"] == 0 and "0 ElevenLabs credits" in e["scripts"][-1]["cost"]["text"]
    print("stickman routing ok")


def test_hybrid_flow():
    """Hybrid stickman (owner, approved 2026-12-15; channels.json engine 'hybrid'): narrated -> real credits for one take,
    real mode -> c2-studio-produce.yml with engine=hybrid (job 'hybrid'), test mode -> the mock job; a story-gate
    rejection parks it in drafts with nothing spent and no retry; a failure after the paid take resumes from it; a
    passed final gate is uploaded PUBLIC at the slot's publish time."""
    s, tg, disp, clock = setup()
    s.store.transact(lambda st: s.ch(st)["settings"].update(test_mode=False))
    clock.t = datetime(2026, 12, 8, 9, 0, 30, tzinfo=UK).timestamp()
    s.tick()
    s.tick()
    run_jobs(s)
    msg(s, "1")
    run_jobs(s)
    prods = [d for d in disp if "produce" in d[0]]
    assert len(prods) == 1 and prods[0][0] == "c2-studio-produce.yml", prods
    assert prods[0][1]["mode"] == "real" and prods[0][1]["engine"] == "hybrid", prods
    c = s.ch(s.store.load())
    eid = c["active"]
    e = c["episodes"][eid]
    sc = e["scripts"][-1]
    assert sc["engine"] == "hybrid" and 0 < sc["cost"]["credits"] < 1000 and "one narrator take" in sc["cost"]["text"]
    assert e["slot_target"] == s.slot_time(c, 0, "2026-12-08", "publish")           # 12:00 UK
    # the pre-production story gate rejects it after its bounded rewrites: drafts, nothing spent, never retried
    s.story_failed(eid, "Story gate: 70/100 (bar 75). Failed: payoff.", "https://run")
    c = s.ch(s.store.load())
    e = c["episodes"][eid]
    assert e["status"] == "saved" and c["active"] is None and eid not in c["queue"] and e.get("story_gate_at")
    assert not [x for x in c["ledger"] if x["ep"] == eid] and "story gate" in tg.last()[0] and "0 credits" in tg.last()[0]
    n = len([d for d in disp if "produce" in d[0]])
    s.tick()
    assert len([d for d in disp if "produce" in d[0]]) == n                          # no automatic retry
    # a second episode: fails AFTER the paid take -> the retry resumes from that run (the take is booked once)
    s2, tg2, disp2, clock2 = setup()
    s2.store.transact(lambda st: s2.ch(st)["settings"].update(test_mode=False))
    clock2.t = datetime(2026, 12, 8, 9, 0, 30, tzinfo=UK).timestamp()
    s2.tick(); s2.tick(); run_jobs(s2); msg(s2, "1"); run_jobs(s2)
    eid2 = s2.ch(s2.store.load())["active"]
    s2.production_failed(eid2, "hybrid write=success (run 77)", "https://run", "77")
    c = s2.ch(s2.store.load())
    assert c["episodes"][eid2]["resume_run"] == "77" and sum(x["credits"] for x in c["ledger"] if x["ep"] == eid2) > 0
    retry = [d for d in disp2 if "produce" in d[0]][-1][1]
    assert retry["resume_run"] == "77" and retry["engine"] == "hybrid", retry
    # it passes the final gate at 11:40 -> scheduled PUBLIC for 12:00
    s2.store.transact(lambda st: s2.ch(st).update(youtube_channel={"id": "UCmm", "title": "Minute Mayhem"}))
    s2.store.transact(lambda st: s2.ch(st)["settings"].update(public_allowed=True, auto_publish=True))
    clock2.t = datetime(2026, 12, 8, 11, 40, tzinfo=UK).timestamp()
    s2.video_ready(eid2, {"ref": {"run_id": "78", "artifact": f"studio-video-{eid2}-v1"}, "gate": {"pass": True, "summary": "ok"}}, 0)
    pub = [d for d in disp2 if d[0] == "c2-studio-publish.yml"][-1][1]
    assert pub["action"] == "schedule" and int(pub["publish_at"]) == s2.slot_time(s2.ch(s2.store.load()), 0, "2026-12-08", "publish")
    # test mode keeps the mock job (never an engine input, never published)
    s3, tg3, disp3, clock3 = setup()
    clock3.t = datetime(2026, 12, 8, 9, 0, 30, tzinfo=UK).timestamp()
    s3.tick(); s3.tick(); run_jobs(s3); msg(s3, "1"); run_jobs(s3)
    p3 = [d for d in disp3 if "produce" in d[0]]
    assert p3 and p3[0][1]["mode"] == "mock" and "engine" not in p3[0][1], p3
    print("hybrid flow ok")


if __name__ == "__main__":
    test_hybrid_flow()
    test_stickman_routing()
    test_claude_run_usage()
    test_claude_limit_resume()
    test_two_slots_autopublish()
    test_credits_and_mock()
    test_auto_pick_skip_custom_schedule()
    test_iphone_connect()
    test_youtube_connection()
    test_script_failure_retry()
    test_flow()
    test_queue_budget_pause_schedule()
    print("ALL OK")
