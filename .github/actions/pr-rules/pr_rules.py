"""Three rules for every pull request (THO-3153).

1. A gate file is changed by a person: every commit that touches one, and the
   account that started this run.
2. A database change says why when it opens something up. A migration that is
   already on main never changes.
3. Tests do not disappear without a reason.

Commits are not signed, so an agent that pretends to be a person in its commits is
not caught by the first half of rule 1. The account that started the run cannot be
faked, so its last push is always seen.
"""
import json
import os
import re
import subprocess
import sys

MERGE_APP = "miotosu-merge[bot]"  # it only brings a branch up to date
MIGRATION = re.compile(r"(^|/)migrations/[^/]+\.sql$")
SUPABASE = re.compile(r"(^|/)supabase/migrations/[^/]+\.sql$")
TEST_FILE = re.compile(r"(\.|-)(test|spec)\.[cm]?[tj]sx?$|(^|/)(__tests__|e2e|[Tt]ests?|UITests)/.*\.([cm]?[tj]sx?|swift|py)$"
                       r"|_test\.go$|(^|/)test_[^/]*\.py$")
TEST = {
    "js": re.compile(r"^[ \t]*(?:it|test)(?:\.(?!skip|todo|describe|step|use|before|after|beforeEach|afterEach)\w+)*[ \t]*[(`]", re.M),
    "swift": re.compile(r"\bfunc\s+test\w*\s*\(|@Test\b"),
    "go": re.compile(r"^func\s+(?:Test|Fuzz)\w*\(", re.M),
    "py": re.compile(r"^[ \t]*(?:async\s+)?def\s+test", re.M),
}
SKIP = {
    # test.skip(isMobile, "why") names its own condition and reason, so only a skip without a condition counts.
    "js": re.compile(r"\b(?:it|test|describe)\.(?:\w+\.)*(?:skip|todo|fixme)(?:\.each\b|\s*\(\s*[\"'`)])|\bx(?:it|test|describe)\s*\("),
    "swift": re.compile(r"\bXCTSkip\s*\(|@(?:Test|Suite)\s*\([^)]*\.disabled"),
    "go": re.compile(r"\b[tb]\.Skip\w*\("),
    "py": re.compile(r"@(?:pytest\.mark\.|unittest\.)skip|\bpytest\.skip\(|\.skipTest\("),
}


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, errors="replace", check=True).stdout


def show(ref, path):
    r = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 else ""


def kind(path):
    ext = path.rsplit(".", 1)[-1]
    return ext if ext in ("swift", "go", "py") else "js"


# Rule 1 -------------------------------------------------------------------------------------------

def commit_author(repo, sha):
    """The GitHub account behind a commit: (login, type). An unknown address gives (None, None)."""
    r = subprocess.run(["gh", "api", f"repos/{repo}/commits/{sha}", "--jq", "[.author.login, .author.type]"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"::error::Could not read who made commit {sha[:8]}: {r.stderr.strip()[:200]}")
    login, kind_ = json.loads(r.stdout)
    return login, kind_


def scripts_of(ref):
    try:
        return json.loads(show(ref, "package.json") or "{}").get("scripts") or {}
    except ValueError:
        return None


def rule_person(base, head, changed, person_only, sender, sender_type, author_of):
    guarded = re.compile(person_only)
    scripts = "package.json" in changed and scripts_of(base) != scripts_of(head)

    def is_gate(path):
        return bool(guarded.search(path)) or (scripts and path == "package.json")

    if not any(is_gate(p) for p in changed):
        return []
    faults = []
    if sender_type != "User" and sender != MERGE_APP:
        faults.append(f"This pull request changes gate files, and the last push came from {sender or 'an unknown account'}, "
                      "which is not a person. Take the change to the gate files out of this pull request.")
    for sha in git("rev-list", f"{base}..{head}").split():
        # For a merge commit, -c lists only the files that differ from every parent.
        files = git("diff-tree", "-c", "-r", "--no-commit-id", "--name-only", "--no-renames", sha).split("\n")
        hits = [f for f in files if f and is_gate(f)]
        if not hits:
            continue
        login, type_ = author_of(sha)
        if type_ != "User":
            faults.append(f"Commit {sha[:8]} by {login or 'an account that GitHub does not know'} changes "
                          f"{', '.join(hits[:4])}. Only a person may change these files.")
    return faults


# Rule 2 -------------------------------------------------------------------------------------------

NAME = r'(?:"[^"]+"|\w+)(?:\s*\.\s*(?:"[^"]+"|\w+))?'
REASONS = {
    "rls": "-- Reason without row-level security: ",
    "policy": "-- Reason for dropping a policy: ",
    "anon": "-- Reason for access without sign-in: ",
}


def plain_sql(text):
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    return re.sub(r"--[^\n]*", " ", text).lower()


def table_name(raw):
    parts = [p.strip().strip('"') for p in raw.split(".")]
    return ".".join(parts if len(parts) > 1 else ["public", parts[0]])


def has_reason(text, key):
    return re.search("^[ \t]*" + re.escape(REASONS[key]) + r"\S.{9,}", text, re.M | re.I) is not None


def rule_database(base, status, head_text, body, author_type):
    faults = []
    moved = [p for s, p in status if MIGRATION.search(p) and s != "A"]
    excused = author_type == "User" and re.search(r"^[ \t>*-]*Migration changed:\s*\S.{9,}", body, re.M | re.I)
    if moved and not excused:
        faults.append(f"{', '.join(moved)} is already on main, so the live database may hold it. "
                      "Leave it as it is and write a new migration.")
    added = {p: head_text(p) for s, p in status if s == "A" and SUPABASE.search(p)}
    sql = {p: plain_sql(t) for p, t in added.items()}
    secured = set()
    for text in sql.values():
        for m in re.finditer(rf"\balter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?({NAME})\s+enable\s+row\s+level\s+security", text):
            secured.add(table_name(m.group(1)))
    for path, text in sql.items():
        raw = added[path]
        open_tables = sorted({table_name(m.group(1)) for m in re.finditer(
            rf"\bcreate\s+(?:unlogged\s+)?table\s+(?:if\s+not\s+exists\s+)?({NAME})", text)} - secured)
        if re.search(r"\bdisable\s+row\s+level\s+security\b", text):
            open_tables.append("a table where the file switches it off")
        if open_tables and not has_reason(raw, "rls"):
            faults.append(f"{path}: no row-level security on {', '.join(open_tables)}. Switch it on in this pull request, "
                          f"or add a line that starts with \"{REASONS['rls']}\" and gives the reason.")
        if re.search(r"\bdrop\s+policy\b", text) and not has_reason(raw, "policy"):
            faults.append(f"{path}: drops a policy. Add a line that starts with \"{REASONS['policy']}\" and gives the reason.")
        for m in re.finditer(r"\bgrant\b([^;]*?)\bto\b([^;]*)", text):
            if re.search(r"\b(anon|public)\b", m.group(2)):
                if not has_reason(raw, "anon"):
                    faults.append(f"{path}: gives access to visitors who are not signed in (anon or public). Add a line that "
                                  f"starts with \"{REASONS['anon']}\" and gives the reason.")
                break
    return faults


# Rule 3 -------------------------------------------------------------------------------------------

def count(pattern, path, text):
    return len(pattern[kind(path)].findall(text))


def rule_tests(status, base_text, head_text, body):
    old = new = old_skip = new_skip = 0
    fewer = []
    for s, path in status:
        if not TEST_FILE.search(path):
            continue
        before = "" if s == "A" else base_text(path)
        after = "" if s == "D" else head_text(path)
        a, b = count(TEST, path, before), count(TEST, path, after)
        old, new = old + a, new + b
        old_skip, new_skip = old_skip + count(SKIP, path, before), new_skip + count(SKIP, path, after)
        if b < a:
            fewer.append(f"{path} ({a} to {b})")
    faults = []
    if new < old and not re.search(r"^[ \t>*-]*Tests removed:\**\s*\S.{9,}", body, re.M | re.I):
        faults.append(f"This pull request has {old - new} tests fewer than main: {', '.join(fewer[:6])}. Put them back, "
                      "or add a line \"Tests removed: <reason>\" to the text of the pull request.")
    if new_skip > old_skip and not re.search(r"^[ \t>*-]*Tests skipped:\**\s*\S.{9,}", body, re.M | re.I):
        faults.append(f"This pull request skips {new_skip - old_skip} more tests than main. Let them run, "
                      "or add a line \"Tests skipped: <reason>\" to the text of the pull request.")
    return faults


def changes(base, head):
    out = git("diff", "--no-renames", "--name-status", "-z", base, head).split("\0")
    return [(out[i][0], out[i + 1]) for i in range(0, len(out) - 1, 2)]


def main():
    env = os.environ
    head = env.get("HEAD_SHA") or "HEAD"
    base = git("merge-base", f"origin/{env['BASE_REF']}", head).strip()
    status = changes(base, head)
    body = env.get("PR_BODY") or ""
    author_type = env.get("PR_AUTHOR_TYPE") or ""
    faults = rule_person(base, head, {p for _, p in status}, env["PERSON_ONLY"], env.get("SENDER"),
                         env.get("SENDER_TYPE"), lambda sha: commit_author(env["REPO"], sha))
    faults += rule_database(base, status, lambda p: show(head, p), body, author_type)
    faults += rule_tests(status, lambda p: show(base, p), lambda p: show(head, p), body)
    for f in faults:
        print(f"::error::{f}")
    if faults:
        return 1
    print(f"OK: {len(status)} changed files. Gate files, database changes and tests follow the rules.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
