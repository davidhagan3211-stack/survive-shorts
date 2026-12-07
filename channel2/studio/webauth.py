"""Connect a YouTube channel from an iPhone: OAuth 2.0 web-server flow (authorization code + PKCE + client secret)
with an HTTPS callback page on GitHub Pages and an end-to-end encrypted hand-over to the studio listener.

    1. Telegram /settings -> "Connect YouTube" (listener): a fresh session in the listener's MEMORY only:
       an ephemeral P-256 key pair, a random nonce (CSRF state) and a PKCE verifier. The button opens Google's
       consent page in Safari. The state parameter carries the nonce and the PUBLIC key (nothing secret).
    2. Google redirects Safari to docs/oauth/ (https://<owner>.github.io/<repo>/oauth/) with ?code=&state=.
       The page wipes the code from the address bar, encrypts {code, state} to the listener's public key
       (ECDH P-256 -> HKDF-SHA256 -> AES-256-GCM, the nonce as associated data) and posts only the ciphertext to
       a relay topic named after the nonce (ntfy.sh: free, no account). The code never appears in Telegram.
    3. The listener reads the relay, decrypts with the in-memory key, checks the state, and swaps the code for
       tokens (needs the PKCE verifier and the web client secret, both of which only the listener holds: a copied
       ciphertext or even a stolen code is useless). It then reads which channel the login belongs to.
    4. Never Solved (or any forbidden channel) -> the token is revoked at once, nothing is stored. Otherwise the
       refresh token is sealed (AES-256-GCM, key derived from two GitHub secrets) into the studio state as a
       PENDING login, and Telegram asks you to confirm the exact channel name and id. Only a confirmed login is
       ever used.

Secrets (GitHub Actions secrets, never printed): C2_YT_WEB_CLIENT_ID, C2_YT_WEB_CLIENT_SECRET (a "Web application"
OAuth client in the Never Solved Google Cloud project; the old Desktop client and its YT_* login are not touched).
Vault key = HKDF(C2_YT_WEB_CLIENT_SECRET || TELEGRAM_BOT_TOKEN). The sealed token lives in the public repo's
studio-state branch: without both secrets it is unreadable.
"""
import base64
import hashlib
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

SCOPES = ("https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube "
          "https://www.googleapis.com/auth/yt-analytics.readonly")
REDIRECT = os.environ.get("C2_YT_REDIRECT", "https://davidhagan3211-stack.github.io/survive-shorts/oauth/")
RELAY = os.environ.get("C2_AUTH_RELAY", "https://ntfy.sh/")
INFO = b"minute-mayhem-oauth-v1"
LIFETIME = 15 * 60


class AuthError(Exception):
    pass


def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def unb64u(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def http(url, data=None, headers=None, method=None, timeout=30):
    if isinstance(data, dict):
        data = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=data, headers=dict({"User-Agent": "studio-bot"}, **(headers or {})),
                                 method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def configured():
    return bool(os.environ.get("C2_YT_WEB_CLIENT_ID") and os.environ.get("C2_YT_WEB_CLIENT_SECRET"))


# ---------------------------------------------------------------- the hand-over crypto (mirrors docs/oauth/oauth.js)
def session_key(shared, nonce):
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=nonce, info=INFO).derive(shared)


def encrypt_to(pub_raw, nonce, plaintext):
    """What the callback page does (used by the tests): returns the relay message."""
    eph = ec.generate_private_key(ec.SECP256R1())
    peer = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), pub_raw)
    key = session_key(eph.exchange(ec.ECDH(), peer), nonce)
    iv = secrets.token_bytes(12)
    epk = eph.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return "v1." + b64u(epk + iv + AESGCM(key).encrypt(iv, plaintext.encode(), nonce))


class Session:
    """One connection attempt. Lives only in the listener's memory; gone after use, expiry or a restart."""

    def __init__(self, client_id, bot_username="", redirect=REDIRECT, clock=time.time):
        self.client_id, self.redirect, self.clock = client_id, redirect, clock
        self.priv = ec.generate_private_key(ec.SECP256R1())
        self.nonce = secrets.token_bytes(18)
        self.verifier = b64u(secrets.token_bytes(48))
        self.created = clock()
        pub = self.priv.public_key().public_bytes(serialization.Encoding.X962,
                                                  serialization.PublicFormat.UncompressedPoint)
        self.state = ".".join(["v1", b64u(self.nonce), b64u(pub)] + ([bot_username] if bot_username else []))
        self.topic = "mm-" + b64u(self.nonce)
        self.done = False

    @property
    def id(self):
        return b64u(self.nonce)[:8]

    def expired(self):
        return self.clock() - self.created > LIFETIME

    def url(self):
        challenge = b64u(hashlib.sha256(self.verifier.encode()).digest())
        return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
            "client_id": self.client_id, "redirect_uri": self.redirect, "response_type": "code", "scope": SCOPES,
            "access_type": "offline", "prompt": "select_account consent", "include_granted_scopes": "false",
            "code_challenge": challenge, "code_challenge_method": "S256", "state": self.state})

    def decrypt(self, msg):
        if not msg.startswith("v1."):
            raise AuthError("unknown message format")
        raw = unb64u(msg[3:])
        epk, iv, ct = raw[:65], raw[65:77], raw[77:]
        peer = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), epk)
        key = session_key(self.priv.exchange(ec.ECDH(), peer), self.nonce)
        body = json.loads(AESGCM(key).decrypt(iv, ct, self.nonce))       # raises if tampered / wrong session
        if body.get("state") != self.state:
            raise AuthError("state mismatch")
        return body

    def poll(self, fetch=http):
        """The page's message, decrypted ({code} or {error}), or None while nothing has arrived."""
        since = int(self.created) - 5
        status, body = fetch(f"{RELAY}{self.topic}/json?poll=1&since={since}")
        if status != 200:
            raise AuthError(f"relay HTTP {status}")
        for line in body.decode().splitlines():
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if m.get("event") != "message" or not m.get("message"):
                continue
            try:
                return self.decrypt(m["message"].strip())
            except Exception:
                continue           # not ours / tampered: ignore, keep waiting
        return None

    def exchange(self, code, secret, fetch=http):
        status, body = fetch("https://oauth2.googleapis.com/token", {
            "code": code, "client_id": self.client_id, "client_secret": secret, "redirect_uri": self.redirect,
            "grant_type": "authorization_code", "code_verifier": self.verifier})
        try:
            j = json.loads(body)
        except ValueError:
            j = {}
        if status != 200 or "access_token" not in j:
            raise AuthError(f"Google refused the code: {j.get('error', status)} {j.get('error_description', '')}"
                            .strip())
        if not j.get("refresh_token"):
            raise AuthError("Google gave no refresh token (remove the app's access in your Google account's "
                            "security settings, then connect again)")
        granted = set(j.get("scope", "").split())
        missing = [s.rsplit("/", 1)[1] for s in SCOPES.split() if s not in granted] if granted else []
        return j, missing


def revoke(token, fetch=http):
    try:
        fetch("https://oauth2.googleapis.com/revoke", {"token": token})
    except Exception:
        pass


# ---------------------------------------------------------------- vault: the refresh token at rest
def vault_key():
    a, b = os.environ.get("C2_YT_WEB_CLIENT_SECRET", ""), os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not (a and b):
        raise AuthError("vault key unavailable (C2_YT_WEB_CLIENT_SECRET / TELEGRAM_BOT_TOKEN missing)")
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=b"minute-mayhem-vault",
                info=b"refresh-token-v1").derive(a.encode() + b"\0" + b.encode())


def seal(refresh_token, channel_id, client_id):
    iv = secrets.token_bytes(12)
    aad = f"{channel_id}|{client_id}".encode()
    return {"v": 1, "client": "web", "client_id": client_id, "channel_id": channel_id, "sealed_at": int(time.time()),
            "blob": b64u(iv + AESGCM(vault_key()).encrypt(iv, refresh_token.encode(), aad))}


def unseal(vault):
    raw = unb64u(vault["blob"])
    aad = f"{vault['channel_id']}|{vault['client_id']}".encode()
    try:
        return AESGCM(vault_key()).decrypt(raw[:12], raw[12:], aad).decode()
    except Exception:
        raise AuthError("the stored YouTube login can't be opened (a secret changed?): /settings -> "
                        "Connect YouTube again") from None


# ---------------------------------------------------------------- set-up checks (no secrets involved)
def preflight(client_id, redirect=REDIRECT, fetch=http):
    """Plain-language problems with the Google client / callback page, or [] when both look right."""
    problems = []
    s, body = fetch(redirect)
    if s != 200 or b"minute-mayhem-oauth" not in body:
        problems.append(f"the callback page {redirect} is not online yet (HTTP {s}): turn on GitHub Pages "
                        f"(YOUTUBE_SETUP.md step 1)")
    probe = Session(client_id, redirect=redirect)
    s, body = fetch(probe.url())
    text = body.decode("utf-8", "replace")
    for key, why in (("redirect_uri_mismatch", "Google doesn't know the callback address: add it exactly as "
                                               f"an Authorized redirect URI of the Web client: {redirect}"),
                     ("invalid_client", "Google doesn't recognise the client ID (C2_YT_WEB_CLIENT_ID)"),
                     ("deleted_client", "that OAuth client was deleted in Google Cloud"),
                     ("disabled_client", "that OAuth client is disabled in Google Cloud")):
        if key in text:
            problems.append(why)
    return problems


# ---------------------------------------------------------------- the listener side
GUIDE = ("https://github.com/davidhagan3211-stack/survive-shorts/blob/claude/keen-knuth-amfuv4/channel2/studio/"
         "YOUTUBE_SETUP.md")


class Connector:
    """Runs inside the listener: /settings -> Connect YouTube starts a Session, step() (called every loop) waits for
    the page's message, then exchanges, identifies the channel and hands it to Studio.youtube_checked for the
    user's confirmation. One attempt at a time; the attempt's keys exist only in this object."""
    POLL_EVERY = 6                              # ntfy.sh's free limit refills one request per 5 s

    def __init__(self, studio, bot_username="", fetch=http, youtube=None, clock=time.time, run="local"):
        self.studio, self.bot, self.fetch, self.clock, self.run = studio, bot_username, fetch, clock, run
        self.youtube = youtube                  # factory(access_token) -> object with whoami(), analytics_ok()
        self.session, self.last_poll = None, 0

    def send(self, text, buttons=None):
        self.studio.flush([("send", text, buttons)])

    def mark(self, value):
        def f(st):
            c = self.studio.ch(st)
            if value is None:
                c.pop("youtube_connect", None)
            else:
                c["youtube_connect"] = value
        self.studio.store.transact(f, "studio: youtube connect " + ("start" if value else "end"))

    def recover(self):
        """At listener start: an attempt begun by an earlier listener can't finish (its key is gone)."""
        c = self.studio.ch(self.studio.store.load())
        old = c.get("youtube_connect")
        if old and old.get("owner") != self.run:
            self.mark(None)
            if self.clock() - old.get("started", 0) < LIFETIME:
                self.send("🔁 The studio bot restarted while you were connecting YouTube, so that sign-in link no "
                          "longer works. Nothing was saved. /settings -> 📱 Connect YouTube to start again.")

    def start(self):
        if not configured():
            return self.send("📱 Connecting from the iPhone needs a one-time set-up in Safari first (GitHub Pages, "
                             "a Google Web client, two GitHub secrets): YOUTUBE_SETUP.md part A. When the secrets "
                             "are saved, tap Reload so the bot can read them.",
                             [[("📖 Set-up guide", GUIDE)], [("🔄 I've added the secrets: reload", "y:reload")]])
        cid = os.environ["C2_YT_WEB_CLIENT_ID"]
        try:
            problems = preflight(cid, fetch=self.fetch)
        except Exception as e:
            problems = [f"couldn't check the set-up ({type(e).__name__})"]
        if problems:
            return self.send("⚠ Not ready to connect yet:\n- " + "\n- ".join(problems) +
                             "\nFix it (set-up guide, part A), then press Connect YouTube again.",
                             [[("📖 Set-up guide", GUIDE)]])
        if self.session and not self.session.done:
            self.send("(The previous sign-in link was cancelled.)")
        self.session, self.last_poll = Session(cid, self.bot, clock=self.clock), 0
        self.mark({"id": self.session.id, "started": int(self.clock()), "owner": self.run})
        self.send("📱 Connect YouTube (link valid 15 minutes, works once):\n"
                  "1. Tap Sign in with Google below (if Telegram opens it inside the app, that's fine; to use "
                  "Safari itself, tap the compass/Safari icon).\n"
                  "2. Choose the Google account that owns Minute Mayhem.\n"
                  "3. On \"Choose an account or brand account\" pick Minute Mayhem (not Never Solved).\n"
                  "4. If Google says it hasn't verified the app: Advanced -> Go to ... (it's your own app).\n"
                  "5. Tick every box (manage videos, view account, view Analytics) -> Continue.\n"
                  "6. The page says Signed in: come back here and confirm the channel.\n"
                  "The sign-in code goes from Safari to the bot encrypted; it never passes through Telegram.",
                  [[("🔐 Sign in with Google", self.session.url())], [("✖ Cancel", "y:cancel")]])

    def cancel(self):
        if self.session and not self.session.done:
            self.session.done = True
            self.mark(None)
            return self.send("Cancelled: that sign-in link no longer works. Nothing was saved.")
        self.send("No connection in progress.")

    def step(self):
        s = self.session
        if not s or s.done:
            return
        if s.expired():
            s.done = True
            self.mark(None)
            return self.send("⌛ The YouTube sign-in link expired (15 minutes). Nothing was saved. "
                             "/settings -> 📱 Connect YouTube for a new one.")
        if self.clock() - self.last_poll < self.POLL_EVERY:
            return
        self.last_poll = self.clock()
        try:
            got = s.poll(self.fetch)
        except Exception as e:
            print(f"relay: {e}")
            return
        if not got:
            return
        s.done = True
        self.mark(None)
        try:
            self.finish(s, got)
        except Exception as e:
            self.send(f"⚠ Connecting YouTube failed: {str(e)[:300]}\nNothing was saved. /settings -> "
                      f"📱 Connect YouTube to try again.")

    def finish(self, s, got):
        if got.get("error"):
            return self.send(f"✋ Google sign-in ended without access ({got['error']}). Nothing was saved.")
        self.send("🔑 Sign-in received. Checking which channel it is…")
        tok, missing = s.exchange(got["code"], os.environ["C2_YT_WEB_CLIENT_SECRET"], fetch=self.fetch)
        yt = self.youtube(tok["access_token"])
        me = yt.whoami()
        forbidden = self.studio.cfg["youtube"].get("forbidden_channel_ids", [])
        if me["id"] in forbidden:
            revoke(tok["refresh_token"], fetch=self.fetch)
            return self.send(f"⛔ That login is {me['title']} ({me['id']}), which this studio must never use. "
                             f"Its access was revoked at once and nothing was saved. Connect again and pick "
                             f"Minute Mayhem on the brand-account screen.")
        if {"youtube.upload", "youtube"} & set(missing):
            revoke(tok["refresh_token"], fetch=self.fetch)
            return self.send(f"✋ Google didn't grant {', '.join(missing)}: the studio couldn't upload with that. "
                             f"Nothing was saved. Connect again and tick every box on Google's permission page.")
        me["analytics"] = yt.analytics_ok()
        if missing:
            me["analytics"] = f"{me['analytics']}; NOT granted: {', '.join(missing)} (connect again, tick every box)"
        self.studio.youtube_checked(me, vault=seal(tok["refresh_token"], me["id"], s.client_id))
