"""Copy an existing generated bundle into a consumer-owned publication tree.

``export_pages`` does not build pages, discover repository resources or
choose source URLs. Consumers supply admitted public files, private-file policy
and the exact existing outputs that may be replaced. HTML changes use source
spans; scripts, JSON, labels and unrelated attributes remain opaque.

``publish_project`` builds a project and exports a fresh bundle configured by
the ``[publication]`` table in ``docs/site/site.toml``. With ``lock = true``
it then encrypts the bundle's page text (``page_lock``).
"""
from __future__ import annotations

import html
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Iterable, Mapping

# The file `build.py` writes the time of a build to (its `BUILD_INFO`), as an export names it:
# from the built site's root, or from its `html` folder, which is what `publish` exports.
BUILD_INFO = 'html/build-info.js'
BUILD_INFO_NAMES = (BUILD_INFO, PurePosixPath(BUILD_INFO).name)
from urllib.parse import unquote, urlsplit

from chapter_layout import Structure
from page_lock import prepare_lock
from page_source import BUILT_RECORD, built_record, git_listed_paths, printable_name


# Applied only to an actual opening tag found by Structure, never page text.
_ATTRIBUTE = re.compile(
    r'''(?P<space>\s+)(?P<name>[^\s/>=]+)(?:\s*=\s*(?:"(?P<double>[^"]*)"|'(?P<single>[^']*)'|(?P<bare>[^\s>]+)))?'''
)
_MEDIA = frozenset({'img', 'iframe', 'video', 'audio', 'source'})


def _name(value: str) -> str:
    """Require an unambiguous, normalized bundle/repository relative path."""
    if (not isinstance(value, str) or not value or '\\' in value or '\x00' in value
            or '?' in value or '#' in value or PurePosixPath(value).is_absolute()
            or any(part in {'', '.', '..'} for part in value.split('/'))):
        raise ValueError(f'Invalid publication path: {value!r}')
    return value


def _contained(root: Path, name: str) -> Path:
    path = root
    for part in _name(name).split('/'):
        path /= part
        if path.is_symlink():
            raise ValueError(f'Publication path cannot follow a symlink: {name}')
    if not path.resolve().is_relative_to(root):
        raise ValueError(f'Publication path escapes its root: {name}')
    return path


def _relative(page: str, target: str) -> str:
    return posixpath.relpath(target, posixpath.dirname(page) or '.')


def _opening(markup: str, node, changes: Mapping[str, str | None]) -> str:
    """Change whole attribute tokens without matching inside another value.

    A name in `changes` that the tag lacks is added with its value; `None`
    removes an attribute and adds nothing."""
    original = markup[node.start:node.opening_end]
    edits = []
    seen = set()
    tag_end = re.match(r'<\s*[^\s/>]+', original).end()
    for match in _ATTRIBUTE.finditer(original, tag_end):
        name = match['name'].lower()
        seen.add(name)
        if name not in changes:
            continue
        value = changes[name]
        if value is None:
            edits.append((match.start(), match.end(), ''))
            continue
        group = next((key for key in ('double', 'single', 'bare') if match[key] is not None), None)
        if group is None:
            continue
        escaped = html.escape(value, quote=True)
        # Retain the existing quote style; quote a bare replacement when needed.
        if group == 'bare' and re.search(r'''[\s"'`=<>]''', escaped):
            escaped = '"' + escaped + '"'
        edits.append((match.start(group), match.end(group), escaped))
    for start, end, replacement in reversed(edits):
        original = original[:start] + replacement + original[end:]
    added = ''.join(f' {name}="{html.escape(value, quote=True)}"' for name, value in changes.items()
                    if value is not None and name not in seen)
    if added:
        close = re.search(r'\s*/?>$', original)
        original = original[:close.start()] + added + original[close.start():]
    return original


def _rewrite(markup: str, *, page: str, root: Path,
             tracked: set[str], public_files: set[str], private_suffixes: tuple[str, ...], private_prefixes: tuple[str, ...],
             local_notice: tuple[str, str]) -> str:
    edits = []
    structure = Structure(markup)
    for top in structure.roots:
        for node in top.descendants():
            changes = {}
            if node.tag in _MEDIA:
                for attr in ('src', 'poster'):
                    value = node.attrs.get(attr) or ''
                    url = urlsplit(value)
                    # SiteBundle emits root-relative-to-generated-page _media URLs.
                    if url.scheme or url.netloc or not url.path.startswith('_media/'):
                        continue
                    repository_path = unquote(url.path[len('_media/'):])
                    # Validated public files are tracked and available at this path.
                    if repository_path in public_files:
                        changes[attr] = _relative(page, repository_path) + value[len(url.path):]
            elif node.tag == 'a':
                repository_path = node.attrs.get('data-repo-path')
                if repository_path:
                    local = _contained(root, repository_path)
                    if repository_path not in tracked and not local.is_dir():
                        if node.end == node.opening_end:
                            raise ValueError('Local-evidence link is not a complete anchor')
                        css, title = local_notice
                        opening = ('<span class="' + html.escape(css, quote=True)
                                   + '" title="' + html.escape(title, quote=True) + '">')
                        edits.extend(((node.start, node.opening_end, opening),
                                      (node.closing_start, node.end, '</span>')))
                        continue
                    if (repository_path in public_files
                            and not repository_path.endswith(private_suffixes)
                            and not repository_path.startswith(private_prefixes)):
                        fragment = node.attrs.get('data-repo-fragment', '')
                        # filelinks.js leaves an exported link alone, with or without a remote.
                        changes.update({'href': _relative(page, repository_path) + ('#' + fragment if fragment else ''),
                                        'data-repo-path': None, 'data-repo-fragment': None,
                                        'data-repo-exported': ''})
            if changes:
                updated = _opening(markup, node, changes)
                if updated != markup[node.start:node.opening_end]:
                    edits.append((node.start, node.opening_end, updated))
    for start, end, updated in sorted(edits, reverse=True):
        markup = markup[:start] + updated + markup[end:]
    return markup


def export_pages(generated_root: Path, destination: Path, *, root: Path,
                 tracked: Iterable[str], pages: Iterable[str],
                 public_files: Iterable[str], replace: Iterable[str] = (),
                 private_suffixes: tuple[str, ...] = (), private_prefixes: tuple[str, ...] = (),
                 local_notice: tuple[str, str] = ('local-evidence', 'Local evidence file; not published')) -> tuple[str, ...]:
    """Export generated files and rewrite only explicitly selected output pages.

    Every generated file is published under its generated path. ``pages`` names
    generated HTML files to rewrite. ``public_files`` names tracked repository
    paths that are published at the same path, either already in the destination
    or among the generated outputs. The exporter never copies source files or
    chooses source links. ``replace`` authorizes replacing existing destination
    files; byte-identical files need no authorization. Validation and rewriting
    finish before any destination file is written.
    """
    for directory in (generated_root, destination, root):
        directory = Path(directory).absolute()
        for component in (directory, *directory.parents):
            if component.is_symlink():
                raise ValueError(f'Publication root cannot follow a symlink: {directory}')
    generated_root, destination, root = (Path(path).resolve() for path in (generated_root, destination, root))
    if not generated_root.is_dir() or not root.is_dir():
        raise ValueError('Publication requires existing generated and repository directories')
    if generated_root.is_relative_to(destination) or destination.is_relative_to(generated_root):
        raise ValueError('Generated and publication directories must not overlap')
    tracked = {_name(name) for name in tracked}
    pages, replace = {_name(name) for name in pages}, {_name(name) for name in replace}
    public_files = {_name(name) for name in public_files}
    outputs = {}
    for path in sorted(generated_root.rglob('*')):
        name = path.relative_to(generated_root).as_posix()
        regular = _contained(generated_root, name)
        if regular.is_dir():
            continue
        if not regular.is_file():
            raise ValueError(f'Generated output is not a regular file: {name}')
        if name.startswith('_media/'):
            repository_path = name[len('_media/'):]
            if repository_path not in tracked or not _contained(root, repository_path).is_file():
                raise ValueError(f'Generated media is not a tracked repository file: {repository_path}')
        outputs[name] = regular.read_bytes()
    if pages - outputs.keys() or any(not name.endswith('.html') for name in pages):
        raise ValueError('Publication pages must name generated HTML outputs')
    if replace - outputs.keys():
        raise ValueError('Publication replacements must name generated outputs')

    for name in sorted(public_files):
        if (name not in tracked or not _contained(root, name).is_file()
                or not (name in outputs or _contained(destination, name).is_file())):
            raise ValueError(f'Public file must be a tracked, present repository resource: {name}')
    for page in pages:
        outputs[page] = _rewrite(outputs[page].decode('utf-8'), page=page, root=root,
                                 tracked=tracked, public_files=public_files,
                                 private_suffixes=tuple(private_suffixes), private_prefixes=tuple(private_prefixes),
                                 local_notice=local_notice).encode('utf-8')
    for name, data in outputs.items():
        target = _contained(destination, name)
        parent = PurePosixPath(name).parent
        while parent != PurePosixPath('.'):
            existing = _contained(destination, parent.as_posix())
            if existing.exists() and not existing.is_dir():
                raise ValueError(f'Publication file/directory collision: {name}')
            parent = parent.parent
        # The build-time file differs on every build by design; it replaces its older copy without being named.
        if target.exists() and (not target.is_file() or (name not in replace and name not in BUILD_INFO_NAMES and target.read_bytes() != data)):
            raise ValueError(f'Publication would overwrite an existing output: {name}')
    for name, data in outputs.items():
        target = _contained(destination, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return tuple(outputs)


PUBLICATION_KEYS = ('assets_manifest', 'pages', 'private_suffixes', 'private_prefixes', 'lock')


def _publication_options(config: dict) -> dict:
    options = config.get('publication')
    supported = ', '.join(PUBLICATION_KEYS)
    if not isinstance(options, dict):
        raise ValueError(f'Configure [publication] in docs/site/site.toml; supported keys: {supported}')
    unknown = sorted(options.keys() - set(PUBLICATION_KEYS))
    if unknown:
        raise ValueError(f'Unsupported [publication] keys: {", ".join(unknown)}; supported keys: {supported}')
    for key in ('pages', 'private_suffixes', 'private_prefixes'):
        values = options.get(key, [])
        if not isinstance(values, list) or any(not isinstance(v, str) or not v for v in values):
            raise ValueError(f'[publication] {key} must be an array of non-empty strings')
    if not isinstance(options.get('assets_manifest', ''), str):
        raise ValueError('[publication] assets_manifest must name a tracked JSON file')
    return options


def _fresh_output(path: Path, what: str, generated: Path) -> Path:
    path = Path(path)
    path = Path.cwd() / path if not path.is_absolute() else path
    # Check physical components before resolving; never hide a symlink output.
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError(f'{what} cannot follow a symlink')
    path = path.resolve()
    if path.exists():
        raise ValueError(f'{what} must be fresh: {path}')
    if path.is_relative_to(generated) or generated.is_relative_to(path):
        raise ValueError(f'Generated directory and {what[0].lower() + what[1:]} must not overlap')
    return path


def publish_project(root: Path, destination: Path, *, kit: Path, plain_copy: Path | None = None,
                    built: bool = False) -> None:
    """Build the project and atomically export a fresh public bundle.

    Generated pages and assets come from the same build as ``docsite.py build``.
    Files listed in the optional assets manifest are published at their
    repository path. Sources, public files, generated assets and their
    repository origins must not match the private suffixes or prefixes.

    ``plain_copy`` names a second fresh directory that gets the same bundle as
    it is before the page lock step, for checks that read published pages.
    It is never the directory to deploy.

    ``built`` says the caller built the site from these sources just before;
    the export then reads that build and does not build again.
    """
    root, kit = Path(root).resolve(), Path(kit).resolve()
    generated = root / '.build/docs/html'
    # Compare outputs with where the build output really lies, also when .build is a link.
    destination = _fresh_output(destination, 'Publication output', generated.resolve())
    if plain_copy is not None:
        plain_copy = _fresh_output(plain_copy, 'Plain copy', generated.resolve())
        if plain_copy.is_relative_to(destination) or destination.is_relative_to(plain_copy):
            raise ValueError('The plain copy must lie outside the publication output: '
                             'what is deployed must not hold it')
    config = tomllib.loads((root / 'docs/site/site.toml').read_text())
    options = _publication_options(config)
    # The optional page lock checks its dependency and passwords before building.
    lock = prepare_lock(options)
    pages = [_name(page) for page in options.get('pages', [])]
    suffixes = tuple(options.get('private_suffixes', []))
    prefixes = tuple(options.get('private_prefixes', []))
    # A name that is not UTF-8 matches no setting and stays out; publication never runs as a draft.
    tracked = {name for path in git_listed_paths(root) if (name := printable_name(path, root)) is not None}

    def source(name):
        path = _contained(root, name)
        if name not in tracked or not path.is_file():
            raise ValueError(f'Publication source must exist and be tracked: {name}')
        return path

    def require_public(name):
        name = _name(name)
        # Generated media keep their repository path below _media/.
        origin = name.removeprefix('_media/')
        if any(value.endswith(suffixes) or value.startswith(prefixes) for value in (name, origin)):
            raise ValueError(f'Private source cannot be published: {name}')
        return name

    public = []
    if 'assets_manifest' in options:
        names = json.loads(source(options['assets_manifest']).read_text()).get('files')
        if not isinstance(names, list):
            raise ValueError('Public asset manifest must contain a files array')
        for name in names:
            name = require_public(name)
            source(name)
            if name in public:
                raise ValueError(f'Duplicate publication resource: {name}')
            public.append(name)
    # Fail before building when a renamed project asset hides a private source.
    extra_assets = config.get('extra_assets', {})
    if not isinstance(extra_assets, dict):
        raise ValueError('extra_assets must map asset names to project files')
    for target, name in extra_assets.items():
        require_public(name)
        require_public('assets/' + target)
    if built:
        # Refuses a missing or broken record, and a draft: what Git does not track is never published.
        record = built_record(root)
    else:
        subprocess.run([sys.executable, str(kit / 'docsite.py'), 'build', '--project', str(root)], check=True, cwd=root)
        record = json.loads((root / BUILT_RECORD).read_text())
    for name, origin in record.get('resource_origins', {}).items():
        if name.startswith('html/'):
            require_public(origin)
    # A page rendered from a private file is private too, whatever listed it.
    for route, origin in record.get('source_pages', {}).items():
        if origin.endswith(suffixes) or origin.startswith(prefixes):
            raise ValueError(f'Private source cannot be published as a page: {origin} ({route}); '
                             'remove its [[source_pages]] table or its private suffix or prefix')
    for path in generated.rglob('*'):
        if path.is_file():
            require_public(path.relative_to(generated).as_posix())
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.docsite-publish-', dir=destination.parent) as temporary:
        output = Path(temporary) / 'site'
        output.mkdir()
        for name in public:
            path = _contained(output, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source(name), path)
        if not config.get('gh_repo'):
            # Without a source remote a source link has no target but the published copy,
            # so every generated page is rewritten, not only the configured ones.
            pages = sorted({*pages, *(path.name for path in generated.glob('*.html'))})
        export_pages(generated, output, root=root, tracked=tracked, pages=pages, public_files=public,
                     private_suffixes=suffixes, private_prefixes=prefixes)
        if plain_copy is not None:
            # The bundle as it is before the lock step; staged beside its place, moved with the bundle.
            plain_copy.parent.mkdir(parents=True, exist_ok=True)
            staged = Path(tempfile.mkdtemp(prefix='.docsite-plain-', dir=plain_copy.parent))
            try:
                shutil.copytree(output, staged / 'site', symlinks=True)
                locked = lock.apply(output, record) if lock else ''
                (staged / 'site').rename(plain_copy)
                try:
                    output.rename(destination)
                except BaseException:  # an interrupt too: never a plain copy without its bundle
                    shutil.rmtree(plain_copy, ignore_errors=True)
                    raise
            finally:
                shutil.rmtree(staged, ignore_errors=True)
        else:
            locked = lock.apply(output, record) if lock else ''
            output.rename(destination)
    # Automatically listed Reference pages are published too; their routes end in .md.html.
    listed = sum(route.endswith('.md.html') for route in record.get('source_pages', {}))
    print(f'Published {len(pages)} configured pages, {listed} automatically listed Reference pages '
          f'and {len(public)} project resources to {destination}')
    if locked:
        print(locked)
    if plain_copy is not None:
        print(f'Plain copy for checks, never to deploy: {plain_copy}')
