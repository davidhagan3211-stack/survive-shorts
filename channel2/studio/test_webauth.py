"""Offline tests of the iPhone connection's crypto, relay polling, token exchange and vault (no network):
python3 channel2/studio/test_webauth.py"""
import json
import os
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
os.environ.update(C2_YT_WEB_CLIENT_ID="cid.apps.googleusercontent.com", C2_YT_WEB_CLIENT_SECRET="sec",
                  TELEGRAM_BOT_TOKEN="123:abc")
import webauth as W  # noqa: E402


def relay(*msgs):
    lines = "\n".join(json.dumps({"event": "message", "message": m}) for m in msgs)
    return lambda url, data=None: (200, lines.encode())


def test_roundtrip():
    s = W.Session("cid", bot_username="MyStudioBot")
    q = urllib.parse.parse_qs(urllib.parse.urlparse(s.url()).query)
    assert q["redirect_uri"] == [W.REDIRECT] and q["code_challenge_method"] == ["S256"]
    assert q["access_type"] == ["offline"] and "consent" in q["prompt"][0] and q["state"] == [s.state]
    assert s.verifier not in s.url()                                      # only the challenge travels
    v, nonce, pub, bot = s.state.split(".")
    assert bot == "MyStudioBot" and len(W.unb64u(pub)) == 65
    msg = W.encrypt_to(W.unb64u(pub), W.unb64u(nonce), json.dumps({"code": "4/abc", "state": s.state}))
    assert "4/abc" not in msg
    assert s.poll(relay("noise", msg)) == {"code": "4/abc", "state": s.state}
    # another session's key can't read it; a tampered message is ignored; a wrong state is refused
    assert W.Session("cid").poll(relay(msg)) is None
    bad = msg[:-4] + ("AAAA" if not msg.endswith("AAAA") else "BBBB")
    assert s.poll(relay(bad)) is None
    forged = W.encrypt_to(W.unb64u(pub), W.unb64u(nonce), json.dumps({"code": "x", "state": "v1.other"}))
    assert s.poll(relay(forged)) is None
    assert s.poll(relay()) is None
    print("roundtrip ok")


def test_exchange_and_vault():
    s = W.Session("cid")
    seen = {}

    def google(url, data=None):
        seen.update(data)
        return 200, json.dumps({"access_token": "at", "refresh_token": "rt-secret",
                                "scope": W.SCOPES}).encode()
    tok, missing = s.exchange("4/abc", "sec", fetch=google)
    assert tok["refresh_token"] == "rt-secret" and not missing
    assert seen["code_verifier"] == s.verifier and seen["redirect_uri"] == W.REDIRECT
    _, missing = s.exchange("c", "sec", fetch=lambda u, d=None: (200, json.dumps(
        {"access_token": "a", "refresh_token": "r", "scope": "https://www.googleapis.com/auth/youtube"}).encode()))
    assert missing == ["youtube.upload", "yt-analytics.readonly"]
    for body in ({"error": "invalid_grant"}, {"access_token": "a"}):
        try:
            s.exchange("c", "sec", fetch=lambda u, d=None, b=body: (400 if "error" in b else 200,
                                                                   json.dumps(b).encode()))
            raise AssertionError("should fail")
        except W.AuthError:
            pass
    v = W.seal("rt-secret", "UCmm", "cid")
    assert "rt-secret" not in json.dumps(v) and W.unseal(v) == "rt-secret"
    v2 = dict(v, channel_id="UCother")                                   # bound to its channel
    try:
        W.unseal(v2)
        raise AssertionError("should fail")
    except W.AuthError:
        pass
    os.environ["TELEGRAM_BOT_TOKEN"] = "999:changed"
    try:
        W.unseal(v)
        raise AssertionError("should fail")
    except W.AuthError:
        pass
    finally:
        os.environ["TELEGRAM_BOT_TOKEN"] = "123:abc"
    print("exchange + vault ok")


def test_preflight():
    def web(page_ok, google_text):
        def f(url, data=None):
            if url == W.REDIRECT:
                return (200, b"<!-- minute-mayhem-oauth -->") if page_ok else (404, b"not found")
            return 400 if google_text else 200, (google_text or "sign in").encode()
        return f
    assert W.preflight("cid", fetch=web(True, "")) == []
    p = W.preflight("cid", fetch=web(False, "Error 400: redirect_uri_mismatch"))
    assert len(p) == 2 and "GitHub Pages" in p[0] and W.REDIRECT in p[1]
    assert "client ID" in W.preflight("cid", fetch=web(True, "Error 401: invalid_client"))[0]
    print("preflight ok")


def test_youtube_uses_vault():
    import youtube as Y
    seen = []
    Y.http = lambda url, data=None, headers=None, method=None, timeout=120: (seen.append(data) or (200, {}, {
        "access_token": "AT"}))
    v = W.seal("rt-iphone", "UCmm", os.environ["C2_YT_WEB_CLIENT_ID"])
    yt = Y.YouTube(vault=v)
    assert seen[-1]["refresh_token"] == "rt-iphone" and seen[-1]["client_secret"] == "sec"
    assert yt.auth == {"Authorization": "Bearer AT"}
    try:
        Y.YouTube(vault=dict(v, client_id="another-client"))
        raise AssertionError("should fail")
    except Y.YTError:
        pass
    assert Y.YouTube(access_token="X").auth == {"Authorization": "Bearer X"}
    print("youtube vault login ok")


if __name__ == "__main__":
    test_youtube_uses_vault()
    test_roundtrip()
    test_exchange_and_vault()
    test_preflight()
