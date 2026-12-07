"""Persistent studio state (stdlib only).

The state is one JSON file, `state.json`, on its own git branch `studio-state` of this repository. It survives
Claude Code sessions, listener restarts and workflow re-runs; its git history is the audit log (who approved what,
when). Every change is a transaction: fetch the newest state, apply a function, commit, push; a rejected push
(another job wrote first) retries from the newest state. Jobs never overwrite each other's changes.

    GitStore(repo_dir)   in GitHub Actions (a clone with push rights through GITHUB_TOKEN)
    FileStore(path)      tests and local dry runs
"""
import copy
import json
import os
import subprocess
import time
from pathlib import Path

BRANCH = os.environ.get("STUDIO_STATE_BRANCH", "studio-state")


def empty_state():
    return {"version": 1, "seen_updates": [], "pending_input": None, "jobs": {}, "channels": {}}


def channel_state():
    return {"paused": False, "settings": {}, "ideas": {}, "batches": [], "episodes": {}, "queue": [],
            "active": None, "last_ideas_date": None, "counter": 0, "ledger": []}


class FileStore:
    def __init__(self, path):
        self.path = Path(path)

    def load(self):
        return json.loads(self.path.read_text()) if self.path.exists() else empty_state()

    def save_debug(self, name, text):
        p = self.path.parent / "debug" / f"{name}.txt"
        p.parent.mkdir(exist_ok=True)
        p.write_text(text)

    def transact(self, fn, msg="studio"):
        st = self.load()
        before = copy.deepcopy(st)
        out = fn(st)
        if st != before:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(st, indent=1, ensure_ascii=False))
            os.replace(tmp, self.path)
        return out


class GitStore:
    """A small separate clone of the state branch (created on first use as an orphan branch)."""

    def __init__(self, workdir, remote=None):
        self.dir = Path(workdir)
        self.remote = remote or self._origin_url()
        self._init()

    @staticmethod
    def _origin_url():
        return subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True,
                              check=True).stdout.strip()

    def _git(self, *a, check=True):
        return subprocess.run(["git", "-C", str(self.dir), *a], capture_output=True, text=True, check=check)

    def _init(self):
        if (self.dir / ".git").exists():
            return
        self.dir.mkdir(parents=True, exist_ok=True)
        self._git("init", "-q")
        self._git("remote", "add", "origin", self.remote)
        self._git("config", "user.name", "studio-bot")
        self._git("config", "user.email", "studio-bot@users.noreply.github.com")
        # reuse the checkout's credentials (actions/checkout stores them as an extraheader)
        hdr = subprocess.run(["git", "config", "--get-regexp", r"http\..*\.extraheader"], capture_output=True,
                             text=True).stdout.strip()
        if hdr:
            k, v = hdr.split(" ", 1)
            self._git("config", k, v)
        self._sync()

    def _sync(self):
        r = self._git("fetch", "-q", "--depth", "1", "origin", BRANCH, check=False)
        if r.returncode == 0:
            self._git("checkout", "-q", "-B", BRANCH, "FETCH_HEAD")
            self._git("reset", "-q", "--hard", "FETCH_HEAD")
            return True
        if not self._git("rev-parse", "--verify", "-q", "HEAD", check=False).stdout.strip():
            self._git("checkout", "-q", "--orphan", BRANCH)
            (self.dir / "state.json").write_text(json.dumps(empty_state(), indent=1))
            (self.dir / "README.md").write_text("Studio state for the Telegram content studio (channel2/studio). "
                                                "Written by the bot; history = audit log. Do not edit by hand while "
                                                "the bot runs.\n")
            self._git("add", "-A")
            self._git("commit", "-q", "-m", "studio state: start")
            self._git("push", "-q", "origin", BRANCH, check=False)
        return False

    def load(self):
        self._sync()
        p = self.dir / "state.json"
        return json.loads(p.read_text()) if p.exists() else empty_state()

    def save_debug(self, name, text):
        """Keep a raw AI answer for inspection (debug/<name>.txt on the state branch; our own content, no secrets)."""
        name = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in name)[:120]
        for attempt in range(5):
            self._sync()
            p = self.dir / "debug" / f"{name}.txt"
            p.parent.mkdir(exist_ok=True)
            p.write_text(text[:300000])
            self._git("add", str(p))
            self._git("commit", "-q", "-m", f"debug {name}", check=False)
            if self._git("push", "-q", "origin", f"HEAD:{BRANCH}", check=False).returncode == 0:
                return
            time.sleep(1 + attempt)

    def transact(self, fn, msg="studio"):
        for attempt in range(8):
            st = self.load()
            before = copy.deepcopy(st)
            out = fn(st)
            if st == before:
                return out
            (self.dir / "state.json").write_text(json.dumps(st, indent=1, ensure_ascii=False))
            self._git("add", "state.json")
            self._git("commit", "-q", "-m", msg[:200])
            if self._git("push", "-q", "origin", f"HEAD:{BRANCH}", check=False).returncode == 0:
                return out
            time.sleep(1 + attempt * 2)                 # someone else wrote first: redo on the newest state
        raise RuntimeError("state push kept failing")
