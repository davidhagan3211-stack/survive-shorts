"""The studio's always-on part: reads Telegram, runs the clock, works through the job list.

Runs inside .github/workflows/c2-studio-bot.yml for up to ~5 h 45 min, then starts its own successor (a GitHub
Actions job may run 6 h at most), so it stays up without any server. State lives on the studio-state branch, so a
restart loses nothing; jobs that were running when a listener stopped are started again.

    python3 channel2/studio/listen.py [--minutes 345] [--mock-ai] [--no-chain]
"""
import argparse
import os
import sys
import threading
import time
import traceback
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import gh  # noqa: E402
import storyroom  # noqa: E402
import tg as tgmod  # noqa: E402
from ai import AIError, ClaudeAI, ClaudeLimit, MockAI  # noqa: E402
from bot import COMMANDS, Studio  # noqa: E402
from store import GitStore  # noqa: E402

RUN = os.environ.get("GITHUB_RUN_ID", "local")


def worker(studio, ai, stop):
    """One job at a time: ideas and scripts (Claude + web research, a few minutes each)."""
    while not stop.is_set():
        try:
            st = studio.store.load()
            if studio.claude_waiting(studio.ch(st)):        # the Claude plan's usage limit: wait for the reset
                stop.wait(60)
                continue
            jobs = sorted((j for j in st["jobs"].values()
                           if j["status"] == "queued" or (j["status"] == "running" and j.get("owner") != RUN)),
                          key=lambda j: j["created"])
            if not jobs:
                stop.wait(10)
                continue
            jid = jobs[0]["id"]

            def claim(s):
                j = s["jobs"][jid]
                if j["status"] == "done" or (j["status"] == "running" and j.get("owner") == RUN):
                    return None
                j["status"], j["owner"], j["started"] = "running", RUN, int(time.time())
                return dict(j)
            job = studio.store.transact(claim, f"studio: run {jid}")
            if not job:
                continue
            c = studio.ch(studio.store.load())
            try:
                if job["kind"] == "ideas":
                    # the story bank's approved reserve first (owner 2026-12-16); generate only when it is empty
                    bank = [] if job.get("note") else storyroom.reserve_ideas(c)
                    studio.ideas_ready(jid, bank or ai.ideas(c, studio.cfg, job.get("note", ""), draft=job.get("draft")))
                elif job["kind"] == "script":
                    e = c["episodes"][job["ep"]]
                    idea = c["ideas"].get(e["idea"], {"title": e["title"]})
                    ready = None if (job.get("notes") or e["scripts"]) else storyroom.bank_script(c, idea)
                    studio.script_ready(jid, ready or ai.script(idea, e, job.get("notes", ""), draft=job.get("draft")))
                    if ready:
                        studio.store.transact(lambda st: storyroom.mark_used(studio.ch(st), idea, e["id"]),
                                              f"studio: bank {idea.get('bank_id')} used by {e['id']}")
            except ClaudeLimit as ex:
                print(f"{jid}: Claude usage limit, waiting until {ex.reset}")
                studio.job_limited(jid, ex.reset)
            except AIError as ex:
                print(f"{jid}: {ex}")
                studio.job_failed(jid, str(ex), ex.draft)
            except Exception as ex:
                traceback.print_exc()
                studio.job_failed(jid, f"{type(ex).__name__}: {ex}")
        except Exception:
            traceback.print_exc()
            stop.wait(20)


def watchdog(studio):
    """An episode marked producing needs a live c2-studio-produce run. If none exists 20 minutes after its dispatch
    (a lost dispatch, or a failure report that couldn't start the retry), put it back in the queue."""
    c = studio.ch(studio.store.load())
    eid = c.get("active")
    e = c["episodes"].get(eid) if eid else None
    if not e or e["status"] != "producing":
        return
    since = e.get("dispatched_at") or max((t for t, x in e.get("history", []) if "dispatched" in x), default=0)
    if time.time() - since < 1200:
        return
    try:
        for wf in ("c2-studio-produce.yml", "c2-stick-produce.yml"):         # history/puppet and stickman productions
            for status in ("in_progress", "queued", "waiting", "pending", "requested"):
                runs = gh.api(f"actions/workflows/{wf}/runs?status={status}&per_page=20")["workflow_runs"]
                if any(f"produce {eid} " in (r.get("display_title") or r.get("name") or "") for r in runs):
                    return
    except Exception as ex:
        print(f"watchdog: {type(ex).__name__}")
        return
    studio.stalled(eid, "its production run had stopped without starting the retry")


def migrate(studio):
    """One-time fixes of state written by older code (each runs once, recorded in state['migrations'])."""
    def f(st):
        done = st.setdefault("migrations", [])
        if "json-fix-1" in done:
            return []
        done.append("json-fix-1")
        resumed = []
        for c in st["channels"].values():
            for e in c["episodes"].values():
                failed = [j for j in st["jobs"].values() if j.get("ep") == e["id"] and j["kind"] == "script"
                          and "JSONDecodeError" in (j.get("error") or "")]
                if e["status"] == "saved" and not e["scripts"] and failed:
                    # victim of the hand-written-JSON bug: resume it once with the fixed code (no spending)
                    e["status"] = "researching"
                    jid = f"script-{e['id']}-fix"
                    st["jobs"][jid] = {"id": jid, "kind": "script", "ep": e["id"], "status": "queued", "notes": "",
                                       "created": int(time.time())}
                    e.setdefault("history", []).append([int(time.time()), "resumed after the JSON fix"])
                    resumed.append(e["title"])
        return resumed
    resumed = studio.store.transact(f, "studio: migration json-fix-1")

    def g(st):                 # the old visibility check misread a deleted test video (404) as an audit lock
        done = st.setdefault("migrations", [])
        if "visibility-404-1" in done:
            return
        done.append("visibility-404-1")
        for c in st["channels"].values():
            if c.get("public_check") == "locked":
                c.pop("public_check", None)
                c.pop("pubcheck_job", None)
    studio.store.transact(g, "studio: migration visibility-404-1")

    def h(st):                 # ep12's retry never started (the failure job couldn't dispatch): resume it once
        done = st.setdefault("migrations", [])
        if "plates-ref-1" in done:
            return None
        done.append("plates-ref-1")
        c = st["channels"].get("c2") or {}
        e = c.get("episodes", {}).get("ep12")
        if not e or e["status"] != "producing" or e.get("videos") or c.get("active") != "ep12":
            return None
        e.update(status="queued", failures=0, resume_run="47935008070")
        if not e.get("take_ledgered"):
            c["ledger"].append({"ep": "ep12", "month": time.strftime("%Y-%m"), "at": int(time.time()), "usd": 0.0,
                                "credits": e["scripts"][-1]["cost"]["credits"],
                                "item": "voice take (production run 47935008070)"})
            e["take_ledgered"] = True
        c["active"] = None
        c["queue"].insert(0, "ep12")
        e.setdefault("history", []).append([int(time.time()), "resumed after the plates fix (story + take reused)"])
        return e["title"]
    t = studio.store.transact(h, "studio: migration plates-ref-1")
    if t:
        studio.flush([("send", f"🔧 Fixed: the plate painter couldn't see the plate list (it read the code from "
                               f"before your story was written). Resuming \"{t}\" now from where it stopped: same "
                               f"approved story, same voice take (no new credits). Plates take about an hour on the free "
                               f"runners, then the film.", None)])
        studio.tick()
    def k(st):
        done = st.setdefault("migrations", [])
        if "claude-limit-1" in done:
            return []
        done.append("claude-limit-1")
        c = st["channels"].get("c2") or {}
        msgs = []
        e = c.get("episodes", {}).get("ep12")
        if e and e["status"] == "producing" and c.get("active") == "ep12" and not e.get("videos"):
            e.update(status="queued", resume_run="47938603783")    # its voice take + all 9 plates
            e.pop("dispatched_at", None)
            c["active"] = None
            if "ep12" not in c["queue"]:
                c["queue"].insert(0, "ep12")
            e.setdefault("history", []).append([int(time.time()), "resumed after the Claude usage limit"])
            msgs.append(e["title"])
        e = c.get("episodes", {}).get("ep19")
        jobs = [j for j in st["jobs"].values() if j.get("ep") == "ep19"]
        if e and e["status"] == "script_failed" and not e["scripts"] and any(
                "stopped early" in (j.get("error") or "") for j in jobs):
            e["status"] = "researching"
            st["jobs"]["script-ep19-limit"] = {"id": "script-ep19-limit", "kind": "script", "ep": "ep19",
                                               "status": "queued", "notes": "", "created": int(time.time())}
            e.setdefault("history", []).append([int(time.time()), "script retried after the Claude usage limit"])
        return msgs
    for t in studio.store.transact(k, "studio: migration claude-limit-1") or []:
        studio.flush([("send", f"🔧 \"{t}\" stopped last night because your Claude plan's 5-hour usage limit was "
                               f"reached, and the automatic retry never started (a bug, now fixed). Resuming it now "
                               f"from that run: same story, same voice take, same 9 plates (no new credits); only "
                               f"the film step runs again. From now on a usage limit pauses a production and "
                               f"resumes it after the reset instead of failing.", None)])
        studio.tick()
    def r(st):                 # user 2026-12-10: historical stories replace the what-if format; retire the old ones
        done = st.setdefault("migrations", [])
        if "history-pivot-1" in done:
            return None
        done.append("history-pivot-1")
        c = st["channels"].get("c2") or {}
        gone = []
        for e in c.get("episodes", {}).values():
            if e["status"] in ("review", "draft", "saved", "script_ready", "researching", "queued", "publish_confirm",
                               "selected", "script_failed"):
                e["status"] = "cancelled"
                e.setdefault("history", []).append([int(time.time()), "retired: Stick Happens is now historical (never published)"])
                gone.append(e["id"])
        c["queue"] = [x for x in c.get("queue", []) if x not in gone]
        if c.get("active") in gone:
            c["active"] = None
        for i in c.get("ideas", {}).values():
            if i["status"] in ("offered", "saved"):
                i["status"] = "skipped"
        for b in c.get("batches", []):
            b.setdefault("closed", "retired: historical format")
        for j in st["jobs"].values():
            if j.get("status") == "queued" and (j.get("ep") in gone or j.get("kind") == "ideas"):
                j["status"] = "cancelled"
        return len(gone)
    n = studio.store.transact(r, "studio: migration history-pivot-1")
    if n is not None:
        studio.flush([("send", f"🏛 Stick Happens is now a HISTORY channel. The {n} unpublished what-if videos were retired "
                               f"(never published; nothing deleted from YouTube). Ideas, scripts, animation and the "
                               f"quality gate now use the historical format and the approved 2D history engine. "
                               f"Production stays paused until the new pipeline passes its verification run.", None)])
    def v(st):                 # 2026-12-10: the historical pipeline passed its verification run: resume production
        done = st.setdefault("migrations", [])
        if "history-resume-1" in done or "history-pivot-1" not in done:
            return None
        done.append("history-resume-1")
        c = st["channels"].get("c2") or {}
        c["paused"] = False
        return True
    if studio.store.transact(v, "studio: migration history-resume-1"):
        studio.flush([("send", "▶️ The historical pipeline passed its verification run (built on GitHub with the "
                               "approved 2D history engine, quality gate run; nothing uploaded). Automatic production is "
                               "ON again: 5 history ideas at 09:00 and 14:00 UK, no reply in 60 min = the top-rated "
                               "one, public at 12:00 and 19:00 if it passes the quality gate. Limits unchanged. "
                               "/pause stops it at any time.", None)])
    def sh(st):                # owner 2026-12-15: the destination moves from MinuteMayhemTV to Stick Happens
        done = st.setdefault("migrations", [])
        if "stick-happens-1" in done:
            return None
        done.append("stick-happens-1")
        c = st["channels"].get("c2") or {}
        old = {k: c.pop(k) for k in ("youtube_channel", "youtube_vault", "youtube_vault_pending", "youtube_pending",
                                     "private_test_ok", "public_check", "test_video_id", "unlisted_test_video_id")
               if k in c}
        old["archived_at"] = int(time.time())    # the login stays sealed (encrypted); its channel id is forbidden
        c.setdefault("archived_channels", []).append(old)
        c.setdefault("settings", {})["public_allowed"] = False   # back on only after the new channel is verified
        for e in c.get("episodes", {}).values():  # per-channel analytics baselines restart; past results are kept
            if (e.get("youtube") or {}).get("video_id"):
                e["youtube_archived"] = dict(e["youtube"], channel="MinuteMayhemTV")
                e["analytics_archived"] = e.get("analytics", {})
                e["youtube"], e["analytics"] = {}, {}
        return True
    if studio.store.transact(sh, "studio: migration stick-happens-1"):
        studio.flush([("send", "📺 New destination: Stick Happens. The MinuteMayhemTV login is archived (sealed) and "
                               "uploads to MinuteMayhemTV are now blocked. Public publishing is OFF until Stick Happens "
                               "is connected and verified.\n\nTap below, sign in with Google in Safari and pick the "
                               "Stick Happens channel. I'll then show you its exact name and channel ID to confirm.",
                       [[("📱 Sign in with Google (Stick Happens)", "y:connect")]])])
    for t in resumed or []:
        studio.flush([("send", f"🔧 Script bug fix deployed (structured output + validation + repair). Your "
                               f"selection was kept: writing the script for \"{t}\" again now (a few minutes); it "
                               f"arrives here for your approval. Nothing is spent until you approve.", None)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=345)
    ap.add_argument("--mock-ai", action="store_true")
    ap.add_argument("--no-chain", action="store_true")
    a = ap.parse_args()
    admin = os.environ.get("STUDIO_ADMIN_ID") or os.environ.get("TELEGRAM_CHAT_ID")
    if not admin or not tgmod.token():
        sys.exit("Telegram is not configured (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID secrets).")
    tg = tgmod.Telegram()
    store = GitStore(Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "studio-state")
    studio = Studio(store, tg, admin, dispatch=gh.dispatch)
    cache = {"t": 0, "v": False}

    def busy():           # shared bot: the stickman bot's 09:00/16:00 pick is reading the replies -> hold our list
        if not tgmod.shared_token():
            return False
        if time.time() - cache["t"] > 60:
            try:
                cache.update(t=time.time(), v=gh.stickman_pick_running())
            except Exception:
                cache.update(t=time.time(), v=False)
        return cache["v"]
    studio.busy = busy
    try:
        tg.set_commands(COMMANDS)
    except Exception as e:
        print(f"setMyCommands: {e}")
    try:                                          # iPhone YouTube connection (webauth.py)
        import webauth
        from youtube import YouTube
        bot_name = tg.call("getMe").get("username", "")
        studio.connector = webauth.Connector(studio, bot_name, youtube=lambda at: YouTube(access_token=at), run=RUN)
        studio.connector.recover()
    except Exception as e:
        print(f"YouTube connector unavailable: {type(e).__name__}: {e}")
    stop = threading.Event()
    migrate(studio)
    ai = MockAI() if a.mock_ai else ClaudeAI(debug=lambda name, text: store.save_debug(f"{RUN}-{name}", text))
    threading.Thread(target=worker, args=(studio, ai, stop), daemon=True).start()

    if os.environ.get("GITHUB_EVENT_NAME") == "push":          # new code deployed: one short hello
        try:
            studio.flush([("send", "🟢 Studio bot updated and online. Tap /start for the menu.", None)])
        except Exception as e:
            print(f"hello failed: {e}")
    end = time.time() + a.minutes * 60
    offset, paused_note, last_tick, last_watch = None, False, 0, time.time() - 540
    print(f"studio listener up (shared bot token: {tgmod.shared_token()})")
    while time.time() < end:
        conn = studio.connector
        connecting = bool(conn and conn.session and not conn.session.done)
        try:
            if conn:
                conn.step()
            if tgmod.shared_token() and gh.stickman_pick_running():
                if not paused_note:
                    print("stickman bot is waiting for a reply: not reading Telegram for now")
                    paused_note = True
                time.sleep(6 if connecting else 30)
            else:
                paused_note = False
                for u in tg.updates(offset, wait=5 if connecting else 20):
                    offset = u["update_id"] + 1
                    try:
                        studio.handle(u)
                    except Exception:
                        traceback.print_exc()
            if time.time() - last_tick > 30:
                last_tick = time.time()
                studio.tick()
            if time.time() - last_watch > 600:
                last_watch = time.time()
                watchdog(studio)
        except tgmod.TelegramError as e:
            print(f"telegram: {e}")
            time.sleep(30 if e.code == 409 else 5)       # 409 = someone else is reading this bot right now
        except Exception:
            traceback.print_exc()
            time.sleep(10)
    if offset:
        try:
            tg.call("getUpdates", offset=offset, timeout=0)   # confirm what we handled
        except Exception:
            pass
    stop.set()
    if not a.no_chain:
        gh.dispatch("c2-studio-bot.yml", {"minutes": str(a.minutes)})


if __name__ == "__main__":
    main()
