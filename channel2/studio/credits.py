"""The real ElevenLabs balance, read before any paid narrator take (user, 2026-12-07: "Check remaining credits before
starting production; if there are insufficient credits, skip production and notify me").

    python3 channel2/studio/credits.py report OUT.json        write {"remaining", "limit", "used", "reset", "tier"}
    python3 channel2/studio/credits.py check NEED [--ep EP]   exit 0 = enough (or unreadable: the monthly cap
                                                              still applies); exit 3 = too few (EP is skipped)

Reads GET /v1/user/subscription with ELEVENLABS_API_KEY (never printed). A key without the "user_read" permission
can't read it: then the balance is reported as unknown and only the studio's own monthly cap protects spending.
The same account also voices the stickman bot, so the real balance can be lower than the studio's ledger suggests.
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
MARGIN = 1.10                     # a take can run a little longer than the script's character count


def fetch(get=None):
    key = os.environ.get("ELEVENLABS_API_KEY", "")
    if not key:
        return {"error": "no ELEVENLABS_API_KEY"}
    req = urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": key})
    try:
        with (get or urllib.request.urlopen)(req, timeout=30) as r:
            d = json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read()[:300].decode("utf-8", "replace")
        why = "the API key may not read the balance (missing user_read permission)" if e.code in (401, 403) else body
        return {"error": f"HTTP {e.code}: {why}"}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"[:200]}
    used, limit = int(d.get("character_count", 0)), int(d.get("character_limit", 0))
    return {"remaining": max(0, limit - used), "limit": limit, "used": used,
            "reset": d.get("next_character_count_reset_unix"), "tier": d.get("tier", "")}


def report(info):
    """Store the balance in the studio state (best effort: never blocks a production)."""
    p = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "elevenlabs_balance.json"
    p.write_text(json.dumps(info))
    subprocess.run([sys.executable, str(HERE / "cli.py"), "balance", "-", str(p)], check=False)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    info = fetch()
    print(json.dumps(info))
    if cmd == "report":
        if len(sys.argv) > 2:
            Path(sys.argv[2]).write_text(json.dumps(info))
        report(info)
        return
    if cmd == "check":
        need = int(int(sys.argv[2]) * MARGIN)
        ep = sys.argv[sys.argv.index("--ep") + 1] if "--ep" in sys.argv else None
        report(info)
        if info.get("remaining") is None:
            print(f"balance unreadable ({info.get('error')}); relying on the studio's monthly cap")
            return
        if info["remaining"] < need:
            why = (f"the ElevenLabs account has {info['remaining']:,} credits left and this take needs ~{need:,} "
                   f"(the stickman bot uses the same account)")
            print(why)
            if ep:
                subprocess.run([sys.executable, str(HERE / "cli.py"), "nocredits", ep, why], check=False)
            sys.exit(3)
        print(f"enough credits: {info['remaining']:,} left, ~{need:,} needed")
        return
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
