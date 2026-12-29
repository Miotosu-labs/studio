"""Self-test of .github/actions/pr-rules. Run: python3 -m unittest discover -s factory/tests

Every rule holds at least one example that it refuses and one that it allows.
"""
import importlib.util
import os
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("pr_rules", os.path.join(HERE, "../../.github/actions/pr-rules/pr_rules.py"))
rules = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rules)

GATES = r"^(\.github/|AGENTS\.md$)"
PERSON, AGENT = ("Miotosu", "User"), ("cyrus-agent-app[bot]", "Bot")


class Repo(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.old = os.getcwd()
        os.chdir(self.dir.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "t")
        self.git("config", "user.email", "t@example.com")
        self.authors = {}
        self.commit({"AGENTS.md": "rules\n", "package.json": '{"scripts": {"lint": "eslint"}}', "src/a.ts": "1\n"})
        self.git("checkout", "-q", "-b", "work")

    def tearDown(self):
        os.chdir(self.old)
        self.dir.cleanup()

    def git(self, *args):
        return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, files, by=PERSON):
        for path, text in files.items():
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w") as f:
                f.write(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")
        self.authors[self.git("rev-parse", "HEAD")] = by

    def person(self, sender=PERSON):
        base = self.git("merge-base", "main", "HEAD")
        changed = {p for _, p in rules.changes(base, "HEAD")}
        return rules.rule_person(base, "HEAD", changed, GATES, *sender, lambda sha: self.authors[sha])


class WhoChangedAGateFile(Repo):
    def test_a_person_may(self):
        self.commit({"AGENTS.md": "new\n"})
        self.assertEqual(self.person(), [])

    def test_a_commit_by_an_agent_is_refused_even_when_a_person_pushed_last(self):
        self.commit({"AGENTS.md": "new\n"}, by=AGENT)
        self.commit({"README.md": "x\n"})
        self.assertIn("cyrus-agent-app[bot] changes AGENTS.md", self.person()[0])

    def test_an_unknown_author_is_refused(self):
        self.commit({".github/workflows/ci.yml": "x\n"}, by=(None, None))
        self.assertIn("does not know", self.person()[0])

    def test_a_push_by_an_agent_is_refused(self):
        self.commit({"AGENTS.md": "new\n"})
        self.assertIn("last push came from cyrus-agent-app[bot]", self.person(sender=AGENT)[0])

    def test_the_merge_app_may_update_the_branch(self):
        self.commit({"AGENTS.md": "new\n"})
        self.assertEqual(self.person(sender=("miotosu-merge[bot]", "Bot")), [])

    def test_an_agent_may_change_product_code(self):
        self.commit({"src/a.ts": "2\n"}, by=AGENT)
        self.assertEqual(self.person(sender=AGENT), [])

    def test_a_changed_script_counts_as_a_gate_file_and_a_new_package_does_not(self):
        self.commit({"package.json": '{"scripts": {"lint": "eslint"}, "dependencies": {"next": "1"}}'}, by=AGENT)
        self.assertEqual(self.person(sender=AGENT), [])
        self.commit({"package.json": '{"scripts": {"lint": "true"}}'}, by=AGENT)
        self.assertEqual(len(self.person()), 2)

    def test_a_merge_of_main_brings_no_fault_and_a_change_hidden_in_a_merge_does(self):
        self.commit({"src/b.ts": "1\n"}, by=AGENT)
        self.git("checkout", "-q", "main")
        self.commit({"AGENTS.md": "main\n"})
        self.git("checkout", "-q", "work")
        self.git("merge", "-q", "--no-edit", "main")
        self.authors[self.git("rev-parse", "HEAD")] = AGENT
        self.assertEqual(self.person(sender=AGENT), [])
        with open("AGENTS.md", "w") as f:
            f.write("hidden\n")
        self.git("commit", "-q", "-a", "--amend", "--no-edit")
        self.authors[self.git("rev-parse", "HEAD")] = AGENT
        self.assertIn("changes AGENTS.md", self.person()[0])


class Database(unittest.TestCase):
    FILE = "supabase/migrations/1_x.sql"

    def check(self, sql, status="A", path=FILE, body="", author="Bot"):
        return rules.rule_database("base", [(status, path)], lambda p: sql, body, author)

    def test_a_table_needs_row_level_security(self):
        self.assertIn("public.homes", self.check("create table if not exists homes (id int);")[0])
        self.assertEqual(self.check('create table public.homes (id int);\nalter table "public"."homes" ENABLE row level security;'), [])
        self.assertEqual(self.check("-- Reason without row-level security: the schema private is not reachable\ncreate table private.x (id int);"), [])
        self.assertEqual(self.check("create temporary table homes (id int);"), [])

    def test_switching_it_off_needs_a_reason(self):
        self.assertEqual(len(self.check("alter table homes disable row level security;")), 1)

    def test_a_reason_must_say_something(self):
        self.assertEqual(len(self.check("-- Reason without row-level security: ok\ncreate table x (id int);")), 1)

    def test_a_dropped_policy_needs_a_reason(self):
        self.assertIn("drops a policy", self.check("drop policy if exists p on homes;")[0])
        self.assertEqual(self.check("-- Reason for dropping a policy: the next lines make it stricter\ndrop policy p on homes;"), [])

    def test_access_without_sign_in_needs_a_reason(self):
        for sql in ("grant select on public.homes to anon;", "grant execute on function f() to authenticated, anon;",
                    "GRANT ALL ON homes TO PUBLIC;"):
            self.assertIn("not signed in", self.check(sql)[0], sql)
        self.assertEqual(self.check("grant select on public.homes to authenticated;"), [])
        self.assertEqual(self.check("revoke all on public.homes from anon;"), [])
        self.assertEqual(self.check("-- grant select on homes to anon;"), [])
        self.assertEqual(self.check("-- Reason for access without sign-in: visitors search homes\ngrant select on homes to anon;"), [])

    def test_a_migration_on_main_never_changes(self):
        for status in "MD":
            self.assertIn("already on main", self.check("select 1;", status=status)[0])
        self.assertIn("already on main", self.check("select 1;", status="M", path="migrations/0021_x.sql")[0])
        reason = "Migration changed: it never ran on the live database"
        self.assertEqual(self.check("select 1;", status="M", body=reason, author="User"), [])
        self.assertEqual(len(self.check("select 1;", status="M", body=reason, author="Bot")), 1)

    def test_other_databases_have_no_visitors(self):
        self.assertEqual(self.check("create table x (id int);", path="migrations/0022_x.sql"), [])


class Tests(unittest.TestCase):
    def check(self, before, after, path="src/a.test.ts", body="", status="M"):
        return rules.rule_tests([(status, path)], lambda p: before, lambda p: after, body)

    def test_fewer_tests_need_a_reason(self):
        two, one = 'it("a", f);\nit.each([1])("b", f);\n', 'it("a", f);\n'
        self.assertIn("1 tests fewer", self.check(two, one)[0])
        self.assertEqual(self.check(one, two), [])
        self.assertEqual(self.check(two, one, body="Text\n\nTests removed: the page is gone since THO-1"), [])
        self.assertEqual(len(self.check(two, one, body="Tests removed: ok")), 1)

    def test_a_deleted_file_counts(self):
        self.assertEqual(len(self.check('it("a", f);\n', "", status="D")), 1)

    def test_a_test_that_moves_is_not_lost(self):
        both = [("D", "src/a.test.ts"), ("A", "src/b.test.ts")]
        self.assertEqual(rules.rule_tests(both, lambda p: 'it("a", f);\n', lambda p: 'it("a", f);\n', ""), [])

    def test_a_skipped_test_needs_a_reason(self):
        self.assertEqual(len(self.check('it("a", f);\n', 'it.skip("a", f);\n')), 2)
        self.assertEqual(self.check('test("a", f);\n', 'test("a", () => { test.skip(isMobile, "desktop only"); });\n'), [])
        self.assertEqual(self.check("", "const d = canRun ? describe : describe.skip;\n"), [])

    def test_other_languages(self):
        self.assertEqual(len(self.check("func testA() {}\n@Test func b() {}\n", "func testA() {}\n", path="App/Tests/A.swift")), 1)
        self.assertEqual(len(self.check("func TestA(t *testing.T) {\n", "", path="internal/a_test.go")), 1)
        self.assertEqual(len(self.check("def test_a():\n", "", path="tests/test_a.py")), 1)

    def test_product_code_does_not_count(self):
        self.assertEqual(self.check("func testA() {}\n", "", path="Sources/A.swift"), [])


if __name__ == "__main__":
    unittest.main()
