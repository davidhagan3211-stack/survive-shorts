# Telegram content studio (Channel 2: Minute Mayhem)

Run the channel from your phone with plain replies, the same way as the Roblox story bot. Administration is
automatic; the creative and money decisions stay yours.

```
09:00 UK: 5 ideas, top-rated first
  reply 1-5 | "new" (5 fresh ones) | "skip" (no video today) | your own idea ("What if ...")
  no reply in 60 min = #1 is made (auto-pick; switch it off in /settings), only within the monthly caps
-> research + script (Claude Code) -> production (plates, Joey, film, captions, sound, overlay, QC): no approval
   needed inside the caps; over the cap it stops and asks
-> the finished video in Telegram (title, description, runtime, credits used)
   reply "post" | "schedule 6pm" | "redo" | "reject" | or describe the changes
-> YouTube (MinuteMayhemTV) + the link; analytics after 24 h, 72 h, 7 days
```

Visible commands: /ideas /status /queue /drafts /analytics /pause /resume /settings. Advanced controls are in
/settings: idea time, auto-pick, "ask me before producing" (script approval), caps, spending, scheduled videos,
test mode, cancel, YouTube connection and tests.

The production method is unchanged: `c2-studio-produce.yml` (Claude Code writes the story with the creative guide,
one Joey take, free plates, `film.py`, overlay, QC) exactly as for the plane and cruise videos.

## Parts

| file | what |
|---|---|
| `bot.py` | All the logic: commands, buttons, approvals, queue, budget, state machine. No network of its own. |
| `store.py` | Persistent state: `state.json` on the `studio-state` branch; one git commit per change (= audit log). |
| `tg.py` | Telegram Bot API (inline buttons, files). Token: `STUDIO_BOT_TOKEN` if set, otherwise the existing bot. |
| `listen.py` | The always-on loop (GitHub Actions `c2-studio-bot.yml`, ~5 h 45 min per run, then hands over to a fresh run). |
| `ai.py`, `prompts/` | Ideas and scripts by Claude Code with web research (your existing Claude plan). |
| `produce.py`, `mockmeta.py`, `cli.py` | Production helpers; `c2-studio-produce.yml` runs the production. |
| `youtube.py`, `webauth.py`, `docs/oauth/` | YouTube Data/Analytics APIs; the iPhone connection (OAuth web flow, encrypted hand-over, sealed login); `c2-studio-publish.yml` uploads and reports. `youtube_auth.py` = old Chromebook sign-in. |
| `channels.json` | One entry per channel. Each channel has its own YouTube login, narrator, guide, history, queue, budget, schedule and analytics. Only Channel 2 is active. |
| `test_bot.py` | Offline end-to-end tests (fake Telegram, mock AI, no spending): `python3 channel2/studio/test_bot.py`. |

## Safety (built in, tested in `test_bot.py`)

- **Authorisation:** only `STUDIO_ADMIN_ID` (repo variable; default `TELEGRAM_CHAT_ID`) is obeyed. Everyone else is
  ignored.
- **Duplicates:**
  - Every update is handled once.
  - Every button carries the episode and version it acts on, and works only in its state. A double tap, or an old
    message's button, can't start a second production, upload or payment.
  - At most one production runs at a time (workflow concurrency group as well).
- **Money:**
  - Nothing paid starts without **Approve + produce**. The estimate (ElevenLabs credits, $) is on the button.
  - Monthly caps (`channels.json` budget, changeable in /settings) are checked before every production. Over the
    cap, it waits and tells you.
  - A revision reuses the approved voice take. If your changes need new narration, it stops and asks.
- **Publishing:**
  - Nothing goes to YouTube without **Approve + publish** and a confirmation.
  - Every new version needs a fresh approval; earlier versions are kept.
  - Public API publishing stays OFF until a private test upload worked and you switch it on.
- **Test mode (default ON):**
  - Productions are mock runs that deliver the existing cruise video, so you can try every button for free.
  - Uploading a test-mode video is refused.
  - Switch to real productions in /settings.

## Hosting: why GitHub Actions, and its limits

Telegram needs one program reading the bot all the time. The cheapest option that uses existing infrastructure is
a GitHub Actions job:
- It runs for free, because the repository is public.
- Each run reads Telegram for about 5 h 45 min, then starts its own successor. The handover gap is under a minute.
- It restarts automatically when the studio code changes.

A cron schedule alone would not make an interactive bot. Its limits:
- Scheduled workflows run only from `main`, so there is no automatic restart if the chain ever breaks (for example
  during a GitHub outage). The fix is a one-line restart: `gh workflow run c2-studio-bot.yml --ref
  claude/keen-knuth-amfuv4`, or any push to `channel2/studio/`.
- GitHub's terms allow Actions for work related to the repository's project. This bot runs this repository's own
  production and publishing, but it is still a long-running job.

The upgrade, if you want always-on without those limits, is a Cloudflare Worker (free plan) receiving Telegram by
webhook. That needs a free Cloudflare account and a dedicated studio bot token, because a webhook would block the
stickman bot's reply reading on the shared token.

## Sharing the bot with the stickman bot

Telegram lets only one program read a bot's updates. Until `STUDIO_BOT_TOKEN` is set, the studio shares the Never
Solved bot. It stops reading while the stickman bot's `pick` job waits for your 1-5 reply (09:00 and 16:00 UK, up
to about an hour). Studio buttons pressed during that window are lost; press them again afterwards. A dedicated
bot removes this:
1. In Telegram, message @BotFather and send `/newbot`.
2. Add the token as the secret `STUDIO_BOT_TOKEN`.
3. Send the new bot /start.

## YouTube: Minute Mayhem

Step-by-step connection guide: `YOUTUBE_SETUP.md`. It is done entirely from the iPhone. In short:
1. One-time set-up in Safari:
   - turn on GitHub Pages (`docs/`);
   - create a Google **Web** client in the Never Solved project;
   - add the secrets `C2_YT_WEB_CLIENT_ID` and `C2_YT_WEB_CLIENT_SECRET`.
2. In Telegram: /settings → 📱 Connect YouTube → sign in with Google in Safari → pick Minute Mayhem → confirm the
   exact name and channel ID in Telegram.
3. Run the private test upload, once.
4. Optionally run the public-permission check.
5. Only then can you allow public publishing.

How it works (`webauth.py`, `docs/oauth/`):
- **The flow:** an OAuth web-server flow with PKCE. Google redirects to the GitHub Pages callback page.
- **The hand-over:** the page encrypts the code to the listener's one-time key (ECDH P-256, AES-256-GCM) and posts
  only the ciphertext to ntfy.sh. The listener decrypts it and exchanges it.
- **Storage:** the refresh token is sealed (AES-256-GCM) in the state as a pending login. It is used only after you
  confirm the channel.
- **Never Solved:** its login is revoked at once.
- **Fallback:** the Chromebook script `youtube_auth.py`.

Tests:
- `test_youtube.py` and `test_webauth.py`;
- `test_bot.py` (`test_iphone_connect`);
- `e2e_webauth.py`: the real page in Chromium, with the relay intercepted or, with `--real`, ntfy.sh. Runs in
  `c2-studio-webauth-test.yml`.
