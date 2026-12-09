import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bin"))
import migrations  # noqa: E402


def plan(system, status="active", retires="[src/kv/**]"):
    lines = ["---", "title: t", f"status: {status}", f"system: {system}"]
    if retires is not None:
        lines.append(f"retires: {retires}")
    return "\n".join(lines + ["---", "", "# Plan", ""])


class Frontmatter(unittest.TestCase):
    def test_inline_and_block_lists(self):
        meta = migrations.frontmatter("---\nsystem: auth\nretires:\n  - src/a/**\n  - 'b.sql'\nstatus: active # now\n---\n")
        self.assertEqual(meta, {"system": "auth", "retires": ["src/a/**", "b.sql"], "status": "active"})
        self.assertEqual(migrations.frontmatter("---\nretires: [a/**, `b`]\n---\n")["retires"], ["a/**", "b"])

    def test_no_frontmatter(self):
        self.assertEqual(migrations.frontmatter("# Title\n"), {})


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        subprocess.run(["git", "init", "-q", self.repo], check=True)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, text="x\n"):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as handle:
            handle.write(text)
        subprocess.run(["git", "-C", self.repo, "add", path], check=True)

    def run_check(self, *args):
        return migrations.main(["x", self.repo, *args])

    def test_one_open_migration_per_system_passes(self):
        self.write("docs/plans/PLAN-a.md", plan("sessions"))
        self.write("docs/plans/PLAN-b.md", plan("billing"))
        self.write("docs/plans/PLAN-roadmap.md", "---\ntitle: r\nstatus: active\n---\n")
        self.assertEqual(self.run_check(), 0)

    def test_two_open_migrations_on_one_system_fail(self):
        self.write("docs/plans/PLAN-a.md", plan("sessions"))
        self.write("docs/plans/PLAN-b.md", plan("sessions", status="proposed"))
        problems = migrations.check(self.repo, "docs/plans")
        self.assertEqual(len(problems), 1)
        self.assertIn("system 'sessions' has 2 open migrations", problems[0])

    def test_a_closed_one_does_not_count_against_the_next(self):
        self.write("docs/plans/PLAN-a.md", plan("sessions", status="done"))
        self.write("docs/plans/PLAN-b.md", plan("sessions"))
        self.assertEqual(self.run_check(), 0)

    def test_open_migration_without_retires_fails(self):
        self.write("docs/plans/PLAN-a.md", plan("sessions", retires=None))
        self.assertIn("needs `retires:`", migrations.check(self.repo, "docs/plans")[0])

    def test_done_with_the_old_way_still_here_fails(self):
        self.write("docs/plans/PLAN-a.md", plan("sessions", status="done"))
        self.write("src/kv/store.ts")
        problems = migrations.check(self.repo, "docs/plans")
        self.assertEqual(len(problems), 1)
        self.assertIn("src/kv/store.ts is still here", problems[0])

    def test_dropped_is_not_held_to_retires(self):
        self.write("docs/plans/PLAN-a.md", plan("sessions", status="dropped"))
        self.write("src/kv/store.ts")
        self.assertEqual(self.run_check(), 0)

    def test_finished_reports_leftovers_then_passes(self):
        self.write("docs/plans/PLAN-a.md", plan("sessions"))
        self.write("src/kv/store.ts")
        self.assertEqual(self.run_check("--finished", "docs/plans/PLAN-a.md"), 1)
        subprocess.run(["git", "-C", self.repo, "rm", "-q", "-f", "src/kv/store.ts"], check=True)
        self.assertEqual(self.run_check("--finished", "docs/plans/PLAN-a.md"), 0)

    def test_other_plans_directory(self):
        self.write("plans/PLAN-a.md", plan("sessions"))
        self.write("plans/PLAN-b.md", plan("sessions"))
        self.assertEqual(self.run_check("--plans", "plans"), 1)


if __name__ == "__main__":
    unittest.main()
