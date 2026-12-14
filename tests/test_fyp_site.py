"""Public website publishing (lab/fyp_site.py): public-data guard, reading a built page, and the gh-pages push.

The push test publishes to a throw-away local bare repository, so it needs git but no network or GitHub login.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from lab import fyp_site as fs


def page(data: dict) -> str:
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    return f"<!doctype html><p>x</p>\n<script>\nconst D = {blob};\n\nconst NAMES = {{}};\n</script>\n"


DATA = {"built": "2026-12-08", "n_tried": 64, "stats": {}, "monthly": {}, "turnover": {}, "phase_c": {}, "portfolio": None,
        "latest": {"decision": "2026-11-30", "picks": [{"ticker": "NVDA", "why": ["high operating margin"], "against": "low sales yield"}]}}


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


class PublicData(unittest.TestCase):
    def test_plain_reason_drops_exact_ranks(self):
        self.assertEqual(fs.plain_reason("high operating margin (top 1%)"), "high operating margin")
        self.assertEqual(fs.plain_reason("low sales yield (bottom 3%)"), "low sales yield")
        self.assertEqual(fs.plain_reason("cheap against earnings (percentile 87)"), "cheap against earnings")
        self.assertEqual(fs.plain_reason("high beta (missing, treated as average)"), "high beta (missing, treated as average)")

    def test_check_public_flags_ranks_and_unknown_blocks(self):
        self.assertEqual(fs.check_public(DATA), [])
        bad = json.loads(json.dumps(DATA))
        bad["latest"]["picks"][0]["why"] = ["high operating margin (top 1%)"]
        bad["features"] = {}
        problems = fs.check_public(bad)
        self.assertEqual(len(problems), 2)
        self.assertIn("features", problems[0])

    def test_page_data_round_trip(self):
        d = dict(DATA, note="a </script> inside")
        self.assertEqual(fs.page_data(page(d)), d)
        self.assertEqual(fs.summary(fs.page_data(page(DATA))), {"built": "2026-12-08", "picks": "2026-11-30", "portfolio": False})
        self.assertIsNone(fs.page_data("<html>no data</html>"))


class Publish(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.remote = self.tmp / "remote.git"
        git("init", "-q", "--bare", str(self.remote), cwd=self.tmp)
        self.work = self.tmp / "work"
        self.work.mkdir()
        git("init", "-q", cwd=self.work)
        (self.work / "secret.csv").write_text("licensed,data\n")     # must never be pushed
        git("add", "secret.csv", cwd=self.work)
        self.index = self.work / "index.html"

    def published_files(self):
        return set(git("ls-tree", "--name-only", "gh-pages", cwd=self.remote).split())

    def test_first_and_second_publish(self):
        self.index.write_text(page(DATA))
        c1 = fs.publish(self.index, repo=str(self.remote), cwd=self.work)
        self.assertEqual(git("rev-parse", "gh-pages", cwd=self.remote), c1)
        self.assertEqual(self.published_files(), {"index.html", ".nojekyll"})
        self.assertIn("picks 2026-11-30", git("log", "-1", "--format=%s", "gh-pages", cwd=self.remote))

        self.index.write_text(page(dict(DATA, built="2027-01-05")))
        c2 = fs.publish(self.index, repo=str(self.remote), cwd=self.work)
        self.assertEqual(git("rev-parse", "gh-pages^", cwd=self.remote), c1)     # history kept, not overwritten
        self.assertEqual(git("rev-parse", "gh-pages", cwd=self.remote), c2)
        # the working repo's own staging area is untouched
        self.assertEqual(git("diff", "--cached", "--name-only", cwd=self.work), "secret.csv")

    def test_refuses_unsafe_page(self):
        bad = json.loads(json.dumps(DATA))
        bad["latest"]["picks"][0]["against"] = "low sales yield (bottom 3%)"
        self.index.write_text(page(bad))
        with self.assertRaises(RuntimeError):
            fs.publish(self.index, repo=str(self.remote), cwd=self.work)
        self.assertEqual(git("branch", "--list", cwd=self.remote), "")


if __name__ == "__main__":
    unittest.main()
