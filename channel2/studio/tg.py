"""Telegram Bot API client for the studio (stdlib only). The token comes from the environment and is never printed
(error messages give Telegram's description, never the URL, which holds the token).

Token: STUDIO_BOT_TOKEN if set (a dedicated studio bot), otherwise TELEGRAM_BOT_TOKEN (the existing bot)."""
import json
import os
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path


def token():
    return os.environ.get("STUDIO_BOT_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN", "")


def shared_token():
    """True when the studio shares the Never Solved bot (it must then pause while the stickman bot waits for a
    reply: Telegram allows one reader of a bot's updates at a time)."""
    return not os.environ.get("STUDIO_BOT_TOKEN")


class TelegramError(Exception):
    def __init__(self, code, desc):
        super().__init__(f"HTTP {code}: {desc}")
        self.code, self.desc = code, desc


class Telegram:
    def __init__(self, tok=None, timeout=60):
        self.tok = tok or token()
        self.timeout = timeout

    def call(self, method, files=None, **params):
        if not self.tok:
            raise TelegramError(0, "no bot token")
        url = f"https://api.telegram.org/bot{self.tok}/{method}"
        if files:
            b = uuid.uuid4().hex
            body = bytearray()
            for k, v in params.items():
                v = json.dumps(v) if isinstance(v, (dict, list)) else str(v)
                body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
            for k, p in files.items():
                body += (f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{Path(p).name}"\r\n'
                         f'Content-Type: application/octet-stream\r\n\r\n').encode() + Path(p).read_bytes() + b"\r\n"
            body += f"--{b}--\r\n".encode()
            req = urllib.request.Request(url, data=bytes(body),
                                         headers={"Content-Type": f"multipart/form-data; boundary={b}"})
        else:
            data = json.dumps({k: v for k, v in params.items() if v is not None}).encode()
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        wait = int(params.get("timeout", 0) or 0)
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=wait + (600 if files else self.timeout)) as r:
                    return json.load(r)["result"]
            except urllib.error.HTTPError as e:
                try:
                    j = json.load(e)
                except Exception:
                    j = {}
                if e.code == 429:
                    time.sleep(int(j.get("parameters", {}).get("retry_after", 5)) + 1)
                    continue
                if e.code < 500:
                    raise TelegramError(e.code, j.get("description", "")) from None
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                pass
            time.sleep(3 * (attempt + 1))
        raise TelegramError(-1, f"{method}: no answer after retries")

    # --- convenience
    def send(self, chat, text, buttons=None):
        msgs = []
        for i in range(0, len(text), 4000):
            last = i + 4000 >= len(text)
            msgs.append(self.call("sendMessage", chat_id=chat, text=text[i:i + 4000],
                                  disable_web_page_preview=True,
                                  reply_markup=keyboard(buttons) if (buttons and last) else None))
        return msgs[-1]

    def edit(self, chat, msg_id, text, buttons=None):
        try:
            return self.call("editMessageText", chat_id=chat, message_id=msg_id, text=text[:4000],
                             disable_web_page_preview=True, reply_markup=keyboard(buttons) if buttons else None)
        except TelegramError as e:
            if "not modified" in e.desc:
                return None
            raise

    def drop_buttons(self, chat, msg_id):
        try:
            self.call("editMessageReplyMarkup", chat_id=chat, message_id=msg_id,
                      reply_markup={"inline_keyboard": []})
        except TelegramError:
            pass

    def answer(self, cb_id, text=""):
        try:
            self.call("answerCallbackQuery", callback_query_id=cb_id, text=text[:190])
        except TelegramError:
            pass

    def send_file(self, chat, kind, path, caption="", buttons=None):
        method = {"video": "sendVideo", "photo": "sendPhoto", "document": "sendDocument", "audio": "sendAudio"}[kind]
        params = dict(chat_id=chat, caption=caption[:1000])
        if kind == "video":
            params["supports_streaming"] = "true"
        if buttons:
            params["reply_markup"] = keyboard(buttons)
        return self.call(method, files={kind: path}, **params)

    def updates(self, offset, wait=20):
        return self.call("getUpdates", offset=offset, timeout=wait,
                         allowed_updates=["message", "callback_query"])

    def set_commands(self, cmds):
        self.call("setMyCommands", commands=[{"command": c, "description": d} for c, d in cmds])


def keyboard(rows):
    """rows: [[(label, data), ...], ...] -> inline keyboard (callback data <= 64 bytes)."""
    out = []
    for row in rows:
        r = []
        for label, data in row:
            if data.startswith("http"):
                r.append({"text": label, "url": data})
            else:
                assert len(data.encode()) <= 64, data
                r.append({"text": label, "callback_data": data})
        out.append(r)
    return {"inline_keyboard": out}
