// Callback of the studio's YouTube connection. Mirrors channel2/studio/webauth.py (encrypt_to / Session.decrypt):
// ECDH P-256 with the bot's one-time public key -> HKDF-SHA256 (salt = nonce, info below) -> AES-256-GCM
// (associated data = nonce). Message = "v1." + base64url(ephemeral public key | iv | ciphertext+tag).
(function () {
  "use strict";
  var RELAY = "https://ntfy.sh/";
  var INFO = "minute-mayhem-oauth-v1";
  var q = new URLSearchParams(location.search);
  var code = q.get("code"), state = q.get("state") || "", error = q.get("error");
  // The code must not stay in the address bar, the history or a shared link.
  try { history.replaceState(null, "", location.pathname); } catch (e) {}

  function show(icon, title, msg, bot) {
    document.getElementById("icon").textContent = icon;
    document.getElementById("title").textContent = title;
    document.getElementById("msg").textContent = msg;
    var b = document.getElementById("back");
    if (bot && /^[A-Za-z0-9_]{3,64}$/.test(bot)) b.href = "https://t.me/" + bot;
    b.className = "btn";
  }
  function unb64u(s) {
    s = s.replace(/-/g, "+").replace(/_/g, "/");
    while (s.length % 4) s += "=";
    var bin = atob(s), out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }
  function b64u(bytes) {
    var bin = "";
    for (var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function sleep(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

  var parts = state.split(".");
  var bot = parts[3] || "";
  if (parts[0] !== "v1" || parts.length < 3 || (!code && !error)) {
    show("ℹ️", "Nothing to do here", "This page is only used while connecting YouTube from the studio bot. " +
         "Start from /settings → Connect YouTube in Telegram.", bot);
    return;
  }
  var nonce = unb64u(parts[1]), pub = unb64u(parts[2]);
  var payload = JSON.stringify(code ? {code: code, state: state} : {error: String(error).slice(0, 80), state: state});
  code = null;

  (async function () {
    var s = crypto.subtle;
    var peer = await s.importKey("raw", pub, {name: "ECDH", namedCurve: "P-256"}, false, []);
    var eph = await s.generateKey({name: "ECDH", namedCurve: "P-256"}, true, ["deriveBits"]);
    var shared = await s.deriveBits({name: "ECDH", public: peer}, eph.privateKey, 256);
    var hk = await s.importKey("raw", shared, "HKDF", false, ["deriveKey"]);
    var key = await s.deriveKey({name: "HKDF", hash: "SHA-256", salt: nonce, info: new TextEncoder().encode(INFO)},
                                hk, {name: "AES-GCM", length: 256}, false, ["encrypt"]);
    var iv = crypto.getRandomValues(new Uint8Array(12));
    var ct = new Uint8Array(await s.encrypt({name: "AES-GCM", iv: iv, additionalData: nonce}, key,
                                            new TextEncoder().encode(payload)));
    payload = null;
    var epk = new Uint8Array(await s.exportKey("raw", eph.publicKey));
    var msg = new Uint8Array(epk.length + iv.length + ct.length);
    msg.set(epk, 0); msg.set(iv, epk.length); msg.set(ct, epk.length + iv.length);
    var body = "v1." + b64u(msg);
    for (var attempt = 0; attempt < 6; attempt++) {
      try {
        var r = await fetch(RELAY + "mm-" + parts[1], {method: "POST", body: body, referrerPolicy: "no-referrer",
                                                       credentials: "omit", cache: "no-store"});
        if (r.ok) {
          if (error) show("✋", "Not connected", "Google reported: " + error + ". Nothing was saved. " +
                          "You can try again from Telegram.", bot);
          else show("✅", "Signed in", "Return to Telegram: the studio bot will show the channel name and ID " +
                    "for you to confirm.", bot);
          return;
        }
      } catch (e) {}
      await sleep(1500 * (attempt + 1));
    }
    show("⚠️", "Couldn't reach the studio", "Check your connection, then press Connect YouTube in Telegram " +
         "again. Nothing was saved.", bot);
  })().catch(function () {
    show("⚠️", "This browser couldn't finish", "Open the link in Safari (not a private-browsing tab) and try " +
         "again from Telegram. Nothing was saved.", bot);
  });
})();
