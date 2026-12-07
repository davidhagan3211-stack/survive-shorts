# Connecting Minute Mayhem (Channel 2) from your iPhone

Everything happens on the iPhone, in Safari and Telegram. You don't need the Chromebook, a terminal or any new app.
Nothing costs money.

How it works:
1. In Telegram, tap **📱 Connect YouTube**. Google's sign-in page opens in Safari.
2. Pick **Minute Mayhem** and approve.
3. Google sends Safari to the studio's own page, which runs free on GitHub Pages:
   `https://davidhagan3211-stack.github.io/survive-shorts/oauth/`
4. That page **encrypts** the one-time sign-in code to the bot and passes on only the encrypted text, through a free
   relay (ntfy.sh). The code is never shown or kept. It never goes through Telegram.
5. The bot exchanges the code, which only works with its secret PKCE key and the client secret, and checks which
   channel you picked. It then asks you in Telegram to confirm the exact channel name and ID.

What is kept separate:
- **Never Solved is refused.** If its login arrives, the bot revokes it straight away and saves nothing.
- Never Solved's own login (`YT_*`, Desktop client) is never read or touched.

## A. One-time set-up (Safari, about 10 minutes)

**Tip:** GitHub and Google Cloud hide some menus on phones. On each of their pages, tap **aA** in Safari's address
bar and choose **Request Desktop Website**, then zoom in as needed.

### 1. Turn on the callback page (GitHub Pages, free)

1. Open https://github.com/davidhagan3211-stack/survive-shorts/settings/pages
2. Under *Build and deployment*, set:
   - **Source:** Deploy from a branch.
   - **Branch:** `claude/keen-knuth-amfuv4`, folder **`/docs`**.
3. Press **Save**.
4. After 1–2 minutes, https://davidhagan3211-stack.github.io/survive-shorts/oauth/ should say **"Nothing to do
   here"**. That means the page is online.

Only the `docs/` folder is published: one small page, with no cookies or tracking.

### 2. Create the Web sign-in client (Google Cloud, free)

1. Open https://console.cloud.google.com/auth/clients
2. At the top, make sure the **project you made for Never Solved** is selected. The studio reuses it.
3. Press **+ Create client**, then fill in:
   - **Application type:** **Web application**.
   - **Name:** `Minute Mayhem studio`.
   - *Authorized JavaScript origins:* leave empty.
   - *Authorized redirect URIs:* press **+ Add URI** and paste exactly this, with the slash at the end:
     ```
     https://davidhagan3211-stack.github.io/survive-shorts/oauth/
     ```
4. Press **Create**.
5. A box shows the **Client ID** and **Client secret**. Copy each one now (use the copy icons), for step 4.
   - Google shows the secret only once.
   - If you lose it, open the client and press **Add secret**.
6. If Google mentions *authorized domains*:
   - Open https://console.cloud.google.com/auth/branding
   - Under *Authorized domains*, add `davidhagan3211-stack.github.io` and **Save**.

### 3. APIs and app status (Google Cloud)

1. **YouTube Analytics API:** open https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com and
   press **Enable** (it says *Manage* if it's already on).
2. **YouTube Data API v3:** this should already be on from Never Solved. To check, open
   https://console.cloud.google.com/apis/library/youtube.googleapis.com
3. **Audience:** open https://console.cloud.google.com/auth/audience
   - **Publishing status = In production:** nothing to do.
   - **Testing:**
     - Add the Google account that owns Minute Mayhem under *Test users*.
     - Better still, press **Publish app**. In Testing mode Google ends the login after 7 days.
     - Publishing your own app is free. Sign-in then shows a "Google hasn't verified this app" warning, which is
       normal.

### 4. Two GitHub secrets (Safari)

1. Open https://github.com/davidhagan3211-stack/survive-shorts/settings/secrets/actions/new
2. Add the Client ID:
   - **Name:** `C2_YT_WEB_CLIENT_ID`
   - **Secret:** paste the Client ID.
   - Press **Add secret**.
3. Open the same link again and add the Client secret:
   - **Name:** `C2_YT_WEB_CLIENT_SECRET`
   - **Secret:** paste the Client secret.
   - Press **Add secret**.

GitHub stores secrets encrypted and never shows them again, not even to the bot's logs.

## B. Connect (Telegram + Safari, about 1 minute)

1. In the studio bot, open **/settings** and tap **📱 Connect YouTube**.
   - The first time, the bot can't see the new secrets yet. Tap **🔄 I've added the secrets: reload**, wait a
     minute, then tap **📱 Connect YouTube** again.
   - If something from part A is missing, the bot says exactly what (for example, "the callback page is not online
     yet" or "Google doesn't know the callback address").
2. Tap **🔐 Sign in with Google**. The link works once, for 15 minutes.
   - Telegram may open it in its built-in Safari view. That's fine.
   - Telegram's compass icon opens it in Safari itself.
3. Choose the **Google account** that owns Minute Mayhem.
4. On **"Choose an account or brand account"**, pick **Minute Mayhem**. Don't pick Never Solved or And Then What.
5. If you see **"Google hasn't verified this app"**, tap **Advanced** → **Go to … (unsafe)**. It's your own app.
6. Tick **every** box, then **Continue**:
   - manage your YouTube videos;
   - view your YouTube account;
   - view YouTube Analytics reports.
7. The page says **✅ Signed in**. Tap **Return to Telegram**.
8. Within a few seconds the bot shows the **channel name and channel ID**. Tap **✅ Yes, this is Minute Mayhem**
   only if both are right.
   - Until you confirm, the new login is kept locked and unused.
   - **✖ No** discards it and revokes it at Google.

## C. Test before anything goes public (Telegram)

1. **/settings** → **🔒 Private test upload** → **Yes**.
   - The bot uploads a 4-second test card as **PRIVATE** and reports YouTube's status.
   - It runs once only. The cruise video is never used.
2. **/settings** → **🔍 Unlisted visibility test** → **Yes**.
   - The bot uploads a **new** 4-second card as **unlisted**: never listed or searchable, only reachable by its
     link.
   - The visibility is set in the upload itself, the same way the working Roblox and Never Solved bots publish.
   - It reads back what YouTube recorded, then sets the card to private.
   - Pressing it again reuses the same card.
   - Google ended the old "unverified projects are locked to private" rule on 2 November 2026 (YouTube API
     revision history), so no audit is needed.
3. Only after both tests pass can you tap **🌍 Allow public publishing**. It stays off until you do.
   - Please don't delete a test card while a test is running.
   - The first visibility check (7 December) failed with "video not found" because the private card had already
     been removed from the channel.

## Where the login is kept, and what is enforced

- **Storage:**
  - Google's long-lived refresh token is sealed with AES-256-GCM, bound to the channel ID.
  - The key is derived from two GitHub secrets (`C2_YT_WEB_CLIENT_SECRET` and the Telegram bot token).
  - It is stored in the studio's state branch. Without both secrets the sealed text is useless.
  - It is never printed, never sent to Telegram, and never written in plain text anywhere.
- **Rotating a secret:** if you change either secret, the sealed login can't be opened any more. The bot then says
  so; tap **📱 Connect YouTube** again.
- **Turning access off:** remove it at https://myaccount.google.com/connections (choose the Minute Mayhem account).
- **The sign-in code** is exposed only to:
  - Google;
  - Safari on your phone;
  - GitHub Pages, which serves the callback page and sees the address it was asked for.

  The code works once, for a few minutes, and only together with the bot's one-time PKCE key and the client secret.
  The relay only ever sees ciphertext.
- **Channel:**
  - Every upload first checks that the login is the channel you confirmed.
  - Never Solved is refused.
  - Confirming a different channel later resets the private test and turns public publishing off.
- **Approval:** nothing is uploaded without **Approve + publish** and a confirmation tap. Every new version needs
  its own approval.
- **Duplicates:**
  - A hidden tag (episode, version and file fingerprint) means a repeated press finds the existing video.
  - The private test runs once.
  - Each sign-in link works once.

## Fallback: the Chromebook sign-in (not needed any more)

`youtube_auth.py` still works. It uses the Desktop client with a local sign-in and the `C2_YT_*` secrets. If both
logins exist, the iPhone login is used.
