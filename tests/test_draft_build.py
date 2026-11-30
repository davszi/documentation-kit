"""`build --draft` and `lint --draft` read a change before its commit; nothing else does."""
import subprocess
import sys
import unittest

from starter_project import KIT, StarterProject


class DraftBuild(unittest.TestCase):
    def setUp(self):
        self.project = StarterProject(self, prefix="docs-kit-draft-")
        self.project.build()
        subprocess.run(["git", "-C", str(self.project.root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                        "commit", "-qm", "starter"], check=True)
        # A new page with a figure of its own, written and not added to Git.
        self.project.write("docs/topics/fresh/figure.svg",
                           '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><title>Square</title><rect width="10" height="10"/></svg>')
        self.project.write("docs/topics/fresh/index.md",
                           '+++\ntoc = []\ntitle = "Fresh"\npage_only = "a fixture"\n+++\n\n# Fresh\n\n## One chapter\n\n'
                           '<figure id="fig-square"><img src="../topics/fresh/figure.svg" alt="A square.">'
                           '<figcaption><b>Figure 1.</b> A square.</figcaption></figure>\n\n[Figure 1](#fig-square) shows a square.\n')
        self.project.configure(last='\n[[nav]]\nlabel = "Fresh"\nfile = "fresh.html"\ngroup = "guide"\n')

    def docsite(self, *command, env=None):
        """One command on the project as it is: nothing is added to Git first."""
        return subprocess.run([sys.executable, str(KIT / "docsite.py"), *command, "--project", str(self.project.root)],
                              capture_output=True, text=True, env=env or self.project.env)

    def test_a_plain_build_refuses_the_untracked_page_and_names_the_switch(self):
        built = self.docsite("build")
        self.assertNotEqual(built.returncode, 0)
        said = built.stdout + built.stderr
        self.assertIn("must be tracked", said)
        self.assertIn("build with --draft", said)

    def test_a_draft_build_and_lint_read_it(self):
        built = self.docsite("build", "--draft")
        self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        self.assertIn("One chapter", self.project.html("fresh"))
        self.assertIn("DRAFT build:", built.stdout)
        self.assertIn("docs/topics/fresh/index.md", built.stdout)
        strict = self.docsite("lint", "--draft", "--strict")
        self.assertEqual(strict.returncode, 0, strict.stdout + strict.stderr)
        self.assertIn("DRAFT", strict.stdout)
        # Lint without the switch does not accept the draft build as the project's state.
        plain = self.docsite("lint", "--strict")
        self.assertNotEqual(plain.returncode, 0)

    def test_an_ignored_file_stays_out_of_a_draft(self):
        self.project.write(".gitignore", "docs/topics/fresh/figure.svg\n")
        built = self.docsite("build", "--draft")
        self.assertNotEqual(built.returncode, 0)
        self.assertIn("figure.svg", built.stdout + built.stderr)

    def test_check_and_a_plain_build_are_never_a_draft(self):
        self.assertEqual(self.docsite("build", "--draft").returncode, 0)
        leaked = dict(self.project.env, DOCSITE_DRAFT="1")  # left in the shell
        checked = self.docsite("check", env=leaked)
        self.assertNotEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        self.assertIn("must be tracked", checked.stdout + checked.stderr)
        plain = self.docsite("build", env=leaked)
        self.assertNotEqual(plain.returncode, 0)
        self.assertIn("must be tracked", plain.stdout + plain.stderr)

    def test_a_draft_build_is_not_taken_for_the_built_site(self):
        self.project.configure(last='\n[publication]\npages = ["guide.html", "fresh.html"]\n')
        self.assertEqual(self.docsite("build", "--draft").returncode, 0)
        out = self.project.root.parent / (self.project.root.name + "-bundle")
        for env in (None, dict(self.project.env, DOCSITE_DRAFT="1")):  # also with the variable left in the shell
            published = self.docsite("publish", "--out", str(out), "--built", env=env)
            self.assertNotEqual(published.returncode, 0, published.stdout + published.stderr)
            self.assertIn("the built site is a draft", published.stderr)
            self.assertNotIn("Traceback", published.stderr)
            self.assertFalse(out.exists())
        strict = self.docsite("lint", "--strict", "--built")
        self.assertNotEqual(strict.returncode, 0)
        self.assertIn("the built site is a draft", strict.stderr)
        # A draft lint may read the draft build it was told about.
        draft = self.docsite("lint", "--draft", "--strict", "--built")
        self.assertEqual(draft.returncode, 0, draft.stdout + draft.stderr)

    def test_publish_is_never_a_draft(self):
        self.project.configure(last='\n[publication]\npages = ["guide.html", "fresh.html"]\n')
        out = self.project.root.parent / (self.project.root.name + "-bundle")
        published = self.docsite("publish", "--out", str(out), env=dict(self.project.env, DOCSITE_DRAFT="1"))
        self.assertNotEqual(published.returncode, 0, published.stdout + published.stderr)
        self.assertFalse(out.exists())

    def test_a_record_that_is_no_build_record_is_refused(self):
        self.project.configure(last='\n[publication]\npages = ["guide.html"]\n')
        record = self.project.root / ".build/docs/site-build.json"
        out = self.project.root.parent / (self.project.root.name + "-bundle")
        for content in ("{not json", "[]", "{}"):
            record.write_text(content)
            for command in (("lint", "--built"), ("publish", "--out", str(out), "--built")):
                result = self.docsite(*command)
                self.assertNotEqual(result.returncode, 0, (content, command))
                self.assertIn("is not the record of a build", result.stderr, (content, command))
                self.assertNotIn("Traceback", result.stderr, (content, command))


if __name__ == "__main__":
    unittest.main()
