# Kit reference website

The kit publishes its own reference website with the same renderer, theme and
components that consumers use. Readers can learn the toolkit, read the shared
practices, inspect releases and follow migration guides in rendered HTML.
Every detailed guide keeps one editable Markdown source.

## Structure and sources

The site follows the kit's own split between records and pages. Guides in
`rules/`, the README, release notes and the kit's records are **records**: agents
read them as Markdown, and the site renders each whole from its canonical file
through a `[[source_pages]]` entry as a plain reference page with a source line.
**Pages for people** are hand-written topic pages in the chapter reader that
explain those records and link into them. A record is never rewritten for the
reader; when a page and its record disagree, the record wins and the page is
corrected.

[`docs/site/site.toml`](../../site/site.toml) is the registry: `[[nav]]`
tables give the navigation and `[[source_pages]]` tables map records to routes.

| Page for people | Source | Explains |
|---|---|---|
| Home | [`home/index.md`](../home/index.md) | The kit's story in figures: one kit shared by many projects, a rule read before its action, record, page and chapter, the path of work, a finished chapter, the four practice areas, and route cards to every page |
| Discuss, build, record | [`discuss-build-record/index.md`](../discuss-build-record/index.md) | What a record, a page and a chapter are, and the path of work from discussion through the person's yes, the build and the record to the closed open item, with an experiment's extra gates |
| Get started | [`getting-started/index.md`](../getting-started/index.md) | Setup in three commands, the files the starter writes and the adoption routes |
| Build a site | [`build-a-site/index.md`](../build-a-site/index.md) | How the build works, writing a topic page, the reader, figures and slides, publishing existing Markdown, and every command from build to upgrade |
| Global agent instructions | [`global-agent-instructions/index.md`](../global-agent-instructions/index.md) | The owner's global agent instructions, [`global-agent-instructions.md`](../global-agent-instructions/global-agent-instructions.md), and the README section that offers them: what such a file does that a project rule cannot, what this one holds, one of its instructions from problem to wording, how a person takes it and its limits. The full text is the registered source page `global-agent-instructions-text.html`, with the copy button |
| Engineering | [`engineering-practices/index.md`](../engineering-practices/index.md) | The six engineering guides |
| Records and documents | [`documentation-practices/index.md`](../documentation-practices/index.md) | The documentation system and writing records |
| Writing pages | [`writing-practices/index.md`](../writing-practices/index.md) | The page guides: page design, explanations, figures, math and code |
| Experiments | [`experiments/index.md`](../experiments/index.md) | The experiment workflow and verification guides |
| Approval that failed open | [`approval-failed-open/index.md`](../approval-failed-open/index.md) | Its record: how supporting code piled up in ADP and which kit rules answer each pile |

The navigation lists these pages and, in a Releases group, the release notes
and migration guides. Every registered record, including the rule guides,
README and kit-development records, appears in the sidebar's **Reference**
section: README is pinned at its top, and a **Browse by folder** tree lists every
record. Besides the `[[source_pages]]` tables, the tree holds what the
[automatic reference listing](../../../rules/site/authoring.md#automatic-reference-listing)
adds: the tracked Markdown files under `docs/`, such as the worklog and open
work, and `AGENTS.md` and `THIRD_PARTY.md`, which `reference_roots` names.
`CLAUDE.md`, which only points agents at `AGENTS.md`, and the starter's sample
record under `examples/` are in no entry and so are not listed.

The site sets `chapter_reader = true`; records keep the registry default
`reader = false`. Topic pages use the shared `home.css` and
`build-sheet.css` blocks. The home page and Discuss, build, record share two
figures, record, page and chapter, and the path of work: their markup is in
`docs/site/fragments/kit-story/` and their styles in
`docs/site/assets/kit-story.css`. The home page adds its own layout in
`home/home-story.css` and composes its route cards by hand, with one card for
the release notes and migration guides. One more page adds its own stylesheet:
[Approval that failed open](../approval-failed-open/index.md) loads
`approval-failed-open/approval-failed-open.css` for the wide and upright
versions of its generated figures and for the marks of measured statements,
the developer's words and interpretation. Its figures are fragments under
`docs/site/fragments/approval-failed-open/`, written by the generator beside
its record. The home page is
reader-free, with `toc = []`.

## Build and preview

Build from the kit root with `python docsite.py build --project .`; the output
is `.build/docs/`. [Project context](../../KIT_CONTEXT.md) lists the full
check sequence, which builds and lints this site beside the starter.

## Hosting

The site is public on GitHub Pages at <https://davszi.github.io/documentation-kit/>,
decided by the owner on 2026-11-09. On every push to `main`,
`.github/workflows/pages.yml` runs two jobs. The first has no deploy rights: it
runs `tests/run_checks.sh` with the browser suites required, builds the site,
runs strict lint and uploads `.build/docs`. The second only deploys what the
first uploaded. A failed check publishes nothing. The repository is public, so
source and edit links work for every reader.
