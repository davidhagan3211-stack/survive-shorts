# Telegram content studio (Channel 2: Minute Mayhem)

Minute Mayhem runs by itself, like the Roblox story bot: two videos a day, seven days a week. Telegram gives you
updates and optional control; nothing needs you daily.

```
per slot (UK): ideas 09:00 -> public 12:00     ideas 14:00 -> public 19:00
  5 ideas, top-rated first (the 2:00 pm list avoids the morning's topic)
  reply 1-5 | "new" (5 fresh ones) | "skip" (no video this slot) | your own idea ("What if ...")
  no reply in 60 min = #1 is made (auto-pick; switch it off in /settings)
-> credit check (the monthly cap AND the real ElevenLabs balance; too few = slot skipped, you're told)
-> research + script (Claude Code) -> production (plates, Joey, film, captions, sound, overlay, QC): unchanged
-> quality gate (gate.py): technical checks + an independent Claude fact and creative review (>= 75/100)
   pass -> PUBLIC upload at the slot's time (a late video goes up when ready) -> the video + link + title,
           description and credits in Telegram -> analytics after 24 h, 72 h, 7 days
   fail -> NOT published; one picture-only correction (no new narration, no credits) -> gate again
           -> still failing: it waits for you: "post" | "schedule 6pm" | "redo" | "reject" | or describe changes
```

Visible commands: /status /pause /resume /analytics /costs /settings. /pause stops everything automatic (ideas,
auto-picks, productions, uploads). /settings has the times, auto-pick, auto-publish, "ask me before producing",
the credit cap, ideas now, queue, drafts, scheduled videos, test mode, cancel and the YouTube connection.

The production method is unchanged: `c2-studio-produce.yml` (Claude Code writes the story with the creative guide,
one Joey take, free plates, `film.py`, overlay, QC) exactly as for the plane and cruise videos. Only `gate.py` was
added after it.

## Parts

| file | what |
|---|---|
| `bot.py` | All the logic: commands, buttons, approvals, queue, budget, state machine. No network of its own. |
| `store.py` | Persistent state: `state.json` on the `studio-state` branch; one git commit per change (= audit log). |
| `tg.py` | Telegram Bot API (inline buttons, files). Token: `STUDIO_BOT_TOKEN` if set, otherwise the existing bot. |
| `listen.py` | The always-on loop (GitHub Actions `c2-studio-bot.yml`, ~5 h 45 min per run, then hands over to a fresh run). |
| `ai.py`, `prompts/` | Ideas and scripts by Claude Code with web research (your existing Claude plan). |
| `produce.py`, `mockmeta.py`, `cli.py` | Production helpers; `c2-studio-produce.yml` runs the production. |
| `gate.py`, `prompts/gate.md` | The quality gate before any automatic upload (technical checks + independent fact/creative review). |
| `credits.py` | The real ElevenLabs balance (`c2-credits.yml` at each slot; again right before the paid take). |
| `youtube.py`, `webauth.py`, `docs/oauth/` | YouTube Data/Analytics APIs; the iPhone connection (OAuth web flow, encrypted hand-over, sealed login); `c2-studio-publish.yml` uploads and reports. `youtube_auth.py` = old Chromebook sign-in. |
| `channels.json` | One entry per channel. Each channel has its own YouTube login, narrator, guide, history, queue, budget, schedule and analytics. Only Channel 2 is active. |
| `test_bot.py`, `test_gate.py` | Offline end-to-end tests (fake Telegram, mock AI, no spending): `python3 channel2/studio/test_bot.py`. |

## Safety (built in, tested in `test_bot.py`)

- **Authorisation:** only `STUDIO_ADMIN_ID` (repo variable; default `TELEGRAM_CHAT_ID`) is obeyed. Everyone else is
  ignored.
- **Duplicates:**
  - Every update is handled once.
  - Every button carries the episode and version it acts on, and works only in its state. A double tap, or an old
    message's button, can't start a second production, upload or payment.
  - At most one production runs at a time (workflow concurrency group as well).
- **Money:**
  - Monthly caps (`channels.json`: 10,000 ElevenLabs credits, $0 cash) are checked before a pick, after the
    script and before every production; the real ElevenLabs balance (shared with the stickman bot) is read at each
    slot and right before the paid take. Not enough = the slot is skipped and you're told. The bot never raises a
    cap, buys credits or upgrades anything.
  - A revision (and the automatic correction) reuses the voice take. If changes need new narration, it stops and
    asks.
- **Publishing:**
  - Automatic public uploads (your standing authorisation, 2026-12-07) happen only for real productions whose
    quality gate passed, on the confirmed channel, with public publishing switched on. `youtube.py` refuses an
    automatic upload without a passed gate (defence in depth). Never mock videos, test cards or the cruise video.
  - One upload per version: state checks plus a hidden tag (episode, version, file fingerprint); a failed upload
    retries once by itself.
  - Two videos never get the same publish time; earlier versions are kept.
- **Test mode:** productions are mock runs delivering the existing cruise video; they are never uploaded. Off since
  2026-12-07 (real productions).

## Claude usage limits (what pays for the creative work)

Ideas, scripts, the story folder, the film and the quality review run on **your Claude subscription**
(`CLAUDE_CODE_OAUTH_TOKEN`), not on separate pay-per-use API access, which would cost money. They run on GitHub
Actions, so nothing needs your Claude Code session open, but they share the plan's 5-hour and weekly limits with
your own Claude Code use. When a limit is reached:
- `claude_run.py` (workflow steps) and `ai.py` (`ClaudeLimit`, listener jobs) recognise the message and read its
  reset time; the production is **paused, not failed** (`cli.py limited`), and no other Claude work starts until
  the reset.
- The stopped run is the checkpoint. The resume reuses its story folder, the paid voice take, the plates and, if the
  film was finished, the film (only the checks run again). Partial film code is committed and continued. No voice
  take is ever paid twice; nothing unchecked is published.
- The listener's watchdog restarts any production whose run vanished (a lost dispatch) from its checkpoints.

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
