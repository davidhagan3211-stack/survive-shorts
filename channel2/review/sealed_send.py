"""Private owner-review hand-over: send a finished (not published) MP4 to the Minute Mayhem studio bot in Telegram
without the video ever being readable in this public repo. Runs ONLY inside GitHub Actions (c2-review-send.yml).
  keygen OUT.pem           -> RSA-3072 key pair; the private key stays in the runner's memory dir, the public key
                              is written to OUT.pem and pushed so the session can encrypt to it
  open  ENC PRIV MP4       -> decrypt the sealed file (RSA-OAEP wrapped AES-256-GCM key)
  send  REQUEST.json MP4   -> text with the production details, then the video (studio bot token + admin chat)
  seal  PUB MP4 ENC        -> (session side) encrypt the MP4 to the runner's public key
The private key is never written to the repo or the logs and dies with the runner, so the ciphertext can't be opened later."""
import json, os, sys
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

OAEP = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None)

def keygen(pub_out, priv_out):
    k = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    open(priv_out, "wb").write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    open(pub_out, "wb").write(k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))

def seal(pub, src, dst):
    key, nonce = AESGCM.generate_key(256), os.urandom(12)
    wrapped = serialization.load_pem_public_key(open(pub, "rb").read()).encrypt(key, OAEP)
    ct = AESGCM(key).encrypt(nonce, open(src, "rb").read(), None)
    open(dst, "wb").write(len(wrapped).to_bytes(2, "big") + wrapped + nonce + ct)

def unseal(src, priv, dst):
    b = open(src, "rb").read(); n = int.from_bytes(b[:2], "big"); wrapped, nonce, ct = b[2:2 + n], b[2 + n:14 + n], b[14 + n:]
    key = serialization.load_pem_private_key(open(priv, "rb").read(), None).decrypt(wrapped, OAEP)
    open(dst, "wb").write(AESGCM(key).decrypt(nonce, ct, None))

def send(req, mp4):
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "studio"))
    import tg
    r = json.load(open(req)); cfg = json.load(open(os.path.join(os.path.dirname(__file__), "..", "studio", "channels.json")))
    prefix = cfg["channels"][cfg["default"]]["telegram_prefix"]
    chat = os.environ.get("STUDIO_ADMIN_ID") or os.environ["TELEGRAM_CHAT_ID"]
    bot = tg.Telegram(timeout=300)
    bot.send(chat, f"{prefix}\n{r['text']}")
    bot.send_file(chat, "video", mp4, f"{prefix}\n{r['caption']}")
    print("sent")

if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    {"keygen": keygen, "seal": seal, "open": unseal, "send": send}[cmd](*a)
