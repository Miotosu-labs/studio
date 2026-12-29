"""The browser install in ci-reusable.yml: checks on one machine wait for each other (THO-2158)."""
import os
import pathlib
import subprocess
import tempfile
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
JOBS = yaml.safe_load((ROOT / ".github/workflows/ci-reusable.yml").read_text())["jobs"]
STEPS = [s["run"] for j in JOBS.values() for s in j.get("steps", []) if "playwright install" in s.get("run", "")]
SCRIPTS = [s[s.index("for try in"):] for s in STEPS]
# Like apt-get: it fails at once when another one holds the lock. The first $FAIL calls fail as well.
NPX = """#!/bin/bash
echo call >> "$D/calls"
[ "$(wc -l < "$D/calls")" -gt "${FAIL:-0}" ] || exit 1
mkdir "$D/held" 2>/dev/null || { echo "Could not get lock"; exit 100; }
sleep 0.3
rmdir "$D/held"
"""


class Install(unittest.TestCase):
    def go(self, script, at_once=1, fail=0):
        with tempfile.TemporaryDirectory() as d:
            pathlib.Path(d, "npx").write_text(NPX)
            os.chmod(d + "/npx", 0o755)
            env = {**os.environ, "PATH": d + ":" + os.environ["PATH"], "D": d, "FAIL": str(fail),
                   "APT_WAIT_FILE": d + "/lock", "APT_WAIT": "0"}
            runs = [subprocess.Popen(["bash", "-e", "-c", script], env=env, stdout=subprocess.PIPE) for _ in range(at_once)]
            codes = [(p.communicate(), p.returncode)[1] for p in runs]
            return codes, len(pathlib.Path(d, "calls").read_text().split())

    def test_both_jobs_wait(self):
        self.assertEqual(len(SCRIPTS), 2)
        for s in SCRIPTS:
            self.assertEqual(self.go(s, at_once=4), ([0] * 4, 4))

    def test_it_tries_again_and_then_gives_up(self):
        for s in SCRIPTS:
            self.assertEqual(self.go(s, fail=2), ([0], 3))
            self.assertEqual(self.go(s, fail=9), ([1], 3))


if __name__ == "__main__":
    unittest.main()
