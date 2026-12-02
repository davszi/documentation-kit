"""Run a project's checks on one commit instead of the checked-out files.

`docsite.py check --project . --commit <revision>` is what the kit's pre-push
hook calls when the checkout does not hold exactly what is pushed: a file has
an uncommitted change, a file is untracked, another commit is checked out, or
the checkout has no `.docs-kit`. It checks a temporary copy and removes it
afterwards:

1. a detached worktree of the commit, under `.build/docs-gate/` of the main
   checkout, or of the checkout the command runs in. Git must ignore that
   folder;
2. the kit that the commit pins, as a worktree of the local `.docs-kit`
   repository, so that nothing is fetched;
3. a link for each path that `check_local_paths` in the commit's
   `docs/site/site.toml` names, to that path in the checkout or in the main
   checkout. Git ignores such a path, so no commit holds it:

       check_local_paths = [".build/app-env"]

4. `docsite.py check` of that kit on the copy.

The copy holds nothing else that Git ignores and no other submodule; the run
says so. A commit without `docs/site/site.toml` has no checks and passes.

Both worktrees are removed when the check ends, fails or is interrupted. Only
the two worktrees this run added are removed, never a folder a link leads to.
Each run holds a lock beside its copy; the next run removes the copy of a run
that was killed, which it knows by the lock nobody holds.
"""
from __future__ import annotations

import fcntl
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import subprocess
import sys
import time
import tomllib

from page_source import environment_for_another_repository

FOLDER = ".build/docs-gate"
KIT_PATH = ".docs-kit"
CONFIG = "docs/site/site.toml"
SETTING = "check_local_paths"
EXAMPLE = f'{SETTING} = [".build/app-env"]'
# A link at one of these would replace a folder the copy writes itself, or hold the copy.
OWN_FOLDERS = (".build/docs", FOLDER)
NAME = re.compile(r"[0-9a-f]{16}")  # the folder of one copy; its lock is <name>.lock
NAMED = 6  # how many ignored paths the run names before it gives their count
CACHES = {"__pycache__", ".pytest_cache"}  # ignored folders no check reads
STOPS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


class Refused(Exception):
    """The commit cannot be checked; the message says why and what to do."""


def local_paths(site: dict) -> list[str]:
    """The paths `check_local_paths` names, validated; ValueError says what is wrong."""
    paths = site.get(SETTING, [])
    if not isinstance(paths, list) or any(not isinstance(path, str) for path in paths):
        raise ValueError(f"site.toml: {SETTING} must be a list of paths, such as {EXAMPLE}")
    for path in paths:
        parts = Path(path).parts
        if (not parts or Path(path).is_absolute() or ".." in parts or parts[0] in {".git", KIT_PATH}
                or Path(*parts).as_posix() != path):
            raise ValueError(f"site.toml: {SETTING} names {path!r}; it takes paths inside the project, "
                             f"written from its root, such as {EXAMPLE}")
        for folder in OWN_FOLDERS:
            if path == folder or folder.startswith(path + "/") or path.startswith(folder + "/"):
                raise ValueError(f"site.toml: {SETTING} names {path!r}, which holds or lies in {folder}, a folder "
                                 f"the check writes itself; name the path the checks need, such as {EXAMPLE}")
    return paths


def _git(arguments: list[str], environment, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *arguments], capture_output=True, encoding="utf-8", errors="replace",
                          env=environment, cwd=cwd)


def _say(text: str, stream=None) -> None:
    """Print a line; a reader that is gone must not stop the removal of the copy."""
    try:
        print(text, file=stream or sys.stdout, flush=True)
    except OSError:
        pass


def _own_checkout(folder: Path, clean) -> bool:
    """Whether `folder` is the top of a Git checkout, not merely a folder inside one."""
    if not folder.is_dir():
        return False
    top = _git(["-C", str(folder), "rev-parse", "--show-toplevel"], clean)
    return top.returncode == 0 and Path(top.stdout.strip()) == folder.resolve()


def _common_dir(folder: Path, environment) -> Path | None:
    found = _git(["-C", str(folder), "rev-parse", "--git-common-dir"], environment) if folder.is_dir() else None
    return (folder / found.stdout.strip()).resolve() if found is not None and found.returncode == 0 else None


def _base(checkouts: list[Path], clean) -> Path:
    """The folder that holds the copies: `.build/docs-gate` of the first checkout where Git ignores it."""
    reasons = []
    for checkout in checkouts:
        base = checkout / FOLDER
        if not _own_checkout(checkout, clean):
            reasons.append(f"{checkout} is no checkout that Git finds from its folder")
        elif base.parent.is_symlink() or base.is_symlink():
            reasons.append(f"in {checkout}, .build or {FOLDER} is a link; make it a folder of the checkout")
        elif _git(["-C", str(checkout), "check-ignore", "--quiet", FOLDER], clean).returncode:
            reasons.append(f"in {checkout}, Git does not ignore {FOLDER}; add the line .build/ to .gitignore")
        else:
            base.mkdir(parents=True, exist_ok=True)
            return base
    raise Refused("no place for a temporary copy: " + "; ".join(reasons))


def _recorded_repository(worktree: Path) -> Path | None:
    """The repository a linked worktree's `.git` file names, read without following any link."""
    pointer = worktree / ".git"
    if worktree.is_symlink() or not worktree.is_dir() or pointer.is_symlink() or not pointer.is_file():
        return None
    text = pointer.read_text(errors="replace").strip()
    entry = Path(os.path.normpath(worktree / text.removeprefix("gitdir: ")))  # Git may write it relative
    if not text.startswith("gitdir: ") or entry.parent.name != "worktrees":
        return None
    return entry.parent.parent


def _remove_worktree(repository: Path, worktree: Path, clean) -> None:
    # Git removes the folder and its entry in the repository, and refuses a folder that is no worktree of it.
    # Twice --force: a worktree whose making was cut short is still locked.
    _git(["--git-dir", str(repository), "worktree", "remove", "--force", "--force", str(worktree)], clean)


def _remove_leftovers(base: Path, clean) -> None:
    """Remove the copies of runs that no longer exist: a killed run cannot remove its own."""
    for lock in base.glob("*.lock"):
        folder = base / lock.name.removesuffix(".lock")
        if not NAME.fullmatch(folder.name) or lock.is_symlink() or not lock.is_file():
            continue
        try:
            held = open(lock, "r+")
        except OSError:
            continue  # its run ended, or another run removed it, a moment ago
        with held:
            try:
                fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                continue  # its run still holds it
            if folder.is_dir() and not folder.is_symlink():
                for worktree in (folder / KIT_PATH, folder):
                    repository = _recorded_repository(worktree)
                    if repository is not None:
                        _remove_worktree(repository, worktree, clean)
                shutil.rmtree(folder, ignore_errors=True)
            lock.unlink(missing_ok=True)


def _add_kit(tree: Path, sources: list[Path], added: list[tuple[Path, Path]], clean) -> str:
    """Put the kit the commit pins into the copy; return a line that says where it came from."""
    kit = tree / KIT_PATH
    if (kit / "docsite.py").is_file():
        return "kit: the files the commit tracks"
    entry = _git(["-C", str(tree), "ls-tree", "HEAD", "--", KIT_PATH], clean).stdout.split()
    if len(entry) < 3 or entry[1] != "commit" or kit.is_symlink():
        raise Refused(f"the commit has {CONFIG} and no kit at {KIT_PATH}, so its checks cannot run; "
                      "pin the kit as that submodule, or skip the gate once with git push --no-verify")
    pin = entry[2]
    local = [source for source in sources if _own_checkout(source, clean)]
    for source in local:
        if _git(["-C", str(source), "cat-file", "-e", pin + "^{commit}"], clean).returncode == 0:
            added.append((_common_dir(source, clean), kit))
            made = _git(["-C", str(source), "worktree", "add", "--detach", "--quiet", str(kit), pin], clean)
            if made.returncode:
                raise Refused(f"cannot check out the kit {pin[:12]} from {source}: {made.stderr.strip()}")
            return f"kit {pin[:12]}, from {source}"
    if not local:
        raise Refused(f"no checkout has the kit ({', '.join(map(str, sources))}); "
                      f"run: git submodule update --init {KIT_PATH}")
    raise Refused(f"the commit pins the kit {pin[:12]}, which no local {KIT_PATH} holds "
                  f"(looked in {', '.join(map(str, local))}); run: git -C {KIT_PATH} fetch")


def _link_local_paths(tree: Path, checkouts: list[Path], links: list[Path]) -> list[str]:
    """Link each path `check_local_paths` names into the copy; add each link to `links`, return one line for each."""
    try:
        paths = local_paths(tomllib.loads((tree / CONFIG).read_text()))
    except tomllib.TOMLDecodeError:
        return []  # the check itself reports a site.toml that does not parse
    lines = []
    for path in paths:
        target = tree / path
        if target.exists() or target.is_symlink():
            lines.append(f"{path}: the commit holds it, so nothing is linked")
            continue
        source = next((checkout / path for checkout in checkouts if (checkout / path).exists()), None)
        if source is None:
            lines.append(f"{path}: not found in {' or '.join(map(str, checkouts))}; the checks run without it")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(source, target_is_directory=source.is_dir())
        links.append(target)
        lines.append(f"{path}: linked from {source}")
    return lines


def _left_out(project: Path, tree: Path, linked: list[str], own, clean) -> list[str]:
    """What the checkout holds and the copy does not: other submodules and what Git ignores."""
    lines = []
    staged = _git(["-C", str(tree), "ls-files", "--stage"], clean).stdout.splitlines()
    modules = sorted(line.split("\t", 1)[1] for line in staged if line.startswith("160000 ") and "\t" in line)
    modules = [module for module in modules if module != KIT_PATH]
    if modules:
        lines.append("submodules that are not checked out in the copy: " + ", ".join(modules))
    ignored = _git(["-C", str(project), "ls-files", "--others", "--ignored", "--exclude-standard", "--directory"], own)
    names: list[str] = []
    for name in ignored.stdout.splitlines():
        if (name.rstrip("/") not in linked and not CACHES.intersection(name.split("/"))
                and not any(name.startswith(folder) for folder in names if folder.endswith("/"))):
            names.append(name)
    if names:
        more = f" and {len(names) - NAMED} more" if len(names) > NAMED else ""
        lines.append(f"ignored by Git and not in the copy: {', '.join(names[:NAMED])}{more}; "
                     f"a check that reads one fails or skips, unless {SETTING} in site.toml names it")
    return lines


class _Stop:
    """A signal that asks the run to end. It interrupts only the wait for the checks, never a Git command midway."""

    def __init__(self):
        self.asked = False
        self.waiting = False

    def __call__(self, number, frame):
        self.asked = True
        if self.waiting:
            self.waiting = False  # once: a second signal must not stop the removal
            raise KeyboardInterrupt

    def check(self) -> None:
        if self.asked:
            raise KeyboardInterrupt


def _end(child: subprocess.Popen) -> None:
    """End every process of the checks: they run in the copy that is about to be removed."""
    for number in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(child.pid, number)
        except ProcessLookupError:
            return  # no process of its session is left
        for _ in range(50):
            child.poll()  # a process that has ended counts until it is collected
            try:
                os.killpg(child.pid, 0)
            except ProcessLookupError:
                return
            time.sleep(0.1)


def run_commit(project: Path, revision: str) -> int:
    """Check `revision` of the project's repository in a temporary copy; return the check's exit status."""
    own = dict(os.environ)
    clean = environment_for_another_repository(own)
    project = project.resolve()
    found = None if revision.startswith("-") else _git(["-C", str(project), "rev-parse", "--verify", "--quiet",
                                                        revision + "^{commit}"], own)
    common = _common_dir(project, own)
    if common is None:
        _say(f"check: {project} is no Git checkout, so it has no commit to check", sys.stderr)
        return 2
    if found is None or found.returncode:
        _say(f"check: {revision!r} names no commit of {project}", sys.stderr)
        return 2
    commit = found.stdout.strip()
    repository = ["--git-dir", str(common)]  # named by its folder: the caller's Git variables stay out of every command
    if _git([*repository, "cat-file", "-e", f"{commit}:{CONFIG}"], clean).returncode:
        _say(f"check of commit {commit[:12]}: it has no {CONFIG}, so there is nothing to check")
        return 0
    main = common.parent
    checkouts = [project] + ([main] if main != project and _common_dir(main, clean) == common else [])
    added: list[tuple[Path, Path]] = []  # the worktrees this run added, each with its repository
    links: list[Path] = []
    tree = lock = held = child = status = None
    copied = False
    stop = _Stop()
    before = {number: signal.signal(number, stop) for number in STOPS}
    try:
        base = _base(checkouts[::-1], clean)
        _remove_leftovers(base, clean)
        name = secrets.token_hex(8)
        lock = base / (name + ".lock")
        held = open(base / (name + ".new"), "w")
        fcntl.flock(held, fcntl.LOCK_EX)
        os.rename(held.name, lock)  # under its name only once it is held, so that no other run takes it first
        stop.check()
        tree = base / name
        added.append((common, tree))
        made = _git([*repository, "worktree", "add", "--detach", "--quiet", str(tree), commit], clean, cwd=base)
        if made.returncode:
            raise Refused(f"cannot check out {commit[:12]} into {tree}: {made.stderr.strip()}")
        copied = True
        stop.check()
        _say(f"check of commit {commit[:12]} in a temporary copy, {tree}")
        _say("  " + _add_kit(tree, [checkout / KIT_PATH for checkout in checkouts], added, clean))
        stop.check()
        lines = _link_local_paths(tree, checkouts, links)
        linked = [link.relative_to(tree).as_posix() for link in links]
        for line in [*lines, *_left_out(project, tree, linked, own, clean)]:
            _say("  " + line)
        docsite = [sys.executable, str(tree / KIT_PATH / "docsite.py"), "check"]
        probe = subprocess.run([*docsite, "--help"], capture_output=True, encoding="utf-8", errors="replace", env=clean,
                               stdin=subprocess.DEVNULL)
        stop.check()
        if probe.returncode == 2 and "invalid choice: 'check'" in probe.stderr:
            _say("  the kit of this commit has no check command, which came with 5.2.0, so there is nothing to check")
            status = 0
        elif probe.returncode:
            raise Refused(f"the kit of this commit does not start: {(probe.stderr.strip().splitlines() or ['no message'])[-1]}")
        else:
            # A session of its own, so that every process of the checks can be ended before the copy goes.
            child = subprocess.Popen([*docsite, "--project", str(tree)], cwd=tree, env=clean, stdin=subprocess.DEVNULL,
                                     start_new_session=True)
            stop.waiting = True
            stop.check()
            # Wait without collecting it: until it is collected, no other process can get its number.
            os.waitid(os.P_PID, child.pid, os.WEXITED | os.WNOWAIT)
    except (Refused, ValueError, OSError) as problem:
        _say(f"check: {problem}", sys.stderr)
        status = 2
    except KeyboardInterrupt:
        status = 130
    finally:
        for number in STOPS:
            signal.signal(number, signal.SIG_IGN)  # nothing stops the removal
        if child is not None:
            _end(child)  # also what a check left running in the background
            ended = child.wait()
            status = ended if status is None else status
        for link in links:
            link.unlink(missing_ok=True)  # first, so that nothing can follow one out of the copy
        for owner, worktree in reversed(added):
            _remove_worktree(owner, worktree, clean)
        if tree is not None:
            shutil.rmtree(tree, ignore_errors=True)  # what Git left, such as a copy that was never completed
            if tree.exists():
                _say(f"check: could not remove the temporary copy {tree}; remove it by hand", sys.stderr)
            elif copied:
                _say("the temporary copy is removed")
        if held is not None:
            Path(held.name).unlink(missing_ok=True)
            lock.unlink(missing_ok=True)
            held.close()
        for number, handler in before.items():
            signal.signal(number, handler)
    if status == 130:
        _say("check: interrupted", sys.stderr)
    return status
