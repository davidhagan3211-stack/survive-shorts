# Telegram content studio (Channel 2)

Run the channel from your phone. Administration is automated; every creative and money decision is a button
you press.

```
ideas (09:00 UK daily, or /ideas)  ->  you pick (or type your own)  ->  researched script + visual plan + cost
  ->  Approve + produce  ->  production (stage updates)  ->  the finished video in Telegram
  ->  Approve + publish | Schedule | Request changes | Edit title/description | Draft | Reject
  ->  YouTube upload + link  ->  reports after 24 h, 72 h, 7 days
```

## Parts

| file | what |
|---|---|
| `bot.py` | All the logic: commands, buttons, approvals, queue, budget, state machine. No network of its own. |
| `store.py` | Persistent state: `state.json` on the `studio-state` branch; one git commit per change (= audit log). |
| `tg.py` | Telegram Bot API (inline buttons, files). Token: `STUDIO_BOT_TOKEN` if set, otherwise the existing bot. |
| `listen.py` | The always-on loop (GitHub Actions `c2-studio-bot.yml`, ~5 h 45 min per run, then hands over to a fresh run). |
| `ai.py`, `prompts/` | Ideas and scripts by Claude Code with web research (your existing Claude plan). |
| `produce.py`, `mockmeta.py`, `cli.py` | Production helpers; `c2-studio-produce.yml` runs the production. |
| `youtube.py`, `youtube_auth.py` | YouTube Data/Analytics APIs (OAuth); `c2-studio-publish.yml` uploads and reports. |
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

## Setup still needed from you (YouTube)

1. Put the Google OAuth Desktop client file in your home folder. The Never Solved project's client works if its
   OAuth consent screen allows your account.
2. Run `python3 channel2/studio/youtube_auth.py` on the Chromebook. When it asks which channel, pick **Channel 2**.
3. Send Claude the channel ID it prints. Claude writes it into `channels.json` (`youtube.channel_id`) and copies
   the three `C2_YT_*` keys into GitHub secrets.
4. Private test upload (a 4-second test card, never the cruise video): `c2-studio-publish.yml` with
   `action=test-private`.
5. If the Google project is unaudited, YouTube locks API uploads to private. The studio then uploads privately
   and you press Publish in YouTube Studio, until Google's audit is approved.
