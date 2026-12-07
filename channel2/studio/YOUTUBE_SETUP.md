# Connecting Minute Mayhem (Channel 2) to the Telegram studio

The studio reuses the Never Solved **Google app** (same Google Cloud project, Client ID and secret). It gets its
**own login** for Minute Mayhem, stored as `C2_YT_*` (GitHub secrets + your Chromebook's `keys.env`).

The Never Solved login (`YT_REFRESH_TOKEN`) is never read or changed. The studio refuses to upload to Never Solved,
or to any channel you haven't confirmed in Telegram.

## A. Google Cloud (Chromebook, Chrome; about 3 minutes, free)

1. Open https://console.cloud.google.com and pick the project you made for Never Solved (top bar, project picker).
2. **Turn on analytics:**
   - Go to *APIs & Services* → *Library*, search **YouTube Analytics API** and press **Enable**.
   - The YouTube Data API v3 is already on.
3. **Check how the app is published:** go to *Google Auth Platform* (or *APIs & Services* → *OAuth consent screen*)
   → *Audience*.
   - If **Publishing status = In production**: nothing to do.
   - If it says **Testing**:
     - Under *Test users*, add the Google account that owns Minute Mayhem.
     - Also consider pressing **Publish app**. In Testing mode Google expires logins after 7 days, and the studio
       would lose access every week.
     - Publishing your own unverified app is free. You only see a "Google hasn't verified this app" warning during
       sign-in.

## B. Sign in for Minute Mayhem (Chromebook, Linux terminal)

1. Copy and paste the following into the terminal. It fetches only the sign-in script and doesn't change your
   checkout:

   ```
   cd ~/survive-shorts && git fetch -q origin claude/keen-knuth-amfuv4 && git show FETCH_HEAD:channel2/studio/youtube_auth.py > ~/c2_auth.py && python3 ~/c2_auth.py
   ```
2. Chrome opens Google sign-in:
   - Pick the Google account that owns Minute Mayhem.
   - If your iPhone shows "Is it you trying to sign in?", tap **Yes**.
3. On **"Choose an account or brand account"**, pick **Minute Mayhem**. Don't pick Never Solved or And Then What.
4. If you see **"Google hasn't verified this app"**, tap **Advanced** → **Go to … (unsafe)**. It's your own app.
5. Tick all the boxes:
   - manage your YouTube videos;
   - view your YouTube account;
   - view YouTube Analytics reports.

   Then press **Continue**.
6. The browser says "Signed in!". If it shows an error page instead, copy the whole address from the address bar,
   paste it into the terminal and press Enter.
7. The terminal shows the channel name and ID:
   - It refuses Never Solved outright.
   - It asks before saving any channel not called Minute Mayhem.
   - It then asks "Copy the Minute Mayhem login into GitHub secrets now?". Type **yes**. It saves
     `C2_YT_CLIENT_ID`, `C2_YT_CLIENT_SECRET` and `C2_YT_REFRESH_TOKEN` as GitHub secrets without printing them.

## C. Confirm and test (iPhone, Telegram, the studio bot)

1. **/settings** → **🔗 Check YouTube connection**.
   - The bot signs in from the cloud and replies with the **exact channel name and channel ID**, plus whether
     YouTube Analytics works.
   - Press **✅ Yes, this is Minute Mayhem** only if both are right. Until you do, nothing can be uploaded.
2. **/settings** → **🔒 Private test upload** → **Yes**.
   - The bot uploads a 4-second plain test card as **PRIVATE** (only you can see it) and reports the link and
     YouTube's processing status.
   - It runs once only. The cruise video is never used.
3. Optional: **/settings** → **🔍 Check public permission** → **Yes**.
   - The bot switches the private test card to **unlisted** (reachable by link only, never listed), reads what
     YouTube did, then sets it back to private.
   - It tells you whether our Google project may make API uploads visible, or whether YouTube locks them to private
     because the project hasn't passed Google's API audit.
4. Only after both checks pass does **🌍 Allow public publishing** become available. It stays off until you press it.
   - **If uploads are locked to private:** you still approve every video in Telegram. The studio uploads it
     privately, and you press Publish or Schedule in YouTube Studio.
   - The free Google audit (YouTube API Services audit form) lifts the lock; it takes days to weeks.

## What is enforced

- **Channel:** the login's channel must equal the channel you confirmed in Telegram. Never Solved is refused.
- **Approval:** nothing is uploaded without **Approve + publish** and a confirmation tap. Every new version needs
  its own approval.
- **Duplicates:**
  - Each upload carries a hidden tag (episode, version and file fingerprint).
  - A repeated press or retry finds the existing video instead of uploading twice.
  - The private test runs once.
- **Scheduling:** YouTube publishes it at the set time. Needs public publishing allowed.
- **Analytics:** official APIs only, reported after 24 h, 72 h and 7 days, plus /analytics on demand. Missing
  numbers are reported as unavailable, never estimated.
- **Credentials:** they live only in your Chromebook's `keys.env` (git-ignored) and GitHub secrets. They are never
  printed, committed or sent to Telegram.
