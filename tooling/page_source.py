"""A topic page's source as the build reads it: frontmatter apart, includes expanded.

For a project's own checks that look at what a page says without building it:

    import sys; sys.path.insert(0, ".docs-kit/tooling")
    from page_source import page_source

    meta, body = page_source("docs/topics/guide/guide.md", project=".")

`meta` is the `+++` frontmatter as a dict. `body` is the text after it, up to
a `<!-- page-end -->` marker, with every `<!-- include: path -->` marker
replaced by the fragment it names, fragments in fragments included. The build
cuts at the marker and expands includes with these same functions.

Nothing else of the build is applied: a project's `content_transform` does
not run, slide markers, fold markers, tabs and the site-map marker stay as
written, and no Markdown is rendered. Frontmatter keys are not validated;
`build` and `lint` do that.

Every problem of a page is collected and raised once as `PageSourceError`, a
`ValueError` whose `problems` lists them: a missing or unterminated
frontmatter fence, TOML that does not parse, an include that is missing,
untracked, empty, unreadable, outside the theme and the project, part of a
cycle, or nested deeper than `INCLUDE_DEPTH`. Importing this module reads no
environment variable and no project, and does not import Mistune.

The build gives a heading its id in the renderer that `heading_renderer`
makes, through `heading_id`; lint's anchor list and the record notes read
the headings of Markdown through `markdown_headings`, which renders with
that renderer and the same Mistune configuration, so all three find the
same headings and give them the same ids.

`page_source`, `PageSourceError` and its `problems` are the stable interface.
The other names serve the build and may change.
"""
from __future__ import annotations

import bisect
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
import html
import os
from pathlib import Path
import re
import subprocess
import tomllib

INCLUDE_DEPTH = 8
INCLUDE_RE = re.compile(r"<!--\s*include:\s*(\S+)\s*-->")
PAGE_END = "<!-- page-end -->"  # working-notes tail below this never renders
KIT_SITE = Path(__file__).resolve().parents[1] / "theme"


class PageSourceError(ValueError):
    """A page whose source cannot be read as the build reads it; `problems` has every reason."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = tuple(problems)


def split_frontmatter(raw: str, name: str, problem: Callable[[str], None]) -> tuple[dict | None, str]:
    """The `+++` frontmatter and the text after it; `(None, text)` after reporting why it cannot be read."""
    if not raw.startswith("+++\n"):
        problem(f"{name}: missing +++ frontmatter fence at top")
        return None, raw
    end = raw.find("\n+++\n", 4)
    if end < 0:
        problem(f"{name}: unterminated +++ frontmatter")
        return None, raw
    try:
        return tomllib.loads(raw[4:end]), raw[end + 5:]
    except tomllib.TOMLDecodeError as e:
        problem(f"{name}: frontmatter TOML error: {e}")
        return None, raw[end + 5:]


def rendered_part(body: str) -> str:
    """The body up to its `<!-- page-end -->` marker; the build renders nothing below it."""
    return body.split(PAGE_END, 1)[0]


# Ids of the elements that the build writes around a page's content: the shell (theme/components/shell.html)
# on every page, the label of the Reference tree on a site that has one, the reader's bar on a page that uses
# the reader, and the labels of plot toggles on a page that shows them.
SHELL_IDS = ("backdrop", "sidebar", "toc", "top", "menu")
TREE_IDS = ("repo-tree-label",)
READER_IDS = ("chapter-reader",)
PLOT_LABEL_IDS = ("plot-toggle-labels",)


def taken_ids(*, reader: bool = False, tree: bool = False, plot_labels: bool = False) -> dict[str, int]:
    """The ids a built page holds before its first heading, for `unique_heading_id`.

    The build starts every page with them, so a heading "Menu" gets `menu-1`
    and can be reached; with the id `menu` a link found the shell's button
    first. An id is taken only on a page that holds its element, which the
    three flags say: where the page has no Reference tree, a heading keeps
    `repo-tree-label` and the links to it keep working. Lint's anchor list
    and the record notes' sections of a record read a Markdown file as GitHub
    shows it, where no shell exists, and start empty; the record notes'
    chapters of a topic page start from `page_taken_ids`, as the build does.
    Ids that scripts create while the page runs and the ids of the lock page
    are not reserved: no built page holds them.
    """
    ids = SHELL_IDS + (TREE_IDS if tree else ()) + (READER_IDS if reader else ()) + (PLOT_LABEL_IDS if plot_labels else ())
    return dict.fromkeys(ids, 0)


READER_BAR_ID = re.compile(r"""\bid\s*=\s*["']chapter-reader["']""")


def places_reader_bar(body: str) -> bool:
    """Whether a page's own source places the reader's bar: the include of the component, or its id written out.

    Listing the `chapter-reader` component loads its script and styles; the bar is in the page only when
    the source puts it there. A bar that arrives through a project's own fragment is not seen here, and a
    heading "Chapter reader" then shares the bar's id, as it did before headings were numbered past the shell.
    """
    return (any(match.group(1) == "components/chapter-reader.html" for match in INCLUDE_RE.finditer(body))
            or bool(READER_BAR_ID.search(body)))


def uses_automatic_reader(meta: dict, body: str, site: dict) -> bool:
    """Whether the build lays the topic page out in the chapter reader itself, from its frontmatter, body and site."""
    components = meta.get("components", ["toc", "nav"])
    return (bool(site.get("chapter_reader")) and meta.get("reader", True) and "chapter-reader" not in components
            and "page-redirect" not in components and "location.replace(" not in body)


def page_taken_ids(meta: dict, body: str, site: dict, *, automatic_reader: bool, tree: bool) -> dict[str, int]:
    """The ids that the shell of a topic page holds before its first heading, as `taken_ids` gives them.

    `automatic_reader` is what `uses_automatic_reader` says of the page, `tree`
    whether the site has a Reference tree; `body` is the page's source after
    its frontmatter, includes not expanded.
    """
    plot_labels = "plot-toggles" in meta.get("components", ["toc", "nav"]) and bool(site.get("plot_toggle_labels"))
    return taken_ids(reader=automatic_reader or places_reader_bar(body), tree=tree, plot_labels=plot_labels)


def unique_heading_id(hid: str, seen: dict[str, int]) -> str:
    """`hid`, or `hid-1`, `hid-2`… when an earlier heading of the page took it; `seen` carries the page's ids.

    GitHub numbers repeated headings the same way, so a link to the second
    "Result" heading is `#result-1` on GitHub and in the built page. The build,
    lint and the record notes all number through this function.
    """
    if not hid:
        return hid
    result = hid
    while result in seen:
        seen[hid] += 1
        result = f"{hid}-{seen[hid]}"
    seen[result] = 0
    return result


def slugify(text: str) -> str:
    """The id of a heading without an explicit `{#id}`, GitHub style.

    Tags are dropped, then punctuation, and every white-space character becomes
    a hyphen, so the spaces left around stripped punctuation stay as `--`.
    `heading_id` passes the rendered heading with its character references
    decoded.
    """
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[^\w\s-]", "", text.lower())
    return re.sub(r"\s", "-", text.strip())


# Mistune and the plugins the build reads Markdown with; every reader of headings goes through `markdown`.
MARKDOWN_PLUGINS = ("table", "math")
# A heading's explicit id at the end of its rendered text.
EXPLICIT_ID = re.compile(r"\s*\{#([A-Za-z0-9][A-Za-z0-9_-]*)\}\s*$")


def heading_id(text: str, seen: dict[str, int]) -> tuple[str, str]:
    """The id of a heading whose rendered HTML is `text`, numbered through `seen`, and the HTML it shows.

    An explicit `{#id}` at the end gives the id and is cut from the text;
    otherwise the id is `slugify` of the text with its character references
    decoded.
    """
    match = EXPLICIT_ID.search(text)
    if match:
        hid, text = match.group(1), text[:match.start()]
    else:
        hid = slugify(html.unescape(text))
    return unique_heading_id(hid, seen), text


@lru_cache(maxsize=1)
def heading_renderer() -> type:
    """The class of the build's Markdown renderer, as far as a heading's id and text go.

    The build's renderer extends it; `markdown_headings` renders with it.
    Mistune is imported on the first call, so a project's check imports this
    module without it.
    """
    import mistune

    class HeadingRenderer(mistune.HTMLRenderer):
        def __init__(self, math_enabled: bool = False) -> None:
            super().__init__(escape=False)
            self.heading_ids: list[str] = []
            # The ids of the page so far. A page rendered in several parts, one per tab, hands every part the same dict.
            self.seen_ids: dict[str, int] = taken_ids()  # a heading never takes an id of the shell
            self.math_enabled = math_enabled

        def heading(self, text: str, level: int, **attrs) -> str:
            hid, text = heading_id(text, self.seen_ids)  # a repeated heading: result, result-1, …
            self.heading_ids.append(hid)
            return f'<h{level}{self.id_attribute(hid)}>{text}</h{level}>\n'

        def id_attribute(self, hid: str) -> str:
            return f' id="{hid}"'

        def inline_math(self, text: str) -> str:
            if not self.math_enabled:
                return f"${html.escape(text)}$"
            # Markdown has already identified this as math. Explicit delimiters
            # avoid interpreting arbitrary dollar signs in raw HTML as formulas.
            return f'<span class="math-inline">\\({html.escape(text)}\\)</span>'

    return HeadingRenderer


def markdown(renderer, block=None):
    """A Mistune reader with the build's plugins; `block` replaces its block parser."""
    import mistune
    return mistune.Markdown(renderer=renderer, block=block, inline=mistune.InlineParser(hard_wrap=False),
                            plugins=[mistune.import_plugin(name) for name in MARKDOWN_PLUGINS])


@dataclass(frozen=True)
class Heading:
    line: int  # 1-based, counted at each `\n` of the text
    offset: int  # where the heading's first line starts in the text
    level: int
    text: str  # what the heading shows, as plain text
    anchor: str  # the id the build gives it, numbered through `seen`


@lru_cache(maxsize=1)
def _line_parser() -> type:
    """A Mistune block parser that marks each heading token with the line of its source where it starts.

    Mistune reads the inside of a block quote or a list item as a text of its
    own, one line for each line of the source, without the quote marks or the
    indentation. A child text is tied to the line where its quote or item
    starts: a quote at the line where it was found, the first item of a list
    at the line where the list was found, and each later item at the line
    before the cursor when the item above it was read, since reading an item
    ends past the marker line of the next one. An item whose marker line
    holds no text starts its text at the line below.
    """
    import mistune

    class LineState(mistune.BlockState):
        def __init__(self, parent=None) -> None:
            super().__init__(parent)
            self.first_line = 0  # the line of the whole text where this text starts, 0-based
            self.containers: list[list] = []  # [kind, cursor where it was found, cursor after the last item]

        def line_at(self, position: int) -> int:
            # The line breaks of this text, found once: counting them from the start for every block
            # made a long record cost the square of its length.
            if getattr(self, "_breaks_of", None) is not self.src:
                self._breaks_of, self._breaks = self.src, [m.start() for m in re.finditer("\n", self.src)]
            return self.first_line + bisect.bisect_left(self._breaks, position)

        def child_state(self, src: str, lazy_line_starts=None):
            child = super().child_state(src, lazy_line_starts)
            kind, start, after_item = self.containers[-1]
            if kind == "list":
                if after_item is not None:  # the marker line is the one that ends where the cursor stood
                    start = self.src.rfind("\n", 0, after_item - 1) + 1
                self.containers[-1][2] = self.cursor
                end = self.src.find("\n", start)
                marker = self.src[start:end if end >= 0 else len(self.src)]
                child.first_line = self.line_at(start) + (0 if _ITEM_TEXT.match(marker) else 1)
            else:
                child.first_line = self.line_at(start)
            return child

        def add_paragraph(self, text: str) -> None:
            count = len(self.tokens)
            super().add_paragraph(text)
            if len(self.tokens) > count:  # a new paragraph, which a setext underline may turn into a heading
                self.tokens[-1]["line"] = self.line_at(self.cursor)

    class LineParser(mistune.BlockParser):
        state_cls = LineState

        def parse_atx_heading(self, m, state):
            line = state.line_at(state.cursor)
            end = super().parse_atx_heading(m, state)
            state.tokens[-1]["line"] = line
            return end

        def parse_block_quote(self, m, state):
            return self._container("quote", super().parse_block_quote, m, state)

        def parse_list(self, m, state):
            return self._container("list", super().parse_list, m, state)

        @staticmethod
        def _container(kind, parse, m, state):
            state.containers.append([kind, state.cursor, None])
            try:
                return parse(m, state)
            finally:
                state.containers.pop()

    return LineParser


# A list item's marker line that holds text after the marker.
_ITEM_TEXT = re.compile(r"[ \t]*(?:[*+-]|\d{1,9}[.)])[ \t]*\S")
_TAG = re.compile(r"<[^>]+>")


def markdown_headings(text: str, *, seen: dict[str, int] | None = None) -> list[Heading]:
    """The headings of Markdown text, with the ids the build gives them, in the order of their lines.

    The text is read as the build reads Markdown: with Mistune, its plugins
    and its renderer, so a setext heading counts, and so does a heading
    indented or inside a quote or list, while a line inside code, an HTML
    block or an HTML comment does not. The id is the build's, made from the
    rendered text, so a heading that holds a link takes the id of the
    link's text. A `+++` TOML frontmatter at the top, closed by a `+++` line,
    is not Markdown: the build reads a topic page after it.

    `seen` holds the ids the page holds already, from `taken_ids`, and is
    updated. Lint's anchor list starts empty, as GitHub shows the file; the
    record notes start a topic page from its shell, as the build does. The ids
    are numbered in the order the build renders the headings: Mistune can
    render a list that ends a quote's lazy text before the quote.
    """
    seen = {} if seen is None else seen
    lines = text.split("\n")
    starts = [0]
    for line in lines[:-1]:
        starts.append(starts[-1] + len(line) + 1)
    # Mistune turns `\r\n` and a lone `\r` into `\n` before it reads; a heading's line is counted in this text.
    source_line = [index for index, line in enumerate(lines)
                   for _ in range((line[:-1] if line.endswith("\r") else line).count("\r") + 1)]
    body = text
    if text.startswith("+++\n"):
        end = text.find("\n+++\n", 4)
        if end >= 0:
            body = "\n" * text.count("\n", 0, end + 5) + text[end + 5:]
    body = body.replace("\r\n", "\n").replace("\r", "\n")

    class Reader(heading_renderer()):
        def __init__(self) -> None:
            super().__init__()
            self.seen_ids = seen
            self.lines: list[int] = []
            self.shown: list[tuple[int, str]] = []

        def render_token(self, token, state):
            if token["type"] == "heading":
                self.lines.append(token["line"])
            return super().render_token(token, state)

        def heading(self, text: str, level: int, **attrs) -> str:
            rendered = super().heading(text, level, **attrs)
            self.shown.append((level, rendered[rendered.index(">") + 1:rendered.rindex("</h")]))
            return rendered

    reader = Reader()
    markdown(reader, block=_line_parser()())(body)
    found = []
    for line, (level, shown), anchor in zip(reader.lines, reader.shown, reader.heading_ids, strict=True):
        line = source_line[line]
        found.append(Heading(line + 1, starts[line], level, " ".join(html.unescape(_TAG.sub("", shown)).split()), anchor))
    return sorted(found, key=lambda heading: heading.line)


DRAFT_VARIABLE = "DOCSITE_DRAFT"


def is_draft() -> bool:
    """Whether this run reads a change before its commit: `docsite.py build --draft` and `lint --draft` set it."""
    return os.environ.get(DRAFT_VARIABLE) == "1"


BUILT_RECORD = ".build/docs/site-build.json"


def built_record(repo: Path) -> dict:
    """The record of the built site, for a command told with --built that the site is built.

    A command told so does not render the site again, so the record must be a
    whole one, and a draft only where the command itself runs as a draft:
    what Git does not track must not pass lint or leave with `publish`.
    """
    import json
    path = Path(repo) / BUILT_RECORD
    if not path.is_file():
        raise ValueError("--built was given and there is no built site; "
                         "run `python .docs-kit/docsite.py build --project .` first")
    try:
        record = json.loads(path.read_text())
    except (OSError, ValueError):
        record = None
    if not isinstance(record, dict) or not isinstance(record.get("files"), list) \
            or not isinstance(record.get("resource_origins"), dict):
        raise ValueError(f"--built was given and {BUILT_RECORD} is not the record of a build; build the site again")
    if record.get("draft") and not is_draft():
        raise ValueError("--built was given and the built site is a draft, built with --draft from files Git does "
                         "not track; build it without --draft first")
    return record


def environment_for_another_repository(environ=None) -> dict[str, str]:
    """The environment for a Git command aimed at a repository other than the caller's.

    Git names the repository to a hook in variables, `GIT_DIR` in a linked worktree, and a
    command such as `git -C <kit>` follows them to the project instead of reading the kit.
    This is the environment without them. Options given with `git -c` stay, as Git keeps
    them for a submodule.
    """
    environ = os.environ if environ is None else environ
    listed = subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True).stdout.split()
    named = set(listed) - {"GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT"}
    return {name: value for name, value in environ.items() if name not in named}


def git_listed_paths(repo: Path, *options: str) -> frozenset[Path]:
    """The files `git ls-files -z <options>` names; a name that is not UTF-8 is kept as the system reads it.

    Every place that reads Git's file list goes through here, so that such a name never stops a run.
    `os.fsdecode` keeps its bytes as surrogates: the path opens, and a check that only takes names it
    can print skips it with `printable_name`. Raises `subprocess.CalledProcessError` outside a Git checkout.
    """
    result = subprocess.run(["git", "ls-files", "-z", *options], cwd=repo, capture_output=True, check=True)
    return frozenset(repo / os.fsdecode(path) for path in result.stdout.split(b"\0") if path)


def printable_name(path: Path, repo: Path) -> str | None:
    """The repository-relative name of a listed path, or None when the name is not UTF-8."""
    name = path.relative_to(repo).as_posix()
    try:
        name.encode()
    except UnicodeEncodeError:
        return None
    return name


def shown_name(path: Path, repo: Path) -> str:
    """The repository-relative name of a listed path for a message; bytes that are not UTF-8 show as `\\xff`."""
    name = path.relative_to(repo).as_posix()
    return name.encode(errors="surrogateescape").decode(errors="backslashreplace")


def untracked_paths(repo: Path) -> frozenset[Path]:
    """Every file in the project that Git neither tracks nor ignores."""
    return git_listed_paths(repo, "--others", "--exclude-standard")


def tracked_paths(repo: Path) -> frozenset[Path]:
    """Every file the project's Git repository tracks; a name that is not UTF-8 is kept as the system reads it.

    A draft run also takes the files Git does not track yet, so that a change can be built and read
    before it is committed. Ignored files stay out. `check` and `publish` never run as a draft.
    """
    tracked = git_listed_paths(repo)
    return tracked | untracked_paths(repo) if is_draft() else tracked


def local_resource(path: Path, repo: Path, tracked: frozenset[Path]) -> Path:
    """`path` resolved, when it is a tracked file inside the project and no symlink; ValueError otherwise."""
    resolved = path.resolve()
    if path.is_symlink() or not resolved.is_relative_to(repo):
        raise ValueError(f"Project resource escapes its root: {path}")
    if resolved not in tracked:
        raise ValueError(f"Local site input must be tracked by the consumer Git repository: {path}"
                         + ("" if is_draft() else "; to read a change before its commit, build with --draft"))
    return resolved


def expand_includes(body: str, name: str, *, site: Path, local: Callable[[Path], Path],
                    problem: Callable[[str], None], kit_site: Path = KIT_SITE,
                    _stack: tuple[Path, ...] = ()) -> str:
    """Replace include markers; included fragments may include others (depth-limited, no cycles).

    A path is looked up in the kit's theme first, then under `site`, where
    `local` resolves it or raises ValueError. A problem is reported through
    `problem` and its marker becomes empty text, so one run names them all.
    """
    def rep(m: re.Match) -> str:
        relative = Path(m.group(1))
        chain = " -> ".join([*(item.name for item in _stack), m.group(1)])
        if relative.is_absolute() or ".." in relative.parts:
            problem(f"{name}: include paths must stay inside the theme or project: {chain}")
            return ""
        shared = kit_site / relative
        if shared.is_file() and not shared.is_symlink() and shared.resolve().is_relative_to(kit_site):
            p = shared
        else:
            try:
                p = local(site / relative)
            except (ValueError, OSError, RuntimeError) as error:
                # Missing or untracked fragment, or a link loop: name the include chain, not a traceback.
                problem(f"{name}: include not found or not tracked: {chain} ({error})")
                return ""
        if not p.is_file():
            problem(f"{name}: include not found: {chain}")
            return ""
        try:
            text = p.read_text()
        except (OSError, UnicodeDecodeError) as error:
            problem(f"{name}: include cannot be read as text: {chain} ({type(error).__name__})")
            return ""
        if not text.strip():
            problem(f"{name}: include is empty: {m.group(1)}")
        resolved = p.resolve()
        if resolved in _stack:
            problem(f"{name}: include cycle: {chain}")
            return ""
        if len(_stack) >= INCLUDE_DEPTH:
            problem(f"{name}: includes nest deeper than {INCLUDE_DEPTH} levels: {chain}")
            return ""
        return expand_includes(text, name, site=site, local=local, problem=problem, kit_site=kit_site,
                               _stack=(*_stack, resolved))

    return INCLUDE_RE.sub(rep, body)


def page_source(path, project) -> tuple[dict, str]:
    """Frontmatter and include-expanded body of the page at `path` in the project at `project`.

    `path` is absolute or relative to `project`. Raises `PageSourceError` with
    every problem of the page.
    """
    repo = Path(project).resolve()
    page = Path(path)
    page = page if page.is_absolute() else repo / page
    name = page.relative_to(repo).as_posix() if page.is_relative_to(repo) else str(page)
    try:
        tracked = tracked_paths(repo)
    except (OSError, subprocess.CalledProcessError):
        raise PageSourceError([f"{repo}: not a Git repository; includes must be tracked files"]) from None
    try:
        raw = page.read_text()
    except (OSError, UnicodeDecodeError) as error:
        raise PageSourceError([f"{name}: cannot read the page: {error}"]) from None
    problems: list[str] = []
    meta, body = split_frontmatter(raw, name, problems.append)
    try:
        body = expand_includes(rendered_part(body), name, site=repo / "docs/site", problem=problems.append,
                               local=lambda item: local_resource(item, repo, tracked))
    except (ValueError, OSError, RuntimeError) as error:  # nothing leaves as another type
        problems.append(f"{name}: {error}")
    if problems:
        raise PageSourceError(problems)
    return meta, body


# The per-version migration guides the kit had until 5.9.0. 5.10.0 keeps one guide at a fixed
# address, so a project's link to one of these finds nothing through no fault of the project.
REMOVED_GUIDES = frozenset(name + ".md" for name in (
    "1.1.0", "2.0.0", "3.0.0", "3.1.0", "3.2.0", "4.0.0", "5.0.0", "5.1.0", "5.2.0", "5.5.0", "5.8.0", "5.9.0"))
REMOVED_GUIDE_PROBLEM = "link to a migration guide the kit removed"
REMOVED_GUIDE_NOTE = ("the kit keeps one migration guide since 5.10.0, docs/topics/releases/migration.md; "
                      "the guides of earlier versions are at its tag v5.9.0")


def removed_kit_guide(dest: Path) -> bool:
    """Whether `dest` is one of the kit's removed per-version migration guides.

    A project that linked one passed its checks before the upgrade. The build and lint report such
    a link as a note, so the project still passes; any other missing file stays an error.
    """
    folder = Path(__file__).resolve().parents[1] / "docs/topics/releases/migrations"
    return Path(dest).resolve().parent == folder and Path(dest).name in REMOVED_GUIDES
