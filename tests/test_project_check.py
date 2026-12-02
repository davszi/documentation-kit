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
    STUB = 'import sys\nprint("ARGS", *sys.argv[1:])\nsys.exit(5)\n'

    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='docs-kit hook-')  # a space in the path
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.git('init', '-q')
        (self.root / '.docs-kit/hooks').mkdir(parents=True)
        self.hook = self.root / '.docs-kit/hooks/pre-push'  # the kit a hook belongs to makes the copies
        shutil.copy2(HOOK, self.hook)
        (self.root / '.docs-kit/docsite.py').write_text(self.STUB)
        (self.root / '.gitignore').write_text('.build/\n')
        self.git('add', '-A')
        self.commit('Start')
        self.head = self.revision('HEAD')

    def git(self, *args):
        subprocess.run(['git', *args], cwd=self.root, check=True, capture_output=True)

    def commit(self, message):
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.com', 'commit', '-q', '-m', message)

    def revision(self, name):
        return subprocess.run(['git', 'rev-parse', name], cwd=self.root, capture_output=True, text=True).stdout.strip()

    def push(self, lines=None, **env):
        lines = [f'refs/heads/main {self.head} refs/heads/main {self.ZERO}'] if lines is None else lines
        return subprocess.run(['sh', str(self.hook)], cwd=self.root, capture_output=True, text=True,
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

    def test_it_stops_when_no_checkout_has_a_kit(self):
        self.git('rm', '-q', '.docs-kit/docsite.py')
        self.commit('Without the kit')
        self.head = self.revision('HEAD')
        result = self.push(DOCS_PYTHON=sys.executable)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertIn('no .docs-kit in this checkout or in the main one', result.stderr)
        self.assertIn('git submodule update --init .docs-kit', result.stderr)

    def test_uncommitted_changes_send_the_commit_to_a_temporary_copy(self):
        (self.root / '.gitignore').write_text('.build/\nscratch/\n')
        for stage in (False, True):
            if stage:
                self.git('add', '-A')
            result = self.push(DOCS_PYTHON=sys.executable)
            self.assertEqual(result.returncode, 5, result.stderr)
            self.assertEqual(result.stdout.strip(), f'ARGS check --project {self.root} --commit {self.head}')
            self.assertIn(f'checking {self.head} in a temporary copy, because the checkout has uncommitted changes or '
                          'untracked files', result.stderr)

    def test_an_untracked_file_sends_the_commit_to_a_copy_and_an_ignored_one_does_not(self):
        (self.root / '.build').mkdir()
        (self.root / '.build/output.txt').write_text('ignored\n')
        result = self.push(DOCS_PYTHON=sys.executable)
        self.assertEqual(result.stdout.strip(), f'ARGS check --project {self.root}')
        (self.root / 'scratch.txt').write_text('a check may read this\n')
        result = self.push(DOCS_PYTHON=sys.executable)
        self.assertEqual(result.returncode, 5, result.stderr)
        self.assertEqual(result.stdout.strip(), f'ARGS check --project {self.root} --commit {self.head}')

    def test_a_checkout_that_changes_during_the_check_is_checked_again_in_a_copy(self):
        # The stub stands for another session: while the checks run, a file appears in the checkout.
        (self.root / '.docs-kit/docsite.py').write_text(
            'import pathlib, sys\nprint("ARGS", *sys.argv[1:])\n'
            'if "--commit" not in sys.argv:\n    pathlib.Path("appeared.txt").write_text("new")\n')
        self.git('add', '-A')
        self.commit('A check during which the checkout changes')
        self.head = self.revision('HEAD')
        result = self.push(DOCS_PYTHON=sys.executable)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [f'ARGS check --project {self.root}',
                                                      f'ARGS check --project {self.root} --commit {self.head}'])
        self.assertIn('because the checkout changed while it was checked', result.stderr)

    def test_a_push_that_only_deletes_runs_no_check(self):
        result = self.push([f'(delete) {self.ZERO} refs/heads/old 1234567890123456789012345678901234567890'],
                           DOCS_PYTHON='/nonexistent/python')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
        self.assertEqual(self.push([], DOCS_PYTHON='/nonexistent/python').returncode, 0)

    def other_commit(self):
        """A commit on top of the checked-out one that no checkout holds."""
        made = subprocess.run(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.com', 'commit-tree',
                               'HEAD^{tree}', '-p', 'HEAD', '-m', 'Another'], cwd=self.root, capture_output=True, text=True)
        return made.stdout.strip()

    def test_a_commit_that_is_not_checked_out_goes_to_a_temporary_copy(self):
        other = self.other_commit()
        result = self.push([f'refs/heads/other {other} refs/heads/other {self.ZERO}'], DOCS_PYTHON=sys.executable)
        self.assertEqual(result.returncode, 5)
        self.assertEqual(result.stdout.strip(), f'ARGS check --project {self.root} --commit {other}')
        self.assertIn(f'checking {other} in a temporary copy, because it is not the checked-out commit', result.stderr)

    def test_each_pushed_commit_is_checked_once_and_a_tag_as_its_commit(self):
        (self.root / '.docs-kit/docsite.py').write_text('import sys\nprint("ARGS", *sys.argv[1:])\n')
        self.git('add', '-A')
        self.commit('A check that passes')
        self.head, other = self.revision('HEAD'), self.other_commit()
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.com', 'tag', '-a', '-m', 'A tag', 'v1', other)
        tag = self.revision('v1')
        self.assertNotEqual(tag, other)  # an annotated tag is an object of its own
        self.git('tag', 'tree', self.revision('HEAD^{tree}'))  # a tag of something that is no commit
        result = self.push([f'refs/heads/main {self.head} refs/heads/main {self.ZERO}',
                            f'refs/heads/copy {self.head} refs/heads/copy {self.ZERO}',
                            f'refs/tags/v1 {tag} refs/tags/v1 {self.ZERO}',
                            f'refs/heads/other {other} refs/heads/other {self.ZERO}',
                            f'refs/tags/tree {self.revision("tree")} refs/tags/tree {self.ZERO}'],
                           DOCS_PYTHON=sys.executable)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [f'ARGS check --project {self.root}',
                                                      f'ARGS check --project {self.root} --commit {other}'])

    def test_the_first_failing_commit_stops_the_push(self):
        other = self.other_commit()
        result = self.push([f'refs/heads/other {other} refs/heads/other {self.ZERO}',
                            f'refs/heads/main {self.head} refs/heads/main {self.ZERO}'], DOCS_PYTHON=sys.executable)
        self.assertEqual(result.returncode, 5)
        self.assertEqual(len(result.stdout.splitlines()), 1)

    SHOW = ('import os\nfor name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX"):\n'
            '    print(name, os.environ.get(name))\nprint("CONFIG", "GIT_CONFIG_PARAMETERS" in os.environ)\n')

    def test_the_check_does_not_get_the_variables_that_name_the_repository(self):
        # Git sets GIT_DIR for a hook in a linked worktree; a caller may have set the others.
        (self.root / '.docs-kit/docsite.py').write_text(self.SHOW)
        result = self.push(DOCS_PYTHON=sys.executable, GIT_DIR=str(self.root / '.git'),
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
        result = self.push(DOCS_PYTHON=sys.executable, GIT_DIR=str(apart),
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

    def copies(self):
        """What a check in a temporary copy may leave behind: folders, and worktrees of the project and of the kit."""
        folder = self.project / '.build/docs-gate'
        left = sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []
        trees = [line for repository in (self.project, self.project / '.docs-kit')
                 for line in self.git(repository, 'worktree', 'list').stdout.splitlines() if 'docs-gate' in line]
        return left + trees

    DEAD_LINK = '# Worklog\n\nSee [the plan](missing.md).\n'  # strict lint fails on it

    def test_a_push_from_the_main_checkout_passes(self):
        done = self.git(self.project, 'push', 'origin', 'HEAD:refs/heads/from-main', check=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('check passed: 2 step(s)', done.stdout + done.stderr)
        self.assertNotIn('temporary copy', done.stdout + done.stderr)  # clean and checked out: checked in place
        self.assertTrue(self.pushed('from-main'))

    def test_a_push_from_a_linked_worktree_passes(self):
        tree = self.linked('linked')
        done = self.git(tree, 'push', 'origin', 'linked', check=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('check passed: 2 step(s)', done.stdout + done.stderr)
        self.assertNotIn('temporary copy', done.stdout + done.stderr)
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

    def test_a_clean_commit_passes_while_the_checkout_holds_a_change_that_fails_the_checks(self):
        tree = self.linked('shared')
        (tree / 'docs/worklog.md').write_text(self.DEAD_LINK)  # another session's work, not committed
        here = subprocess.run([sys.executable, str(KIT / 'docsite.py'), 'check', '--project', str(tree)],
                              capture_output=True, text=True, env=clean_env())
        self.assertIn('check failed at step 2: lint --strict', here.stderr)  # the checked-out files do fail
        for staged in (False, True):
            if staged:
                self.git(tree, 'add', 'docs/worklog.md')
            done = self.git(tree, 'push', 'origin', f'shared:refs/heads/shared-{staged}', check=False)
            said = done.stdout + done.stderr
            self.assertEqual(done.returncode, 0, said)
            self.assertIn('in a temporary copy, because the checkout has uncommitted changes or untracked files', said)
            self.assertIn('check passed: 2 step(s)', said)
            self.assertIn('the temporary copy is removed', said)
            self.assertTrue(self.pushed(f'shared-{staged}'))
            self.assertEqual(self.copies(), [])
            self.assertEqual((tree / 'docs/worklog.md').read_text(), self.DEAD_LINK)  # the change is untouched
        self.assertEqual(self.git(tree, 'status', '--porcelain').stdout, 'M  docs/worklog.md\n')

    def test_a_clean_commit_passes_while_the_checkout_holds_an_untracked_page_that_fails(self):
        tree = self.linked('new-page')
        (tree / 'docs/new.md').write_text('# New\n\nSee [the plan](missing.md).\n')  # not tracked yet
        here = subprocess.run([sys.executable, str(KIT / 'docsite.py'), 'check', '--project', str(tree)],
                              capture_output=True, text=True, env=clean_env())
        self.assertNotEqual(here.returncode, 0, here.stdout)  # checked as it is, the checkout fails
        done = self.git(tree, 'push', 'origin', 'new-page', check=False)
        said = done.stdout + done.stderr
        self.assertEqual(done.returncode, 0, said)
        self.assertIn('in a temporary copy, because the checkout has uncommitted changes or untracked files', said)
        self.assertTrue(self.pushed('new-page'))
        self.assertTrue((tree / 'docs/new.md').is_file())
        self.assertEqual(self.copies(), [])

    def test_an_untracked_file_cannot_make_a_failing_commit_pass(self):
        tree = self.linked('rescued')
        (tree / 'docs/worklog.md').write_text(self.DEAD_LINK)
        self.git(tree, 'commit', '-q', '-am', 'A dead link')
        (tree / 'docs/missing.md').write_text('# The plan\n')  # the link's target, in the checkout only
        here = subprocess.run([sys.executable, str(KIT / 'docsite.py'), 'check', '--project', str(tree)],
                              capture_output=True, text=True, env=clean_env())
        self.assertEqual(here.returncode, 0, here.stdout + here.stderr)  # checked as it is, the checkout passes
        done = self.git(tree, 'push', 'origin', 'rescued', check=False)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('check failed at step 2: lint --strict', done.stdout + done.stderr)
        self.assertFalse(self.pushed('rescued'))
        self.assertEqual(self.copies(), [])

    def test_a_commit_that_fails_the_checks_is_refused_from_any_checkout(self):
        tree = self.linked('failing')
        (tree / 'docs/worklog.md').write_text(self.DEAD_LINK)
        self.git(tree, 'commit', '-q', '-am', 'A dead link')
        # From its own clean checkout, checked in place.
        done = self.git(tree, 'push', 'origin', 'failing', check=False)
        self.assertNotEqual(done.returncode, 0)
        self.assertNotIn('temporary copy', done.stdout + done.stderr)
        self.assertIn('check failed at step 2: lint --strict', done.stderr)
        # From the main checkout, which is clean, passes its own checks and holds another commit.
        done = self.git(self.project, 'push', 'origin', 'failing', check=False)
        said = done.stdout + done.stderr
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('in a temporary copy, because it is not the checked-out commit', said)
        self.assertIn('check failed at step 2: lint --strict', said)
        self.assertIn('the temporary copy is removed', said)
        # From its own checkout once that holds a correction that is not committed.
        (tree / 'docs/worklog.md').write_text('# Worklog\n')
        done = self.git(tree, 'push', 'origin', 'failing', check=False)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('check failed at step 2: lint --strict', done.stdout + done.stderr)
        self.assertFalse(self.pushed('failing'))
        self.assertEqual(self.copies(), [])

    def test_a_worktree_without_a_kit_is_checked_with_the_main_checkouts(self):
        tree = self.project.parent / 'bare-tree'
        self.git(self.project, 'worktree', 'add', '-q', '-b', 'bare-tree', str(tree))  # .docs-kit is not initialized
        done = self.git(tree, 'push', 'origin', 'bare-tree', check=False)
        said = done.stdout + done.stderr
        self.assertEqual(done.returncode, 0, said)
        self.assertIn('in a temporary copy, because this checkout has no .docs-kit', said)
        self.assertIn(f'from {self.project / ".docs-kit"}', said)
        self.assertTrue(self.pushed('bare-tree'))
        self.assertEqual(self.copies(), [])

    def commit_check(self, tree, **env):
        return subprocess.run([sys.executable, str(KIT / 'docsite.py'), 'check', '--project', str(tree), '--commit', 'HEAD'],
                              capture_output=True, text=True, env=clean_env(**env))

    def test_paths_that_git_ignores_are_linked_when_the_project_names_them(self):
        tree = self.linked('local')
        config = tree / 'docs/site/site.toml'
        read = ('\n[[checks]]\nname = "read a local file"\n'
                'command = ["{python}", "-c", "print(open(\\".build/local/token\\").read())"]\n')
        config.write_text(config.read_text() + read)
        self.git(tree, 'commit', '-q', '-am', 'A check that reads a file Git ignores')
        (tree / '.build/local').mkdir(parents=True)
        (tree / '.build/local/token').write_text('a local value\n')
        without = self.commit_check(tree)
        self.assertEqual(without.returncode, 1, without.stdout + without.stderr)
        self.assertIn('check failed at step 3: read a local file', without.stderr)
        self.assertIn('ignored by Git and not in the copy: .build/', without.stdout)
        config.write_text(config.read_text().replace(  # above the first table, below the lines the guide quotes
            'tooling_roots = []', 'tooling_roots = []\ncheck_local_paths = [".build/local", ".build/absent", "docs"]'))
        self.git(tree, 'commit', '-q', '-am', 'Name the local path')
        named = self.commit_check(tree)
        self.assertEqual(named.returncode, 0, named.stdout + named.stderr)
        self.assertIn(f'.build/local: linked from {tree / ".build/local"}', named.stdout)
        self.assertIn('.build/absent: not found in', named.stdout)
        self.assertIn('docs: the commit holds it, so nothing is linked', named.stdout)
        self.assertIn('a local value', named.stdout)
        self.assertEqual((tree / '.build/local/token').read_text(), 'a local value\n')  # removing the copy kept it
        self.assertEqual(self.copies(), [])
        # The main checkout supplies the path when the checkout that pushes has none.
        shutil.move(tree / '.build/local', self.project / '.build/local')
        self.addCleanup(shutil.rmtree, self.project / '.build/local', True)
        named = self.commit_check(tree)
        self.assertEqual(named.returncode, 0, named.stdout + named.stderr)
        self.assertIn(f'.build/local: linked from {self.project / ".build/local"}', named.stdout)

    def test_a_wrong_setting_and_a_wrong_revision_are_named(self):
        tree = self.linked('wrong')
        config = tree / 'docs/site/site.toml'
        for value in ('"../outside"', '"/etc"', '".git/config"', '".docs-kit/theme"', '"a//b"', '7',
                      '".build"', '".build/docs/html"', '".build/docs-gate"'):
            config.write_text(f'check_local_paths = [{value}]\n' + config.read_text())
            self.git(tree, 'commit', '-q', '-am', 'A wrong setting')
            done = self.commit_check(tree)
            self.assertEqual(done.returncode, 2, value)
            self.assertIn('site.toml: check_local_paths', done.stderr)
            self.git(tree, 'reset', '-q', '--hard', 'HEAD~1')
        for revision in ('no-such-branch', '--help', 'HEAD^{tree}'):
            done = subprocess.run([sys.executable, str(KIT / 'docsite.py'), 'check', '--project', str(tree),
                                   f'--commit={revision}'], capture_output=True, text=True, env=clean_env())
            self.assertEqual(done.returncode, 2, revision)
            self.assertIn('names no commit', done.stderr)
        self.assertEqual(self.copies(), [])

    def test_a_kit_commit_that_is_not_local_is_named(self):
        tree = self.linked('elsewhere')
        absent = 'ab' * 20
        self.git(tree, 'update-index', '--cacheinfo', f'160000,{absent},.docs-kit')
        self.git(tree, 'commit', '-q', '-m', 'Pin a kit commit nobody here has')
        done = self.commit_check(tree)
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn(f'the commit pins the kit {absent[:12]}, which no local .docs-kit holds', done.stderr)
        self.assertIn('git -C .docs-kit fetch', done.stderr)
        self.assertEqual(self.copies(), [])

    def test_an_interrupted_check_ends_its_processes_and_removes_the_copy(self):
        import signal
        import time
        tree = self.linked('slow')
        config = tree / 'docs/site/site.toml'
        started, survived = tree.parent / 'slow-started', tree.parent / 'slow-survived'
        # The check ignores the first request to end, as a process in the middle of its work may.
        config.write_text(config.read_text() + '\n[[checks]]\nname = "slow"\ncommand = ["{python}", "-c", '
                          '"import pathlib, signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); '
                          f'pathlib.Path({str(started)!r}).write_text(str(pathlib.Path.cwd())); '
                          f'time.sleep(9); pathlib.Path({str(survived)!r}).write_text(str())"]\n')
        self.git(tree, 'commit', '-q', '-am', 'A slow check')
        # One signal; a second one while the processes are being ended; nobody left to read what the run says.
        for signals, deaf in (((signal.SIGINT,), False), ((signal.SIGTERM, signal.SIGTERM), False),
                              ((signal.SIGHUP,), True)):
            started.unlink(missing_ok=True)
            run = subprocess.Popen([sys.executable, str(KIT / 'docsite.py'), 'check', '--project', str(tree), '--commit',
                                    'HEAD'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=clean_env())
            for _ in range(600):
                if started.is_file() or run.poll() is not None:
                    break
                time.sleep(0.05)
            self.assertTrue(started.is_file(), 'the slow check did not start')
            copy = Path(started.read_text())
            self.assertTrue(copy.is_dir())
            if deaf:
                run.stdout.close()
                run.stderr.close()
            for number in signals:
                run.send_signal(number)
                time.sleep(1)
            if deaf:
                self.assertNotEqual(run.wait(timeout=30), 0)
            else:
                out, err = run.communicate(timeout=30)
                self.assertEqual(run.returncode, 130, out + err)
                self.assertIn('the temporary copy is removed', out)
                self.assertIn('check: interrupted', err)
            self.assertFalse(copy.exists())
            self.assertEqual(self.copies(), [])
        time.sleep(9.5)
        self.assertFalse(survived.exists(), 'a process of the interrupted check ran on')

    def test_removing_the_copy_leaves_a_worktree_alone_that_the_commit_links_as_its_kit(self):
        tree = self.linked('linked-kit')
        elsewhere = tree.parent / 'kit-elsewhere'  # a worktree of the kit with work in it, as a kit developer has
        self.git(self.project / '.docs-kit', 'worktree', 'add', '-q', '--detach', str(elsewhere), 'HEAD')
        self.addCleanup(self.git, self.project / '.docs-kit', 'worktree', 'remove', '--force', str(elsewhere), check=False)
        (elsewhere / 'work-in-progress.txt').write_text('not committed\n')
        self.git(tree, 'submodule', '-q', 'deinit', '-f', '.docs-kit')
        self.git(tree, 'rm', '-q', '--cached', '.docs-kit')
        (tree / '.docs-kit').rmdir()
        (tree / '.docs-kit').symlink_to(elsewhere, target_is_directory=True)
        self.git(tree, 'add', '.docs-kit')
        self.git(tree, 'commit', '-q', '-m', 'Track the kit as a link')
        done = self.commit_check(tree)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('kit: the files the commit tracks', done.stdout)
        self.assertIn('the temporary copy is removed', done.stdout)
        self.assertEqual((elsewhere / 'work-in-progress.txt').read_text(), 'not committed\n')
        self.assertIn(str(elsewhere), self.git(self.project / '.docs-kit', 'worktree', 'list').stdout)
        self.assertEqual(self.copies(), [])

    def test_a_process_that_a_check_leaves_running_is_ended_before_the_copy_goes(self):
        import time
        tree = self.linked('background')
        config = tree / 'docs/site/site.toml'
        survived = tree.parent / 'background-survived'
        import json
        later = f'import pathlib, time; time.sleep(3); pathlib.Path({str(survived)!r}).write_text(str())'
        leave = f'import subprocess, sys; subprocess.Popen([sys.executable, "-c", {later!r}])'
        config.write_text(config.read_text() + '\n[[checks]]\nname = "leaves a process"\n'
                          f'command = ["{{python}}", "-c", {json.dumps(leave)}]\n')  # a JSON string is a TOML string
        self.git(tree, 'commit', '-q', '-am', 'A check that leaves a process running')
        done = self.commit_check(tree)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('check passed: 3 step(s)', done.stdout)
        time.sleep(3.5)
        self.assertFalse(survived.exists(), 'a process of the checks ran on after the copy was removed')
        self.assertEqual(self.copies(), [])

    def test_a_commit_whose_kit_has_no_check_command_has_nothing_to_check(self):
        tree = self.linked('old-kit')
        kit = tree / '.docs-kit'
        (kit / 'docsite.py').write_text('import argparse\nparser = argparse.ArgumentParser()\n'
                                        'parser.add_subparsers(dest="command", required=True).add_parser("build")\n'
                                        'parser.parse_args()\n')
        self.git(kit, 'commit', '-q', '-am', 'A kit from before the check command')
        self.git(kit, 'push', '-q', 'origin', 'HEAD:refs/heads/old')  # published, as an old release is
        self.git(tree, 'commit', '-q', '-am', 'Pin the old kit')
        done = self.commit_check(tree)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('the kit of this commit has no check command', done.stdout)
        self.assertIn('the temporary copy is removed', done.stdout)
        # A kit that does not start is no old kit: the commit is not passed.
        (kit / 'docsite.py').write_text('def broken(:\n')
        self.git(kit, 'commit', '-q', '-am', 'A kit that does not start')
        self.git(kit, 'push', '-q', 'origin', 'HEAD:refs/heads/broken')
        self.git(tree, 'commit', '-q', '-am', 'Pin the broken kit')
        done = self.commit_check(tree)
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn('the kit of this commit does not start: SyntaxError', done.stderr)
        self.assertEqual(self.copies(), [])

    def test_the_callers_git_variables_do_not_reach_the_copy(self):
        tree = self.linked('variables')
        (tree / 'staged.txt').write_text('staged\n')
        self.git(tree, 'add', 'staged.txt')
        before = self.git(tree, 'status', '--porcelain').stdout
        index = self.git(tree, 'rev-parse', '--absolute-git-dir').stdout.strip() + '/index'
        done = self.commit_check(tree, GIT_INDEX_FILE=index)  # as a commit hook or a tool would have it set
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('check passed: 2 step(s)', done.stdout)
        self.assertEqual(self.git(tree, 'status', '--porcelain').stdout, before)
        self.assertEqual(before, 'A  staged.txt\n')

    def test_a_commit_without_a_site_has_nothing_to_check(self):
        tree = self.linked('before-the-kit')
        self.git(tree, 'rm', '-q', '-r', 'docs/site')
        self.git(tree, 'commit', '-q', '-m', 'As before the project had a site')
        empty = self.git(tree, 'rev-parse', 'HEAD')
        self.git(tree, 'reset', '-q', '--hard', 'HEAD~1')
        done = subprocess.run([sys.executable, str(KIT / 'docsite.py'), 'check', '--project', str(tree), '--commit',
                               empty.stdout.strip()], capture_output=True, text=True, env=clean_env())
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('it has no docs/site/site.toml, so there is nothing to check', done.stdout)
        self.assertEqual(self.copies(), [])

    def test_no_copy_is_made_through_a_link_or_where_git_does_not_ignore_it(self):
        base = self.project.parent / 'no-place'
        self.git(base.parent, 'clone', '-q', '--recurse-submodules', str(self.project), str(base))
        shared = base.parent / 'shared-folder'
        (shared / '0123456789abcdef/keep').mkdir(parents=True)  # named as a copy would be
        (shared / '0123456789abcdef.lock').write_text('')
        (base / '.build').mkdir()
        (base / '.build/docs-gate').symlink_to(shared, target_is_directory=True)
        done = self.commit_check(base)
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn(f'no place for a temporary copy: in {base}, .build or .build/docs-gate is a link', done.stderr)
        self.assertTrue((shared / '0123456789abcdef/keep').is_dir())
        (base / '.build/docs-gate').unlink()
        (base / '.gitignore').write_text('')
        done = self.commit_check(base)
        self.assertEqual(done.returncode, 2)
        self.assertIn('Git does not ignore .build/docs-gate; add the line .build/ to .gitignore', done.stderr)
        self.assertFalse((base / '.build/docs-gate').exists())
        plain = base.parent / 'plain'  # a project folder that is no checkout
        shutil.copytree(base / 'docs', plain / 'docs')
        outside = self.commit_check(plain)
        self.assertEqual(outside.returncode, 2)
        self.assertIn('is no Git checkout', outside.stderr + outside.stdout)

    def test_the_next_run_removes_what_a_killed_run_left_and_follows_no_link(self):
        import fcntl
        tree = self.linked('killed')
        base = self.project / '.build/docs-gate'
        base.mkdir(parents=True, exist_ok=True)
        left, running, unknown = base / ('0' * 15 + '1'), base / ('0' * 15 + '2'), base / ('0' * 15 + '3')
        other = base / 'notes'  # nothing the kit made
        for folder in (left, running, unknown):
            self.git(self.project, 'worktree', 'add', '-q', '--detach', str(folder), 'HEAD')
            self.addCleanup(self.git, self.project, 'worktree', 'remove', '--force', str(folder), check=False)
        (base / (left.name + '.lock')).write_text('')  # the run that held it was killed
        held = open(base / (running.name + '.lock'), 'w')  # this run is alive; `unknown` has no lock at all
        self.addCleanup(held.close)
        self.addCleanup((base / (running.name + '.lock')).unlink, True)
        fcntl.flock(held, fcntl.LOCK_EX)
        pin = self.git(self.project, 'rev-parse', 'HEAD:.docs-kit').stdout.strip()
        self.git(self.project / '.docs-kit', 'worktree', 'add', '-q', '--detach', str(left / '.docs-kit'), pin)
        outside = tree.parent / 'kept-outside'
        (outside / 'deep').mkdir(parents=True)
        (outside / 'deep/file.txt').write_text('keep\n')
        (left / '.build').mkdir()
        (left / '.build/linked').symlink_to(outside, target_is_directory=True)
        other.mkdir()
        self.addCleanup(shutil.rmtree, other, True)
        done = self.commit_check(tree)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertFalse(left.exists())
        self.assertFalse((base / (left.name + '.lock')).exists())
        self.assertTrue(running.is_dir())
        self.assertTrue(unknown.is_dir())
        self.assertTrue(other.is_dir())
        self.assertEqual((outside / 'deep/file.txt').read_text(), 'keep\n')
        listed = self.git(self.project, 'worktree', 'list').stdout + self.git(self.project / '.docs-kit', 'worktree',
                                                                             'list').stdout
        self.assertNotIn(left.name, listed)

if __name__ == '__main__':
    unittest.main()
