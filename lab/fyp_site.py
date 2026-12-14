"""Public story website: rebuild it from the dashboard exports and publish it to GitHub Pages.

The website is the public face of the project and carries results only. The Streamlit dashboard, with the LSEG
upload, stays on the computer that holds the licensed data. After a monthly update that computer rebuilds the page
(reports/fyp_final/website/build_site.py) and publishes it here: one commit holding only index.html and .nojekyll,
pushed to the repository's gh-pages branch. Nothing else from the working tree is sent.

Publishing needs git, and push access to the repository: through the GitHub CLI login (`gh auth login`) when gh is
installed, otherwise git's own credentials.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "reports/fyp_final/website"
SITE_URL = "https://kkkkicu.github.io/regime-aware-stock-ranking-fyp/"
REPO = "https://github.com/KKKKICU/regime-aware-stock-ranking-fyp.git"
BRANCH = "gh-pages"

# "(top 8%)", "(bottom 3%)", "(percentile 87)": exact stock-level ranks, kept off the public page
_RANK = re.compile(r"\s*\((?:top|bottom) \d+%\)|\s*\(percentile \d+\)")
PUBLIC_KEYS = {"built", "n_tried", "stats", "monthly", "turnover", "latest", "phase_c", "portfolio"}


def plain_reason(text: str) -> str:
    """'high operating margin (top 1%)' -> 'high operating margin'."""
    return _RANK.sub("", text).strip()


def check_public(data: dict) -> list[str]:
    """Problems that would stop a publish: unexpected data blocks or exact ranks in the picks' reasons."""
    problems = [f"unexpected data block '{k}'" for k in sorted(set(data) - PUBLIC_KEYS)]
    for p in (data.get("latest") or {}).get("picks", []):
        for r in [*p.get("why", []), p.get("against", "")]:
            if _RANK.search(r or ""):
                problems.append(f"{p.get('ticker')}: exact rank in '{r}'")
    return problems


def page_data(html_text: str) -> dict | None:
    """The data block build_site.py inlines into the page (`const D = {...};`), or None."""
    m = re.search(r"const D = (\{.*?\});\s*\n", html_text)
    return json.loads(m.group(1).replace("<\\/", "</")) if m else None


def summary(data: dict | None) -> dict | None:
    if not data:
        return None
    return {"built": data.get("built"), "picks": (data.get("latest") or {}).get("decision"),
            "portfolio": bool(data.get("portfolio"))}


def exports_latest() -> str | None:
    """Newest decision in the dashboard exports: what a rebuild would put on the page."""
    p = ROOT / "reports/fyp_final/dashboard/this_month.json"
    return json.loads(p.read_text()).get("decision") if p.exists() else None


def local() -> dict | None:
    """What the page on this computer shows (after the last build)."""
    p = SITE / "index.html"
    return summary(page_data(p.read_text())) if p.exists() else None


def published(url: str = SITE_URL, timeout: float = 10) -> dict | None:
    """What the public page shows now, or None when it cannot be reached."""
    try:
        with urllib.request.urlopen(f"{url}?nocache={int(time.time())}", timeout=timeout) as r:
            return summary(page_data(r.read().decode("utf-8")))
    except Exception:
        return None


def build(python: str = sys.executable) -> dict:
    """Rebuild index.html from the current dashboard exports; returns the local summary."""
    res = subprocess.run([python, str(SITE / "build_site.py")], cwd=ROOT, capture_output=True, text=True)
    if res.returncode:
        raise RuntimeError((res.stderr or res.stdout).strip().splitlines()[-1] if (res.stderr or res.stdout) else "build failed")
    problems = check_public(json.loads((SITE / "site_data.json").read_text()))
    if problems:
        raise RuntimeError("Not safe to publish: " + "; ".join(problems))
    return local()


def _git(args: list[str], cwd: Path, env: dict | None = None, repo: str = REPO) -> str:
    pre = ["git"]
    if repo.startswith("https://") and shutil.which("gh"):
        pre += ["-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential"]
    res = subprocess.run(pre + args, cwd=cwd, env=env, capture_output=True, text=True)
    if res.returncode:
        raise RuntimeError(f"git {args[0]} failed: {(res.stderr or res.stdout).strip()}")
    return res.stdout.strip()


def publish(index: Path = SITE / "index.html", repo: str = REPO, branch: str = BRANCH, cwd: Path = ROOT,
            message: str | None = None) -> str:
    """Commit index.html (+ .nojekyll) on top of the branch's current tip and push it; returns the new commit id.

    Uses a throw-away git index, so the working tree, the current branch and its staged files are untouched.
    """
    data = page_data(index.read_text())
    if data is None:
        raise RuntimeError(f"{index} has no data block; rebuild the site first")
    problems = check_public(data)
    if problems:
        raise RuntimeError("Not safe to publish: " + "; ".join(problems))
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index")}
        blob = _git(["hash-object", "-w", str(index)], cwd, repo=repo)
        empty = _empty_blob(cwd)
        subprocess.run(["git", "update-index", "--index-info"], cwd=cwd, env=env, check=True, text=True,
                       input=f"100644 blob {blob}\tindex.html\n100644 blob {empty}\t.nojekyll\n")
        tree = _git(["write-tree"], cwd, env=env, repo=repo)
    tip = _git(["ls-remote", repo, f"refs/heads/{branch}"], cwd, repo=repo).split("\t")[0]
    parent: list[str] = []
    if tip:
        _git(["fetch", "-q", repo, branch], cwd, repo=repo)
        parent = ["-p", tip]
    msg = message or f"Update the public website (picks {data['latest']['decision']}, built {data['built']})"
    commit = _git(["commit-tree", tree, *parent, "-m", msg], cwd, repo=repo)
    _git(["push", "-q", repo, f"{commit}:refs/heads/{branch}"], cwd, repo=repo)
    return commit


def _empty_blob(cwd: Path) -> str:
    res = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=cwd, input="", capture_output=True, text=True, check=True)
    return res.stdout.strip()
