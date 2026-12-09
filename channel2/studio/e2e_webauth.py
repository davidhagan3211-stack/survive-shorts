"""Browser test of the real callback page (docs/oauth/) against webauth.py, in Chromium via Playwright:
Google's redirect is simulated (?code=&state=), everything after it is real: the page's WebCrypto encryption,
the address-bar wipe, the relay post, the listener-side poll + decrypt.

    python3 channel2/studio/e2e_webauth.py            relay intercepted in the browser (offline)
    python3 channel2/studio/e2e_webauth.py --real     real ntfy.sh relay (GitHub Actions: proves the runner and a
                                                      browser can both reach it)
"""
import functools
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import webauth as W  # noqa: E402

NODE = r"""
const { chromium } = require('playwright');
(async () => {
  const [url, real] = [process.argv[2], process.argv[3] === '1'];
  const opts = process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {};
  const b = await chromium.launch(opts);
  const p = await b.newPage();
  let posted = null, referer = null;
  if (!real) await p.route('https://ntfy.sh/**', async r => {
    posted = r.request().postData(); referer = r.request().headers()['referer'] || null;
    await r.fulfill({ status: 200, headers: { 'access-control-allow-origin': '*' }, body: '{}' });
  });
  await p.goto(url);
  await p.waitForFunction(() => document.getElementById('icon').textContent !== '⏳', null, { timeout: 60000 });
  console.log(JSON.stringify({ posted, referer, href: p.url(), title: await p.textContent('#title'),
    text: await p.textContent('body'), back: await p.getAttribute('#back', 'href') }));
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
"""


def main():
    real = "--real" in sys.argv
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=str(ROOT / "docs"))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/oauth/"
    with tempfile.TemporaryDirectory() as tmp:
        js = Path(tmp) / "page.js"
        js.write_text(NODE)
        for case in ("code", "error"):
            s = W.Session("cid", bot_username="StudioTestBot", redirect=base)
            q = {"state": s.state, "scope": W.SCOPES}
            q.update({"code": "4/0AeTESTcode-" + s.id} if case == "code" else {"error": "access_denied"})
            env = dict(os.environ, NODE_PATH=os.environ.get("NODE_PATH", "/opt/node22/lib/node_modules"))
            r = subprocess.run(["node", str(js), base + "?" + urllib.parse.urlencode(q), "1" if real else "0"],
                               capture_output=True, text=True, timeout=120, env=env)
            assert r.returncode == 0, r.stderr[-2000:]
            res = json.loads(r.stdout.strip().splitlines()[-1])
            assert "code=" not in res["href"] and "state=" not in res["href"], res["href"]   # address bar wiped
            assert "4/0AeTEST" not in res["text"], "the page must never display the code"
            assert res["back"] == "https://t.me/StudioTestBot"
            if real:
                got = None
                for _ in range(20):
                    got = s.poll()
                    if got:
                        break
                    time.sleep(1.5)
            else:
                assert res["posted"] and "4/0AeTEST" not in res["posted"] and not res["referer"], res
                got = s.poll(lambda url, data=None, m=res["posted"]: (200, json.dumps(
                    {"event": "message", "message": m}).encode()))
            want = ({"code": "4/0AeTESTcode-" + s.id, "state": s.state} if case == "code" else
                    {"error": "access_denied", "state": s.state})
            assert got == want, (got, want)
            print(f"{case}: page -> {'ntfy.sh' if real else 'relay'} -> listener decrypt OK ({res['title']})")
    srv.shutdown()
    print("e2e webauth ok")


if __name__ == "__main__":
    main()
