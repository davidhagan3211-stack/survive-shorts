"""Cloud check with REAL Claude (your existing plan; no paid service, no Telegram, no production):
the meteorite idea -> select -> script (structured output, validation, repair) -> script message with buttons ->
Approve -> only a MOCK production would be dispatched (recorded, not started). Isolated state file.

    python3 channel2/studio/e2e_cloud.py OUT_DIR
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from ai import ClaudeAI, check_script  # noqa: E402
from bot import Studio  # noqa: E402
from store import FileStore  # noqa: E402
from test_bot import FakeTG, tap  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
store = FileStore(out / "state.json")
tg, disp = FakeTG(), []
s = Studio(store, tg, "111", dispatch=lambda w, i: disp.append((w, i)), log=print)
ai = ClaudeAI(debug=lambda name, text: (out / "raw").mkdir(exist_ok=True) or (out / "raw" / f"{name}.txt").write_text(text))

idea = {"title": "What if a meteorite crashed through your roof?",
        "hook": "Imagine a rock from space smashing through your ceiling while you sleep.",
        "concept": "A meteorite punches through the roof; what really happens, how likely it is, the 1954 Sylacauga case.",
        "why": "Real case, physics surprises, a funny ending.", "visuals": "Roof, sofa, glowing rock, scientists.",
        "cost": "~900 credits, $0"}


def seed(st):
    c = s.ch(st)
    c["ideas"]["i1"] = dict(idea, id="i1", status="offered", created=int(time.time()))
s.store.transact(seed)
tap(s, "i:sel:i1", update_id=1)
st = s.store.load()
job = next(j for j in st["jobs"].values() if j["kind"] == "script")
e = s.ch(st)["episodes"][job["ep"]]
t0 = time.time()
for attempt in range(2):
    j = s.store.load()["jobs"][job["id"]]
    if j["status"] == "done":
        break
    try:
        script = ai.script(idea, s.ch(s.store.load())["episodes"][job["ep"]], draft=j.get("draft"))
        s.script_ready(job["id"], script)
    except Exception as ex:
        print("attempt failed:", ex)
        s.job_failed(job["id"], str(ex), getattr(ex, "draft", None))
e = s.ch(s.store.load())["episodes"][job["ep"]]
report = {"status": e["status"], "seconds": round(time.time() - t0), "raw_files": sorted(p.name for p in (out / "raw").glob("*"))}
assert e["status"] == "script_ready", report
sc = e["scripts"][-1]
assert check_script(sc) == [], check_script(sc)
text, rows = tg.sent[-1]
assert text.startswith("🗝️ CHANNEL 2\nSCRIPT v1") and rows, text[:200]
assert not disp, "something was dispatched before approval"
tap(s, tg.data("✅ Approve"), update_id=2)
tap(s, tg.data("✅ Approve", back=2), update_id=3)          # double tap
assert [d[0] for d in disp] == ["c2-studio-produce.yml"] and disp[0][1]["mode"] == "mock", disp
report.update(words=sc["words"], sources=len(sc["sources"]), plan=len(sc["plan"]), credits=sc["cost"]["credits"],
              dispatched=disp)
(out / "script_message.txt").write_text(text)
(out / "report.json").write_text(json.dumps(report, indent=1))
print(json.dumps(report, indent=1))
print("E2E OK")
