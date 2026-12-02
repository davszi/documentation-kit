"""`docsite.py check` and the pre-push hook: the steps, their order, and where each stops."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / 'tooling'))

from project_check import declared  # noqa: E402

HOOK = KIT / 'hooks/pre-push'
HAS_CRYPTOGRAPHY = importlib.util.find_spec('cryptography') is not None


def clean_env(**extra):
    drop = {'GITHUB_SHA', 'DOCSITE_PROJECT_ROOT', 'DOCS_PYTHON', 'DOCSITE_GENERAL_PASSWORD', 'DOCSITE_REFERENCE_PASSWORD',
            'DOCSITE_PLAIN_BUNDLE'}
    return {**{name: value for name, value in os.environ.items() if name not in drop}, **extra}


class Declared(unittest.TestCase):
    def test_none_and_valid(self):
        self.assertEqual(declared({}), [])
        self.assertEqual(declared({'checks': [{'name': ' tests ', 'command': ['{python}', '-m', 'unittest']},
                                              {'command': ['node', 'check.cjs']}]}),
                         [('tests', ['{python}', '-m', 'unittest']), ('node check.cjs', ['node', 'check.cjs'])])

    def test_invalid_entries_are_named(self):
        for site, part in (({'checks': 'pytest'}, 'checks must be a list of tables'),
                           ({'checks': [{'command': 'pytest -q'}]}, 'entry 1 needs command as a list'),
                           ({'checks': [{'command': []}]}, 'entry 1 needs command as a list'),
                           ({'checks': [{'command': ['a'], 'shell': True}]}, "entry 1 has the unknown key 'shell'"),
                           ({'checks': [{'command': ['a']}, {'command': ['b'], 'name': 3}]}, 'entry 2 has a name')):
            with self.assertRaisesRegex(ValueError, part, msg=site):
                declared(site)


class Check(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='docs-kit-check-')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.git('init', '-q')
        self.assertEqual(self.docsite('init', self.root).returncode, 0)
        self.config = self.root / 'docs/site/site.toml'
        self.git('add', '-A')

    def git(self, *args):
        subprocess.run(['git', *args], cwd=self.root, check=True, capture_output=True)

    def docsite(self, *args, **env):
        return subprocess.run([sys.executable, str(KIT / 'docsite.py'), *map(str, args)],
                              capture_output=True, text=True, env=clean_env(**env))

    def check(self, **env):
        return self.docsite('check', '--project', self.root, **env)

    def declare(self, text):
        self.config.write_text(self.config.read_text() + text)
        self.git('add', '-A')

    def test_a_starter_project_passes_without_a_built_site(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('check 1/2: build', result.stdout)
        self.assertIn('check 2/2: lint --strict', result.stdout)
        self.assertIn('check passed: 2 step(s)', result.stdout)

    def test_declared_checks_run_in_order_and_stop_at_the_first_failure(self):
        mark = self.root / 'ran.txt'
        self.declare('\n[[checks]]\nname = "first"\ncommand = ["{python}", "-c", "open(\'ran.txt\', \'a\').write(\'1\')"]\n'
                     '\n[[checks]]\nname = "second"\ncommand = ["{python}", "-c", "import sys; sys.exit(7)"]\n'
                     '\n[[checks]]\nname = "third"\ncommand = ["{python}", "-c", "open(\'ran.txt\', \'a\').write(\'3\')"]\n')
        result = self.check()
        self.assertEqual(result.returncode, 7, result.stdout + result.stderr)
        self.assertEqual(mark.read_text(), '1')
        self.assertIn('check 4/5: second', result.stdout)
        self.assertNotIn('check 5/5', result.stdout)
        self.assertIn('check failed at step 4: second', result.stderr)

    def test_a_lint_failure_stops_before_the_declared_checks(self):
        self.declare('\n[[checks]]\nname = "never"\ncommand = ["{python}", "-c", "open(\'ran.txt\', \'w\')"]\n')
        (self.root / 'docs/worklog.md').write_text('# Worklog\n\nSee [the plan](missing.md).\n')
        self.git('add', '-A')
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('check failed at step 2: lint --strict', result.stderr)
        self.assertFalse((self.root / 'ran.txt').exists())

    def test_a_command_that_is_not_installed_is_named(self):
        self.declare('\n[[checks]]\ncommand = ["no-such-program-of-the-kit", "--version"]\n')
        result = self.check()
        self.assertEqual(result.returncode, 127)
        self.assertIn('cannot run no-such-program-of-the-kit', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_wrong_configuration_fails_before_anything_runs(self):
        self.declare('\n[[checks]]\ncommand = "pytest -q"\n')
        result = self.check()
        self.assertEqual(result.returncode, 2)
        self.assertIn('site.toml: [[checks]] entry 1 needs command as a list', result.stderr)
        self.assertNotIn('check 1/', result.stdout)

    def test_a_configured_publication_is_tried_and_leaves_nothing_behind(self):
        self.declare('\n[publication]\npages = ["guide.html"]\n')
        before = sorted(path.name for path in self.root.iterdir())
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('check 3/3: publish, into a temporary folder', result.stdout)
        self.assertEqual(sorted(path.name for path in self.root.iterdir()), sorted({*before, '.build'}))

    def test_a_publication_that_fails_stops_the_check(self):
        self.declare('\n[publication]\npages = ["no-such-page.html"]\n')
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('check failed at step 3: publish', result.stderr)

    @unittest.skipUnless(HAS_CRYPTOGRAPHY, 'cryptography is not installed')
    def test_a_locked_site_is_tried_with_throwaway_passwords(self):
        self.declare('\n[publication]\npages = ["guide.html"]\nlock = true\n')
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('check 3/3: publish, into a temporary folder, with throwaway passwords', result.stdout)
        self.assertIn('check passed: 3 step(s)', result.stdout)
        self.assertNotIn('skipped', result.stdout)

    READ_BUNDLE = ('\n[[checks]]\nname = "read the bundle"\ncommand = ["{python}", "-c", '
                   '"import os, pathlib; b = pathlib.Path(os.environ[\'DOCSITE_PLAIN_BUNDLE\']); '
                   'pathlib.Path(\'seen.txt\').write_text(str(b) + chr(10) + (b / \'guide.html\').read_text())"]\n')

    def seen(self):
        folder, _, page = (self.root / 'seen.txt').read_text().partition('\n')
        return Path(folder), page

    def test_declared_checks_read_the_published_bundle(self):
        self.declare('\n[publication]\npages = ["guide.html"]\n' + self.READ_BUNDLE)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        folder, page = self.seen()
        self.assertIn('<title>', page)
        self.assertFalse(folder.exists())  # removed when the checks end

    @unittest.skipUnless(HAS_CRYPTOGRAPHY, 'cryptography is not installed')
    def test_declared_checks_read_plain_pages_of_a_locked_site(self):
        self.declare('\n[publication]\npages = ["guide.html"]\nlock = true\n' + self.READ_BUNDLE)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        page = self.seen()[1]
        self.assertNotIn('Locked page', page)
        self.assertNotIn('page-lock-data', page)
        self.assertIn('class="sidebar', page)

    NO_BUNDLE = ('\n[[checks]]\ncommand = ["{python}", "-c", '
                 '"import os, sys; sys.exit(\'DOCSITE_PLAIN_BUNDLE\' in os.environ)"]\n')

    def test_without_a_publication_no_bundle_is_named(self):
        self.declare(self.NO_BUNDLE)
        self.assertEqual(self.check().returncode, 0)
        # Not even one the caller's environment holds: a check must not read stale pages.
        self.assertEqual(self.check(DOCSITE_PLAIN_BUNDLE=str(self.root)).returncode, 0)

    def test_a_skipped_trial_publish_names_no_bundle(self):
        self.declare('\n[publication]\npages = ["guide.html"]\nlock = true\n' + self.NO_BUNDLE)
        hide = self.root / 'hide'
        (hide / 'cryptography').mkdir(parents=True)
        (hide / 'cryptography/__init__.py').write_text('raise ImportError("hidden")\n')
        blocker = self.root / 'sitecustomize.py'
        blocker.write_text('import importlib.util as u\n_find = u.find_spec\n'
                           'u.find_spec = lambda name, *a, **k: None if name == "cryptography" else _find(name, *a, **k)\n')
        result = self.check(DOCSITE_PLAIN_BUNDLE=str(self.root), PYTHONPATH=str(self.root))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('skipped', result.stdout)

    @unittest.skipUnless(HAS_CRYPTOGRAPHY, 'cryptography is not installed')
    def test_the_passwords_reach_the_trial_publish_and_no_check(self):
        self.declare('\n[publication]\npages = ["guide.html"]\nlock = true\n'
                     '\n[[checks]]\ncommand = ["{python}", "-c", "import os, sys; '
                     'sys.exit(any(name.startswith(\'DOCSITE_\') and name.endswith(\'_PASSWORD\') for name in os.environ))"]\n')
        result = self.check(DOCSITE_GENERAL_PASSWORD='general-test-value', DOCSITE_REFERENCE_PASSWORD='reference-test-value')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('with throwaway passwords', result.stdout)  # the caller's own were used

    @unittest.skipUnless(HAS_CRYPTOGRAPHY, 'cryptography is not installed')
    def test_a_locked_site_that_cannot_publish_stops_the_check(self):
        self.declare('\n[publication]\npages = ["guide.html"]\nlock = true\nassets_manifest = "docs/missing.json"\n')
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('check failed at step 3: publish', result.stderr)

    def stale(self):
        """Build the starter, then change a source, so that the built site no longer matches."""
        self.assertEqual(self.docsite('build', '--project', self.root).returncode, 0)
        page = self.root / 'docs/topics/guide/index.md'
        page.write_text(page.read_text() + '\nA sentence the built site does not hold yet.\n')
        self.git('add', '-A')

    def test_the_check_renders_the_site_once(self):
        import project_check
        from unittest.mock import patch
        self.declare('\n[publication]\npages = ["guide.html"]\n')
        with patch('project_check.subprocess.run') as ran, patch('builtins.print'):
            ran.return_value.returncode = 0
            self.assertEqual(project_check.run(self.root, KIT, clean_env()), 0)
        build, lint, publish = (call.args[0][2:] for call in ran.call_args_list)
        self.assertEqual(build[0], 'build')
        self.assertNotIn('--check', build)
        self.assertIn('--notes', build)
        self.assertEqual((lint[0], '--strict' in lint, '--built' in lint), ('lint', True, True))
        self.assertEqual((publish[0], '--built' in publish), ('publish', True))

    def test_lint_alone_still_proves_the_site_current_and_built_skips_that(self):
        self.stale()
        alone = self.docsite('lint', '--project', self.root)
        self.assertNotEqual(alone.returncode, 0)
        self.assertIn('is stale', alone.stderr)
        told = self.docsite('lint', '--project', self.root, '--built')
        self.assertNotIn('is stale', told.stdout + told.stderr)

    def test_lint_built_needs_a_built_site(self):
        result = self.docsite('lint', '--project', self.root, '--built')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('--built was given and there is no built site', result.stderr)

    def test_publish_built_exports_the_build_as_it_is(self):
        self.declare('\n[publication]\npages = ["guide.html"]\n')
        self.stale()
        as_built, rebuilt = self.root.parent / (self.root.name + '-as-built'), self.root.parent / (self.root.name + '-rebuilt')
        import shutil
        self.addCleanup(shutil.rmtree, as_built, True)
        self.addCleanup(shutil.rmtree, rebuilt, True)
        result = self.docsite('publish', '--project', self.root, '--out', as_built, '--built')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('does not hold yet', (as_built / 'guide.html').read_text())
        result = self.docsite('publish', '--project', self.root, '--out', rebuilt)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('does not hold yet', (rebuilt / 'guide.html').read_text())

    def test_publish_built_needs_a_built_site(self):
        self.declare('\n[publication]\npages = ["guide.html"]\n')
        result = self.docsite('publish', '--project', self.root, '--out', self.root.parent / (self.root.name + '-none'),
                              '--built')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('--built was given and there is no built site', result.stderr)
        self.assertNotIn('Traceback', result.stderr)


class Hook(unittest.TestCase):
    """The hook finds an interpreter and hands over to `docsite.py check`; a stub stands in for the kit."""

    ZERO = '0' * 40

    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='docs-kit hook-')  # a space in the path
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.git('init', '-q')
        (self.root / '.docs-kit').mkdir()
        (self.root / '.docs-kit/docsite.py').write_text('import sys\nprint("ARGS", *sys.argv[1:])\nsys.exit(5)\n')
        (self.root / '.gitignore').write_text('.build/\n')
        self.git('add', '-A')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.com', 'commit', '-q', '-m', 'Start')
        self.head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=self.root, capture_output=True, text=True).stdout.strip()

    def git(self, *args):
        subprocess.run(['git', *args], cwd=self.root, check=True, capture_output=True)

    def push(self, lines=None, **env):
        lines = [f'refs/heads/main {self.head} refs/heads/main {self.ZERO}'] if lines is None else lines
        return subprocess.run(['sh', str(HOOK)], cwd=self.root, capture_output=True, text=True,
                              input=''.join(line + '\n' for line in lines), env=clean_env(**env))

    def test_it_is_executable_and_runs_the_check_with_the_named_interpreter(self):
        self.assertTrue(os.access(HOOK, os.X_OK))
        result = self.push(DOCS_PYTHON=sys.executable)
        self.assertEqual(result.returncode, 5, result.stderr)
        self.assertEqual(result.stdout.strip(), f'ARGS check --project {self.root}')
        self.assertEqual(result.stderr, '')

    def test_it_uses_the_projects_environment(self):
        env_bin = self.root / '.build/docs-env/bin'
        env_bin.mkdir(parents=True)
        (env_bin / 'python').symlink_to(sys.executable)
        result = self.push()
        self.assertEqual(result.returncode, 5, result.stderr)
        self.assertIn('ARGS check --project', result.stdout)

    def test_it_stops_without_an_interpreter(self):
        result = self.push()
        self.assertEqual(result.returncode, 1)
        self.assertIn('no documentation interpreter', result.stderr)
        self.assertEqual(result.stdout, '')

    def test_it_stops_when_the_checkout_has_no_kit(self):
        (self.root / '.docs-kit/docsite.py').unlink()
        result = self.push(DOCS_PYTHON=sys.executable, DOCS_GATE_ALLOW_CHANGES='1')
        self.assertEqual(result.returncode, 1)
        self.assertIn('this checkout has no .docs-kit', result.stderr)
        self.assertIn('git submodule update --init .docs-kit', result.stderr)

    def test_it_stops_while_tracked_files_have_uncommitted_changes(self):
        (self.root / '.docs-kit/docsite.py').write_text('import sys\nprint("ARGS", *sys.argv[1:])\n')
        result = self.push(DOCS_PYTHON=sys.executable)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertIn('tracked files have uncommitted changes', result.stderr)
        self.assertIn('.docs-kit/docsite.py', result.stderr)
        allowed = self.push(DOCS_PYTHON=sys.executable, DOCS_GATE_ALLOW_CHANGES='1')
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertIn('ARGS check --project', allowed.stdout)

    def test_an_untracked_file_does_not_stop_it(self):
        (self.root / 'scratch.txt').write_text('notes\n')
        result = self.push(DOCS_PYTHON=sys.executable)
        self.assertEqual(result.returncode, 5, result.stderr)

    def test_a_push_that_only_deletes_runs_no_check(self):
        result = self.push([f'(delete) {self.ZERO} refs/heads/old 1234567890123456789012345678901234567890'],
                           DOCS_PYTHON='/nonexistent/python')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
        self.assertEqual(self.push([], DOCS_PYTHON='/nonexistent/python').returncode, 0)

    def test_it_says_when_a_pushed_commit_is_not_the_checked_out_one(self):
        other = 'a' * 40
        result = self.push([f'refs/heads/other {other} refs/heads/other {self.ZERO}'], DOCS_PYTHON=sys.executable)
        self.assertEqual(result.returncode, 5)
        self.assertIn('a pushed commit is not the checked-out one', result.stderr)

    SHOW = ('import os\nfor name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX"):\n'
            '    print(name, os.environ.get(name))\nprint("CONFIG", "GIT_CONFIG_PARAMETERS" in os.environ)\n')

    def test_the_check_does_not_get_the_variables_that_name_the_repository(self):
        # Git sets GIT_DIR for a hook in a linked worktree; a caller may have set the others.
        (self.root / '.docs-kit/docsite.py').write_text(self.SHOW)
        result = self.push(DOCS_PYTHON=sys.executable, DOCS_GATE_ALLOW_CHANGES='1', GIT_DIR=str(self.root / '.git'),
                           GIT_WORK_TREE=str(self.root), GIT_INDEX_FILE=str(self.root / '.git/other-index'),
                           GIT_COMMON_DIR=str(self.root / '.git'), GIT_PREFIX='', GIT_CONFIG_PARAMETERS="'core.quotepath=off'")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.split('\n')[:5], [f'{name} None' for name in (
            'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR', 'GIT_PREFIX')])
        self.assertIn('CONFIG True', result.stdout)  # options given with `git -c` stay

    def test_the_variables_stay_when_the_folder_alone_does_not_lead_to_the_repository(self):
        # A repository kept apart from its files, as `git --git-dir=<a> --work-tree=<b> push` names it.
        (self.root / '.docs-kit/docsite.py').write_text(self.SHOW)
        apart = self.root.parent / (self.root.name + '-git')
        self.addCleanup(shutil.rmtree, apart, True)
        (self.root / '.git').rename(apart)
        result = self.push(DOCS_PYTHON=sys.executable, DOCS_GATE_ALLOW_CHANGES='1', GIT_DIR=str(apart),
                           GIT_WORK_TREE=str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.split('\n')[:2], [f'GIT_DIR {apart}', f'GIT_WORK_TREE {self.root}'])


class Gate(unittest.TestCase):
    """A real push through the hook, with the kit as the project's submodule `.docs-kit`.

    The submodule holds the kit as it is in this working tree, so the hook and the tooling under test run.
    """

    @classmethod
    def setUpClass(cls):
        base = Path(cls.enterClassContext(tempfile.TemporaryDirectory(prefix='docs-kit-gate-'))).resolve()
        source, cls.project = base / 'kit-source', base / 'project'
        listed = subprocess.run(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'],
                                cwd=KIT, capture_output=True, check=True).stdout
        for name in filter(None, listed.split(b'\0')):
            name = os.fsdecode(name)
            if (KIT / name).is_file():  # a deleted file is still listed
                (source / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(KIT / name, source / name, follow_symlinks=False)
        cls.git(base, 'init', '-q', str(source))
        cls.git(source, 'add', '-A')
        cls.git(source, 'commit', '-q', '-m', 'The kit under test')
        cls.git(base, 'clone', '-q', '--bare', str(source), str(base / 'kit.git'))
        cls.git(base, 'init', '-q', '--bare', str(base / 'project.git'))
        cls.git(base, 'init', '-q', str(cls.project))
        subprocess.run([sys.executable, str(KIT / 'docsite.py'), 'init', str(cls.project)],
                       check=True, capture_output=True, env=clean_env())
        cls.git(cls.project, 'submodule', '-q', 'add', str(base / 'kit.git'), '.docs-kit')
        cls.git(cls.project, 'add', '-A')
        cls.git(cls.project, 'commit', '-q', '-m', 'Start the project')
        cls.git(cls.project, 'remote', 'add', 'origin', str(base / 'project.git'))
        cls.git(cls.project, 'config', 'core.hooksPath', str(cls.project / '.docs-kit/hooks'))

    @staticmethod
    def git(cwd, *args, check=True):
        done = subprocess.run(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                               '-c', 'init.defaultBranch=main', '-c', 'protocol.file.allow=always', *args],
                              cwd=cwd, capture_output=True, text=True, env=clean_env(DOCS_PYTHON=sys.executable))
        if check and done.returncode:
            raise AssertionError(f'git {" ".join(args)}: {done.stdout}{done.stderr}')
        return done

    def linked(self, name):
        """A linked worktree on a branch of its own, with `.docs-kit` initialized."""
        tree = self.project.parent / name
        self.git(self.project, 'worktree', 'add', '-q', '-b', name, str(tree))
        self.git(tree, 'submodule', '-q', 'update', '--init', '.docs-kit')
        return tree

    def pushed(self, branch):
        return self.git(self.project.parent / 'project.git', 'rev-parse', '--verify', '--quiet', branch, check=False).stdout

    def test_a_push_from_the_main_checkout_passes(self):
        done = self.git(self.project, 'push', 'origin', 'HEAD:refs/heads/from-main', check=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('check passed: 2 step(s)', done.stdout + done.stderr)
        self.assertTrue(self.pushed('from-main'))

    def test_a_push_from_a_linked_worktree_passes(self):
        tree = self.linked('linked')
        done = self.git(tree, 'push', 'origin', 'linked', check=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('check passed: 2 step(s)', done.stdout + done.stderr)
        self.assertTrue(self.pushed('linked'))

    def test_a_linked_worktree_whose_kit_pin_is_not_published_is_refused(self):
        tree = self.linked('unpublished')
        (tree / '.docs-kit/VERSION').write_text('0.0.0\n')
        self.git(tree / '.docs-kit', 'commit', '-q', '-am', 'A kit commit made inside the project')
        pin = self.git(tree / '.docs-kit', 'rev-parse', 'HEAD').stdout.strip()
        self.git(tree, 'commit', '-q', '-am', 'Pin it')
        done = self.git(tree, 'push', 'origin', 'unpublished', check=False)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn(f'kit pin {pin[:12]} in .docs-kit is on no remote branch', done.stdout + done.stderr)
        self.assertFalse(self.pushed('unpublished'))


if __name__ == '__main__':
    unittest.main()
