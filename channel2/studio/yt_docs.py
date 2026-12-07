"""Prints Google's current YouTube API documentation sentences about private-locked uploads from unverified
projects, the audit, and videoNotFound (public pages only; used for the 2026-12-07 investigation)."""
import html
import re
import urllib.request

PAGES = ["https://developers.google.com/youtube/v3/docs/videos/insert",
         "https://developers.google.com/youtube/v3/docs/videos/update",
         "https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits",
         "https://developers.google.com/youtube/v3/revision_history"]
KEY = re.compile(r"unverified|private viewing|locked|audit|videoNotFound|July 28, 2020|28 July 2020", re.I)
for url in PAGES:
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}),
                                     timeout=30).read().decode("utf-8", "replace")
    except Exception as e:
        print(f"== {url}: {e}")
        continue
    upd = re.search(r"Last updated ([^<]{5,60})", raw)
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", "", raw))))
    print(f"== {url} ({upd.group(1).strip() if upd else 'no date'})")
    seen = set()
    for sent in re.split(r"(?<=[.!?])\s+", text):
        if KEY.search(sent) and len(sent) < 700 and sent not in seen:
            seen.add(sent)
            print("  -", sent)
            if len(seen) >= 14:
                break
