"""Meta for a MOCK production (test mode): the existing cruise video stands in; nothing is spent or uploaded."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from produce import episode  # noqa: E402

eid, ver, run_id = sys.argv[1:4]
e = episode(eid)
s = e["scripts"][-1] if e["scripts"] else {}
print(json.dumps({
    "title": s.get("youtube_title") or e["title"],
    "description": s.get("youtube_description") or "(test run)",
    "hashtags": s.get("hashtags") or ["#shorts"],
    "sources": s.get("sources", []),
    "issues": "TEST RUN: this is the existing cruise video standing in for a real production. Nothing was "
              "spent. Uploading it is blocked (you publish the cruise video yourself).",
    "mock": True,
    "ref": {"repo_path": "channel2/stories/cruise_overboard/cruise_overboard.mp4", "run_id": run_id},
}, indent=1, ensure_ascii=False))
