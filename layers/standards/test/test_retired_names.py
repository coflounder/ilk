import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bin"))
import retired_names  # noqa: E402

GLOSSARY = """# Example

## Language

**Newer**:
The app platform.
_Avoid_: olden

## Retired names

| Retired | Use instead | Allowed in |
| --- | --- | --- |
| `olden.app` | Newer, at `newer.app` | docs/log/** |
| `acme/olden` | `acme/newer` | |
"""


class ReadRetired(unittest.TestCase):
    def test_reads_rows_and_allowed_globs(self):
        rows = retired_names.read_retired(GLOSSARY)
        self.assertEqual(rows, [
            ("olden.app", "Newer, at `newer.app`", ["docs/log/**"]),
            ("acme/olden", "`acme/newer`", []),
        ])

    def test_ignores_avoid_lines_and_other_sections(self):
        self.assertEqual(retired_names.read_retired("## Language\n| `x` | y | |\n"), [])

    def test_a_row_without_a_replacement_is_an_error(self):
        with self.assertRaises(ValueError):
            retired_names.read_retired("## Retired names\n| Retired | Use instead |\n| --- | --- |\n| `old` | |\n")


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        self.write("GLOSSARY.md", GLOSSARY)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, text):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as handle:
            handle.write(text)
        subprocess.run(["git", "-C", self.repo, "add", path], check=True)

    def test_clean_repo_passes(self):
        self.write("README.md", "Open newer.app.\n")
        self.assertEqual(retired_names.main(["x", self.repo]), 0)

    def test_a_retired_name_fails_with_the_fix(self):
        self.write("AGENTS.md", "intro\n- newer (formerly olden.app)\n")
        self.assertEqual(retired_names.find_hits(self.repo, retired_names.read_retired(GLOSSARY)),
                         [("AGENTS.md", 2, "olden.app", "Newer, at `newer.app`")])
        self.assertEqual(retired_names.main(["x", self.repo]), 1)

    def test_allowed_glob_and_the_glossary_itself_pass(self):
        self.write("docs/log/2026-11-24-renamed.md", "olden.app became newer.app\n")
        self.assertEqual(retired_names.main(["x", self.repo]), 0)

    def test_allowed_glob_covers_only_its_own_row(self):
        self.write("docs/log/2026-11-24-renamed.md", "moved from acme/olden\n")
        self.assertEqual(retired_names.main(["x", self.repo]), 1)

    def test_untracked_files_are_not_checked(self):
        with open(os.path.join(self.repo, "scratch.md"), "w") as handle:
            handle.write("olden.app\n")
        self.assertEqual(retired_names.main(["x", self.repo]), 0)

    def test_no_glossary_passes(self):
        os.remove(os.path.join(self.repo, "GLOSSARY.md"))
        self.assertEqual(retired_names.main(["x", self.repo]), 0)


if __name__ == "__main__":
    unittest.main()
