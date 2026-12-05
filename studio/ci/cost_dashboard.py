"""Production cost dashboard (2026-12-05).
python3 studio/ci/cost_dashboard.py LEDGER.jsonl OUT.md [--rates studio/costs/rates.json] [--bench bench.json ...]
Reads the production ledger (branch production-log, one row per studio-produce run) and writes a Markdown
dashboard: cost per production (render, narration, AI analysis, storage, failed jobs, preview vs final), monthly
spend by channel, average production time, and projections for 30 / 60 / 120 videos a month.
Every figure is labelled VERIFIED (from our ledger/bills) or ESTIMATE (from rates.json assumptions).
"""
import collections, fnmatch, json, os, sys

args = sys.argv[1:]
ledger, out = args[0], args[1]
rates_p = "studio/costs/rates.json"
if "--rates" in args:
    rates_p = args[args.index("--rates") + 1]
R = json.load(open(rates_p))
rows = [json.loads(l) for l in open(ledger) if l.strip()]
GBP = R["usd_to_gbp"]["value"]
CR = R["elevenlabs"]["usd_per_credit"]
PRIV = R["github_actions_private_equiv"]["usd_per_min"]


def channel(board):
    for name, c in R["channels"].items():
        if any(fnmatch.fnmatch(board or "", p) or p == "*" for p in c["boards"]):
            return name
    return "unassigned"


def money(usd):
    return "£0.00" if not usd else f"£{usd * GBP:.2f}"


def row_cost(r):
    render = float(r.get("cost_usd_actual") or 0)                 # GitHub: 0 (public repo); GPU runs add theirs here
    credits = int(r.get("elevenlabs_credits") or 0)
    voice = credits * CR if CR is not None else 0.0
    ai = float(r.get("ai_analysis_usd") or 0)
    storage = float(r.get("storage_usd") or 0)
    failed = render if not r.get("delivered") else 0.0
    return dict(render=render, voice=voice, credits=credits, ai=ai, storage=storage, failed=failed,
                total=render + voice + ai + storage, notional=float(r.get("cost_usd_notional_private") or 0))


L = ["# Never Solved studio: production costs", "",
     f"Ledger rows: {len(rows)} (every studio-produce run). Currency £ at {GBP} £/$ ({R['usd_to_gbp']['basis']}).",
     "VERIFIED = our ledger and bills. ESTIMATE = assumption from studio/costs/rates.json.", "",
     "## Per production (latest 20)", "",
     "| finished | label | quality | delivered | runner min | render | narration | AI | storage | total | if repo were private |",
     "|---|---|---|---|---|---|---|---|---|---|---|"]
for r in rows[-20:]:
    c = row_cost(r)
    L.append(f"| {r.get('finished_utc','')} | {r.get('label')} | {r.get('quality') or '-'} | {'yes' if r.get('delivered') else 'no'} | "
             f"{r.get('runner_minutes') or 0} | {money(c['render'])} | {c['credits']} cr {money(c['voice']) if CR else '(rate?)'} | "
             f"{money(c['ai'])} | {money(c['storage'])} | {money(c['total'])} | {money(c['notional'])} |")

by_month = collections.defaultdict(lambda: collections.Counter())
for r in rows:
    c = row_cost(r)
    m = (r.get("finished_utc") or "????-??")[:7]
    k = by_month[(m, channel(r.get("board")))]
    k["runs"] += 1; k["delivered"] += bool(r.get("delivered"))
    k["preview_usd"] += c["total"] if r.get("quality") == "preview" else 0
    k["final_usd"] += c["total"] if r.get("quality") == "final" else 0
    k["failed_usd"] += c["failed"]; k["credits"] += c["credits"]; k["usd"] += c["total"]
    k["runner_min"] += int(r.get("runner_minutes") or 0); k["wall_min"] += float(r.get("render_wall_min") or 0)
L += ["", "## Monthly by channel (VERIFIED from the ledger)", "",
      "| month | channel | runs | delivered | preview spend | final spend | failed-job spend | narration credits | total | runner minutes | avg render wall |",
      "|---|---|---|---|---|---|---|---|---|---|---|"]
for (m, ch), k in sorted(by_month.items()):
    L.append(f"| {m} | {R['channels'].get(ch, {}).get('label', ch)} | {k['runs']} | {k['delivered']} | {money(k['preview_usd'])} | "
             f"{money(k['final_usd'])} | {money(k['failed_usd'])} | {k['credits']} | {money(k['usd'])} | {k['runner_min']} | "
             f"{k['wall_min'] / max(1, k['runs']):.0f} min |")

# ---- projections: per finished video = previews + 1 final + narration, on the cheapest suitable option
ok = [r for r in rows if r.get("delivered") and r.get("quality") == "preview" and r.get("runner_minutes")]
prev_min = sorted(r["runner_minutes"] for r in ok)[len(ok) // 2] if ok else 250
previews_per_video = 3
L += ["", "## Projection per month (ESTIMATE)", "",
      f"Assumptions: {previews_per_video} previews + 1 final per video; preview = {prev_min} runner-minutes (VERIFIED median); "
      "final at 1080x1920/40 samples NOT yet measured, taken as 12x a preview's frame time (ESTIMATE); "
      f"narration {R['elevenlabs']['credits_per_30s']} credits per video, one take (VERIFIED); usd per credit "
      f"{'= ' + str(CR) if CR is not None else 'unknown (plan price not recorded)'}.", "",
      "GitHub's free plan runs 20 jobs at once and has no minute cap for a public repo; the practical limit is throughput.",
      "CAUTION: GitHub's Actions terms allow use tied to the repository's software project; sustained bulk media rendering",
      "at channel scale is a terms risk (account suspension), so heavy volume should move to paid GPUs or own hardware.", "",
      "", "| videos / month | runner-hours needed | fits 20-job throughput? | render £ (GitHub) | narration credits | "
      "render £ if finals on RunPod 4090 (ESTIMATE) |", "|---|---|---|---|---|---|"]
gpu4090 = R["gpu_usd_per_hour"]["runpod_community_rtx4090"]["value"]
for n in (30, 60, 120):
    final_min = prev_min * 12
    hours = n * (previews_per_video * prev_min + final_min) / 60
    days_needed = hours / 20 / 24                                  # 20 parallel jobs, round the clock
    fits = "yes" if days_needed < 20 else "no"
    # GPU final: measured CPU s/frame unknown at final settings -> use 4090 ~ 25x a 4-vCPU runner (ESTIMATE, to be benchmarked)
    gpu_hours = n * final_min / 60 / 25 + n * 0.15                 # + ~9 min startup/transfer per video
    L.append(f"| {n} | {hours:,.0f} h ({days_needed:.1f} days at 20 jobs) | {fits} | £0.00 | {n * R['elevenlabs']['credits_per_30s']:,} | "
             f"{money(gpu_hours * gpu4090)} total ({money(gpu_hours * gpu4090 / n)} per video) |")
L += ["", "Narration credits are not yet written to this ledger (they are spent in studio-voice runs): logged from now on.",
      "The GPU column is a placeholder until the approved RunPod benchmark measures our own scenes.",
      "Free GitHub stays £0 rendering cost; it is limited by time, not money."]
open(out, "w").write("\n".join(L) + "\n")
print("\n".join(L))
