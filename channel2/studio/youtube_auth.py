#!/usr/bin/env python3
"""One-time YouTube sign-in for MINUTE MAYHEM (Channel 2, the Telegram studio). Step-by-step guide:
channel2/studio/YOUTUBE_SETUP.md.

    cd ~/survive-shorts && python3 channel2/studio/youtube_auth.py

- Reuses the Google app (Client ID + secret) of the Never Solved setup (YT_CLIENT_ID/YT_CLIENT_SECRET in keys.env,
  or a client_secret*.json file), but creates a SEPARATE login for Minute Mayhem saved as C2_YT_*.
  The Never Solved login (YT_REFRESH_TOKEN) is never read, changed or reused.
- Refuses to save a login for Never Solved; asks before saving one whose name isn't Minute Mayhem.
- Never prints a token. At the end it can copy the three C2_YT_* values into GitHub secrets with gh.

Scopes: upload, manage your videos' status (publish/schedule), read the channel, read YouTube Analytics.

1. Reads the Google app's Client ID and secret from the Desktop-app file you downloaded (client_secret_*.json in
   ~/survive-shorts or your home folder) and copies them into keys.env. Nothing is printed.
2. Opens Google sign-in. Pick the account, then the CHANNEL you want videos uploaded to.
3. Saves the new login into keys.env as C2_YT_REFRESH_TOKEN (never printed) and tells you the channel name.
Uses only Python's standard library.
"""
import base64
import hashlib
import json
import os
import queue
import secrets
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

KEYS = Path(__file__).resolve().parents[2] / "keys.env"
if not (KEYS.parent / ".git").exists():
    KEYS = Path.home() / "survive-shorts" / "keys.env"
NEVER_SOLVED = "UCHFDT1uFqnRunOdmbb1Mm6Q"
EXPECTED = "Minute Mayhem"
REPO = "davidhagan3211-stack/survive-shorts"
PORT = 8765
REDIRECT = f"http://127.0.0.1:{PORT}"
SCOPES = ("https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube "
          "https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/yt-analytics.readonly")


def read_keys():
    out = {}
    if KEYS.exists():
        for line in KEYS.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def save_key(name, value):
    lines = KEYS.read_text().splitlines() if KEYS.exists() else []
    lines = [l for l in lines if not l.split("=", 1)[0].strip() == name] + [f"{name}={value}"]
    tmp = KEYS.with_suffix(".tmp")
    tmp.write_text("\n".join(lines) + "\n")
    os.chmod(tmp, 0o600)
    os.replace(tmp, KEYS)


def client_from_json():
    """The Desktop-app client file downloaded from Google Cloud (client_secret_*.json), newest first."""
    found = sorted(list(KEYS.parent.glob("client_secret*.json")) + list(Path.home().glob("client_secret*.json")),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    for f in found:
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        c = d.get("installed") or d.get("web") or {}
        if c.get("client_id") and c.get("client_secret"):
            where = "~/survive-shorts" if f.parent == KEYS.parent else "your home folder"
            print(f"Using the Google app file in {where} ({'Desktop app' if 'installed' in d else 'Web app'}).")
            return c["client_id"].strip(), c["client_secret"].strip()
    sys.exit("No Google client file found. Download it from Google Cloud console -> APIs & Services -> "
             "Credentials -> your Desktop OAuth client -> Download JSON, and put it in your home folder.")


def post(url, data):
    try:
        with urllib.request.urlopen(url, urllib.parse.urlencode(data).encode(), timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = json.loads(e.read() or b"{}")
        sys.exit(f"Google said no: {body.get('error')} - {body.get('error_description', '')}")


LINES = queue.Queue()


def ask(prompt):
    print(prompt, end="", flush=True)
    return LINES.get().strip().lower()


def client():
    """Prefer the Google app already used for Never Solved (same Google Cloud project), else a downloaded file."""
    k = read_keys()
    if k.get("C2_YT_CLIENT_ID") and k.get("C2_YT_CLIENT_SECRET"):
        print("Using the Google app saved for Minute Mayhem earlier.")
        return k["C2_YT_CLIENT_ID"], k["C2_YT_CLIENT_SECRET"]
    if k.get("YT_CLIENT_ID") and k.get("YT_CLIENT_SECRET"):
        print("Reusing the Never Solved Google app (same Google Cloud project; a separate login will be made).")
        return k["YT_CLIENT_ID"], k["YT_CLIENT_SECRET"]
    return client_from_json()


def push_secrets():
    gh = next((p for p in (Path.home() / ".local/bin/gh", Path("/usr/bin/gh"), Path("/usr/local/bin/gh")) if p.exists()),
              None)
    if not gh:
        print("gh not found: add the three C2_YT_* values from keys.env as GitHub secrets by hand.")
        return
    k = read_keys()
    for name in ("C2_YT_CLIENT_ID", "C2_YT_CLIENT_SECRET", "C2_YT_REFRESH_TOKEN"):
        import subprocess
        r = subprocess.run([str(gh), "secret", "set", name, "-R", REPO], input=k[name], text=True,
                           capture_output=True)
        print(f"  GitHub secret {name}: {'saved' if r.returncode == 0 else 'FAILED - ' + r.stderr.strip()[:120]}")


def main():
    cid, csec = client()

    state = secrets.token_urlsafe(16)
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": REDIRECT, "response_type": "code", "scope": SCOPES,
        "access_type": "offline", "prompt": "select_account consent", "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256"})

    got = {}
    done = threading.Event()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if "code" not in q and "error" not in q:
                self.send_response(404); self.end_headers(); return
            got.update({k: v[0] for k, v in q.items()})
            self.send_response(200); self.end_headers()
            self.wfile.write(b"Signed in! You can close this tab and go back to the terminal.")
            done.set()

        def log_message(self, *a):
            pass

    try:
        srv = HTTPServer(("127.0.0.1", PORT), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    except OSError as e:
        print(f"(Couldn't listen on port {PORT}: {e}. You'll paste the address instead.)")

    print("\nOpening Google sign-in in your browser.")
    print("  1. Pick your Google account.")
    print("  2. When it asks which CHANNEL, pick MINUTE MAYHEM (NOT Never Solved, NOT And Then What).")
    print("  3. Allow access. (If Google warns the app isn't verified: Advanced -> Go to ... -> Continue.)\n")
    print("If the browser doesn't open, copy this link into it:\n\n" + url + "\n")
    webbrowser.open(url)
    print("Waiting for you to finish signing in...")
    print("(If the browser ends on an error page instead, copy the FULL address from its address bar,")
    print(" paste it here and press Enter.)")

    def from_paste():                      # the only reader of the keyboard: later answers go through LINES
        while True:
            try:
                line = input("> " if not done.is_set() else "").strip()
            except EOFError:
                return
            if done.is_set():
                LINES.put(line)
                continue
            q = urllib.parse.parse_qs(urllib.parse.urlparse(line).query)
            if q:
                got.update({k: v[0] for k, v in q.items()})
                done.set()

    threading.Thread(target=from_paste, daemon=True).start()
    done.wait()

    if got.get("error"):
        sys.exit(f"Sign-in stopped: {got['error']}. If it said 'access blocked', add this Google account as a "
                 f"test user on the app's OAuth consent screen (or publish the app), then run this again.")
    if got.get("state") != state:
        sys.exit("That sign-in didn't match (state check failed). Run this again.")

    tok = post("https://oauth2.googleapis.com/token", {
        "code": got["code"], "client_id": cid, "client_secret": csec, "redirect_uri": REDIRECT,
        "grant_type": "authorization_code", "code_verifier": verifier})
    if not tok.get("refresh_token"):
        sys.exit("Google didn't hand out a long-term login. Run this again (it asks for consent each time).")

    req = urllib.request.Request("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true",
                                 headers={"Authorization": f"Bearer {tok['access_token']}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        items = json.load(r).get("items", [])
    if not items:
        sys.exit("Signed in, but this account has no YouTube channel. Nothing saved: run again and pick the channel.")

    ch = items[0]
    if ch["id"] == NEVER_SOLVED:
        sys.exit("\n⛔ You picked NEVER SOLVED. Nothing was saved. Run this again and pick MINUTE MAYHEM.")
    if ch["snippet"]["title"].strip().lower() != EXPECTED.lower():
        ans = ask(f"\n⚠ The channel you picked is \"{ch['snippet']['title']}\", not \"{EXPECTED}\". "
                  f"Save it anyway? Type yes to save, anything else to stop: ")
        if ans != "yes":
            sys.exit("Nothing saved. Run this again and pick Minute Mayhem.")
    save_key("C2_YT_CLIENT_ID", cid)
    save_key("C2_YT_CLIENT_SECRET", csec)
    save_key("C2_YT_REFRESH_TOKEN", tok["refresh_token"])
    print(f"\n✅ Saved to keys.env. Videos will upload to: \"{ch['snippet']['title']}\" "
          f"(https://youtube.com/channel/{ch['id']})")
    print(f"Channel ID: {ch['id']}")
    if ask("\nCopy the Minute Mayhem login into GitHub secrets now (C2_YT_*)? Type yes and press Enter: ") == "yes":
        push_secrets()
    print("\nNext, on your phone in Telegram: /settings -> Check YouTube connection, and confirm the channel.")
    os._exit(0)


if __name__ == "__main__":
    main()
