"""Self-test of the merge step in merge-when-green.yml: runs the real script with a stand-in for gh."""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
FLOW = yaml.safe_load(pathlib.Path(HERE, "../../.github/workflows/merge-when-green.yml").read_text())
SCRIPT = next(s["run"] for s in FLOW["jobs"]["merge"]["steps"] if s["name"] == "Squash-merge this pull request")

GH = '''#!/usr/bin/env python3
import json, os, subprocess, sys
a = sys.argv[1:]; d = os.environ["FAKE"]; c = json.load(open(d + "/case.json"))
open(d + "/calls", "a").write(" ".join(a[:3]) + "\\n")
if a[:2] == ["pr", "merge"]:
    n = open(d + "/calls").read().count("pr merge")
    if n > c.get("refusals", 0): print("ok"); sys.exit(0)
    print(c.get("answer", "GraphQL: Base branch was modified. Review and try the merge again."), file=sys.stderr); sys.exit(1)
if a[:2] == ["pr", "view"]: print(c.get("view", "OPEN CLEAN")); sys.exit(0)
if a[0] == "api":
    if c.get("api") == "refused": print("HTTP 403", file=sys.stderr); sys.exit(1)
    data = {"jobs": c.get("jobs", [])} if "/jobs" in a[1] else {"workflow_runs": c.get("runs", [])}
    r = subprocess.run(["jq", "-r", a[a.index("--jq") + 1]], input=json.dumps(data), text=True, capture_output=True)
    print(r.stdout, end=""); sys.exit(r.returncode)
'''
RED = {"runs": [{"id": 2, "conclusion": "cancelled"}, {"id": 1, "conclusion": "failure"}],
       "jobs": [{"name": "checks / unit", "conclusion": "failure"}, {"name": "deploy", "conclusion": "skipped"}]}


class Merge(unittest.TestCase):
    def go(self, title="feat: x", body="", attempt="1", **case):
        with tempfile.TemporaryDirectory() as d:
            pathlib.Path(d, "case.json").write_text(json.dumps(case))
            pathlib.Path(d, "gh").write_text(GH)
            os.chmod(d + "/gh", 0o755)
            r = subprocess.run(["bash", "-e", "-c", SCRIPT], capture_output=True, text=True, env={
                **os.environ, "PATH": d + ":" + os.environ["PATH"], "FAKE": d, "HAS_APP": "true", "GH_TOKEN": "a", "READ_TOKEN": "b",
                "PR": "7", "REPO": "o/r", "BASE_REF": "main", "PR_TITLE": title, "PR_BODY": body, "WAIT": "0", "GITHUB_RUN_ATTEMPT": attempt,
                "WORKFLOW_REF": "o/r/.github/workflows/ci.yml@refs/pull/7/merge"})
            calls = pathlib.Path(d, "calls").read_text()
        return r.returncode, r.stdout + r.stderr, calls.count("pr merge"), calls.count("pr update-branch")

    def test_it_merges(self):
        self.assertEqual(self.go()[0::2], (0, 1))

    def test_it_merges_on_the_third_try_when_main_moved(self):
        code, _, merges, _ = self.go(refusals=2)
        self.assertEqual((code, merges), (0, 3))

    def test_it_ends_red_after_five_tries(self):
        code, out, merges, _ = self.go(refusals=99)
        self.assertEqual((code, merges), (1, 5))
        self.assertIn("after 5 tries", out)

    def test_it_waits_while_github_works_out_the_state(self):
        self.assertEqual(self.go(refusals=1, answer="not mergeable", view="OPEN UNKNOWN")[0::2], (0, 2))

    def test_a_stale_branch_is_updated_once(self):
        code, _, merges, updates = self.go(refusals=99, view="OPEN BEHIND")
        self.assertEqual((code, merges, updates), (0, 1, 1))

    def test_another_refusal_asks_for_a_person_and_does_not_loop(self):
        code, out, merges, _ = self.go(refusals=99, answer="Repository rule violations found", view="OPEN BLOCKED")
        self.assertEqual((code, merges), (0, 1))
        self.assertIn("A person must look", out)

    def test_a_rerun_waits_while_github_still_says_blocked(self):
        answer = "the base branch policy prohibits the merge"
        self.assertEqual(self.go(attempt="2", refusals=2, answer=answer, view="OPEN BLOCKED")[0::2], (0, 3))
        self.assertEqual(self.go(attempt="2", refusals=99, answer=answer, view="OPEN BLOCKED")[0::2], (1, 5))

    def test_a_merge_that_went_through_after_all_counts(self):
        self.assertEqual(self.go(refusals=99, view="MERGED UNKNOWN")[0::2], (0, 1))

    def test_nothing_merges_while_main_is_red(self):
        code, out, merges, _ = self.go(**RED)
        self.assertEqual((code, merges), (1, 0))
        self.assertIn("Held: the checks on main are red (run 1: checks / unit)", out)

    def test_the_repair_merges_on_a_red_main(self):
        self.assertEqual(self.go(title="fix(main): repair the test", body="Fixes main\nFixes THO-1", **RED)[0::2], (0, 1))
        self.assertEqual(self.go(title="feat: x", body="Fixes main", **RED)[0::2], (1, 0))
        self.assertEqual(self.go(title="fix: x", body="", **RED)[0::2], (1, 0))

    def test_a_failed_deploy_holds_nothing(self):
        self.assertEqual(self.go(runs=RED["runs"], jobs=[{"name": "deploy", "conclusion": "failure"}])[0::2], (0, 1))

    def test_a_newer_green_main_holds_nothing(self):
        self.assertEqual(self.go(runs=[{"id": 3, "conclusion": "success"}] + RED["runs"], jobs=RED["jobs"])[0::2], (0, 1))

    def test_a_product_without_checks_on_main_merges(self):
        self.assertEqual(self.go(runs=[])[0::2], (0, 1))

    def test_it_merges_and_warns_when_main_cannot_be_read(self):
        code, out, merges, _ = self.go(api="refused")
        self.assertEqual((code, merges), (0, 1))
        self.assertIn("actions: read", out)


if __name__ == "__main__":
    unittest.main()
