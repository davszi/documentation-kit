"""A tracked file whose name is not UTF-8 never stops `build`, `lint` or `publish`.

Git hands file names over as bytes. Every listing goes through `page_source.git_listed_paths`,
which keeps such a name as the system reads it; a check that needs a name it can print skips it.
"""
import os
import subprocess
import sys
import unittest
from pathlib import Path

from starter_project import KIT, StarterProject

sys.path.insert(0, str(KIT / "tooling"))
import capability_map  # noqa: E402
from page_source import git_listed_paths, shown_name, tracked_paths  # noqa: E402
from record_changes import changed_lines  # noqa: E402


def write_bytes(root: Path, name: bytes, data: bytes) -> None:
    with open(os.fsencode(root) + b"/" + name, "wb") as handle:
        handle.write(data)


class UndecodableNames(unittest.TestCase):
    def setUp(self):
        self.project = StarterProject(self, prefix="docs-kit-names-")
        self.root = self.project.root
        write_bytes(self.root, b"bad\xff.txt", b"text\n")
        write_bytes(self.root, b"docs/record\xfe.md", b"# A record\n\nText.\n")
        self.project.configure(last='\n[publication]\npages = ["guide.html"]\n')

    def test_build_lint_and_publish_run(self):
        self.project.build()
        linted = self.project.run("lint", "--strict")
        self.assertEqual(linted.returncode, 0, linted.stdout + linted.stderr)
        # The Markdown file has no address a link can carry, so it is not listed, and lint says so.
        self.assertIn("docs/record\\xfe.md: the file name is not valid UTF-8", linted.stdout)
        out = self.root.parent / (self.root.name + "-bundle")
        self.addCleanup(subprocess.run, ["rm", "-rf", str(out)])
        published = self.project.run("publish", "--out", str(out))
        self.assertEqual(published.returncode, 0, published.stdout + published.stderr)

    def test_a_finding_in_such_a_file_is_printed(self):
        # Lint finds the stray marker under a name that is a lone surrogate in Python; printing it must not stop lint.
        write_bytes(self.root, b"docs/record\xfe.md", b"# A record\n\n**INVARIANT** stray marker\n")
        self.project.build()
        linted = self.project.run("lint")
        output = linted.stdout + linted.stderr
        self.assertNotIn("UnicodeEncodeError", output)
        self.assertIn("record\\udcfe.md", output)

    def test_a_draft_build_names_an_untracked_one(self):
        self.project.run("build")
        write_bytes(self.root, b"loose\xfd.txt", b"y\n")
        built = subprocess.run([sys.executable, str(KIT / "docsite.py"), "build", "--draft", "--project", str(self.root)],
                               capture_output=True, text=True, env=self.project.env)
        self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        self.assertIn("loose\\xfd.txt", built.stdout)

    def test_the_listings_keep_or_skip_the_name(self):
        self.project.run("build")  # stages the tree
        names = {shown_name(path, self.root) for path in git_listed_paths(self.root)}
        self.assertIn("bad\\xff.txt", names)
        self.assertEqual(git_listed_paths(self.root), tracked_paths(self.root))
        self.assertIn(self.root / os.fsdecode(b"bad\xff.txt"), tracked_paths(self.root))
        self.assertTrue((self.root / os.fsdecode(b"bad\xff.txt")).is_file())
        # The capability map reads module names; a name that is not UTF-8 is none.
        listed = capability_map.tracked_files(self.root)
        self.assertNotIn("bad�.txt", listed)
        self.assertTrue(all(name.isprintable() for name in listed))
        self.assertIn("docs/site/site.toml", listed)

    def test_record_changes_read_a_diff_that_names_one(self):
        self.project.run("build")
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                        "commit", "-qm", "starter"], check=True)
        write_bytes(self.root, b"docs/record\xfe.md", b"# A record\n\nOther text.\n")
        changes = changed_lines(self.root)
        self.assertIn("docs/" + os.fsdecode(b"record\xfe.md"), changes)


if __name__ == "__main__":
    unittest.main()
