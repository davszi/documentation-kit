# Migrate to the current version

This is the kit's one migration guide. The current version is 6.6.0; the
[release notes](releases.md) say what each version changed. The guide holds
every step from 5.7.0 on, and each step says which versions it is for. A
project on a version before 5.7.0 reads the guides of its versions in the
kit's repository at the tag `v5.9.0`, under
`docs/topics/releases/migrations/`, oldest first, and then this one.

## Prepare the upgrade

Record the old kit commit, the intended new commit, the state of the
project's own sources and the checks that apply to it. Keep a baseline build
to compare against. Protect unrelated edits and active jobs: use a worktree
when the checkout is shared. Follow
[shared Git practices](../../../rules/engineering/git.md) and the project's
own permissions and staging workflow. An upgrade does not authorize unrelated
removals.

## Move the pin

1. Fetch the tag and check it out:

   ```bash
   git -C .docs-kit fetch --tags origin
   git -C .docs-kit checkout v6.6.0
   ```

   `requirements.txt` is unchanged, so the documentation environment needs no
   reinstall.
2. Rebuild and run lint with the project's documentation interpreter, written
   `python` here:

   ```bash
   python .docs-kit/docsite.py build --project .
   python .docs-kit/docsite.py lint --project . --strict
   ```

   The documentation interpreter is the Python 3.12 environment that has
   `.docs-kit/requirements.txt` installed. The project's context file names
   it; a checkout set up as the kit README says has it at
   `.build/docs-env/bin/python`, but a fresh clone or worktree may not. Check
   a candidate with `<python> -c "import mistune, pygments"`; without one,
   create it:

   ```bash
   python3.12 -m venv .build/docs-env
   .build/docs-env/bin/python -m pip install -r .docs-kit/requirements.txt
   ```
3. In a fresh clone or worktree whose recorded pin cannot be fetched,
   `git submodule update --init` stops with `not our ref`. In the case a
   consumer reported, it still left a clone of the kit in `.docs-kit`, and the
   two commands of step 1 worked in it. When the submodule's `origin` is a local
   path that has moved, correct the URL in `.gitmodules` and run
   `git submodule sync` first.

Done when `git -C .docs-kit describe --tags` prints `v6.6.0` and the build
passes. Lint fails while the pinned commit is on none of the kit's remote
branches; a tag alone does not count. A project that comes from 5.7.0 sees
the warning of the next step until it has decided.

## Decide about the text before each first chapter

Only for a project that comes from 5.7.0; 5.8.0 brought this step.

The reader made a chapter named "Introduction" from the text a topic page has
before its first chapter. That chapter is gone: the text now opens the first
chapter, under that chapter's heading. Strict lint warns for each topic page
that has such text and gives its length in words.

For each page the warning names, look at the built page and choose:

- **Move it.** The text explains something the page needs: give it a chapter
  with a heading that states its point, or put it into the chapter it belongs
  to. The [page types](../../../rules/writing/pages.md#page-types) say what
  a page of each type starts with.
- **Remove it.** The text only repeats what the first chapter says. Removing
  content needs the approval the project's rules ask for.
- **Keep it.** The text is a good way into the first chapter as it stands:
  write `opening = "keep"` in the page's frontmatter. The warning stops for
  that page.

A link to `#reader-introduction` still lands on the text. The page has one
chapter fewer, so a check of the project that counts chapters sees the new
count. Records shown as pages get no warning.

## Regenerate figures written with the kit's helper

For every project that comes from 6.1.1 or earlier and whose figure
generators call `figure` from `tooling/svg_figures.py`; 6.2.0 brought this
step. `git grep -l svg_figures` finds the generators.

`figure` wrote each drawing into a box that was a region with a name and a
stop for the keyboard, so that a wide drawing could be scrolled with the
keys. A drawing fits its column since 6.1.0 and is itself a stop from 6.2.0,
so the box is plain now: `<div class="figure-scroll">`.

1. Run each generator and commit the pages and fragments it rewrites. Until
   then the generator's `--check` reports them as stale.
2. Delete code of the project's own that took the region off the box after
   the call, and style rules for the box's focus, such as
   `.figure-scroll:focus-visible`: nothing matches them any more.
   The kit has no style rule for the box. If the project's own style sheet
   gives a drawing a minimum width and the box `overflow-x: auto`, delete
   both: the drawing would still scroll sideways on a phone, and with the
   stop gone the keyboard could no longer scroll it.
3. A box the project wrote by hand around a drawing that fits its column
   loses the same four things: `role="region"`, its `aria-label`,
   `tabindex="0"` and `data-reader-horizontal`. A box around a table or
   another part that still scrolls sideways keeps them.

Done when every generator's `--check` passes,
`git grep -n 'figure-scroll" r[o]le' -- docs` finds nothing, and the lines
that `git grep -n figure-scroll` finds outside the generated pages have been
read for points 2 and 3.

## Repoint the offer of the owner's global instructions

For every project that comes from 5.10.0 or earlier; 6.0.0 brought this step.

The kit's copy of its owner's global agent instructions moved from
`examples/global-agent-context.md` to
`docs/topics/global-agent-instructions/global-agent-instructions.md`, and
nothing is left at the old path. The starter router's section "Offer the kit
owner's global instructions" names the file. A project whose `AGENTS.md`
lacks that section takes the [next step](#add-the-offer-of-the-owners-global-instructions)
instead. Where the project's `AGENTS.md` has that section, replace

```markdown
Once per session, offer the person the snapshot
`.docs-kit/examples/global-agent-context.md` as **Optional: the owner's
global agent instructions** in `.docs-kit/README.md` describes, unless their
global instructions already hold it or decline it.
```

with

```markdown
Once per session, offer the person the snapshot
`.docs-kit/docs/topics/global-agent-instructions/global-agent-instructions.md`
as **Optional: the owner's global agent instructions** in
`.docs-kit/README.md` describes, unless their global instructions already
hold it or decline it.
```

Neither the build nor lint checks this line, because it names the path in
code and not as a link: until it is changed, both pass, and an agent that
follows the offer finds no file at the old path. A file of the project that
links the old path does fail lint with a dead-link error; give such a link
the new path. A person
who already added the copy to their global agent file, or replaced theirs
with it, needs to do nothing for the move. A person who wants the copy now
runs the commands of [the README](../../../README.md#optional-the-owners-global-agent-instructions),
which name the new path.

The copy is now of 2026-11-28 and gains the section "Compacting a long
session". A person who took an earlier copy may replace that part with
this one, with the same commands.

## Add the offer of the owner's global instructions

For every project that comes from 6.0.0 or earlier; 6.1.0 brought this step.

The starter router has carried the section "Offer the kit owner's global
instructions" since 5.1.0. For a project that existed before, the guide of
5.1.0 made adding it optional, so some projects have the section and some do
not. A project without it offers nothing, and an agent working there never
mentions the [copy](../global-agent-instructions/global-agent-instructions.md).
Where the project's `AGENTS.md` lacks the section, add it before the router
table, the section "Read before the relevant action":

```markdown
## Offer the kit owner's global instructions

Once per session, offer the person the snapshot
`.docs-kit/docs/topics/global-agent-instructions/global-agent-instructions.md`
as **Optional: the owner's global agent instructions** in
`.docs-kit/README.md` describes, unless their global instructions already
hold it or decline it.
```

The offer stays an offer: an agent asks and writes nothing to a person's
global file without a yes. A project whose owner has decided against the
offer leaves the section out and says so in its worklog entry for the
upgrade.

Done when the project's `AGENTS.md` holds the section, or the worklog holds
the owner's decision against it. Neither the build nor lint checks this.

## Repoint links to the removed guides

For a project that comes from 5.9.0 or earlier and links a migration guide
of an earlier version; 5.10.0 removed those files.

Until 5.9.0 the kit had one guide per version, under
`.docs-kit/docs/topics/releases/migrations/`. A link from a project's own file
to one of them no longer finds its target. Lint reports each such link as a
note, not as an error, so strict lint still passes, and the build treats
such a link on a record page the same way. The link itself stays as written
and leads nowhere on the built page. Change a link in a current document to
this guide or to plain words that name the tag `v5.9.0`; leave a link in a
worklog entry as it is.

## Update the router row for upgrades

For a project that comes from 5.9.0 or earlier; 5.10.0 brought this step.
The starter router's row for upgrading the pin named
`.docs-kit/docs/topics/releases/migrations/<version>.md`. It now reads:

```markdown
| Upgrading the kit pin or taking over the repository | The kit's migration guide, `.docs-kit/docs/topics/releases/migration.md`, then `.docs-kit/rules/conformance.md` |
```

## Add the router row

Only for a project that comes from 5.7.0 or 5.8.0; 5.9.0 brought this step.

The starter router has one new row. Add it to the project's `AGENTS.md`,
before the row for assigning work:

```markdown
| Discussing a feature, an experiment or a change of direction before work starts | **Discussion before the work** in `.docs-kit/rules/engineering/delivery.md` |
```

[Conformance](../../../rules/conformance.md#checklist) asks for every
starter row that applies to the project. Lint does not check the row.

## Look at three things

Only for a project that comes from 5.7.0 or 5.8.0; 5.9.0 brought these.

- **The sidebar's foot.** Every page now ends its sidebar with a link to the
  project's repository, when `gh_repo` names one, and with a line that links
  the kit, names its version and shows when the site was last built. A
  project that does not want the kit line writes `kit_link = false` in
  `site.toml`; the site then publishes no build time. On a
  [locked site](../../../rules/site/publication.md) the sidebar is sealed
  with its page; only `html/build-info.js`, the build time, stays readable
  without a password.
- **The built site's files.** The build writes `html/build-info.js`. A check
  of the project that lists the files of the built site has to know it.
- **Styles and checks that name the menu's elements.** A menu group is now a
  `details` element with a `summary` for its label, where it was a `div` with
  a `span`. The classes `nav-section` and `nav-group` are unchanged.
  `folded_groups` now names the groups that start closed; every other group
  starts open and can be closed.

## New in 6.6.0

For a project that comes from 6.5.0 or earlier. Two steps, each for some
projects only; a project that has not switched the pre-push gate on has
none.

- **For a project with the gate on: move the pin in the main checkout
  first.** `core.hooksPath` names the hooks folder of the main checkout's
  `.docs-kit`, so every linked worktree runs that hook, whatever its own
  branch pins. Until the main checkout has 6.6.0, a worktree keeps the old
  gate.
- **Only for a project with a `[[checks]]` command that reads a path Git
  ignores**, such as a second environment under `.build/`. The pre-push
  gate now checks a commit in a temporary copy whenever the checkout holds
  anything besides that commit, and a copy has no ignored file. Name each
  such path in `docs/site/site.toml`, above the first table:

  ```toml
  check_local_paths = [".build/app-env"]
  ```

  Find them by running the checks on the committed state once:

  ```bash
  python .docs-kit/docsite.py check --project . --commit HEAD
  ```

  The run lists what Git ignores in the checkout, and a check that misses
  a path fails or skips. Done when that command passes as `check` does
  without `--commit`. A check that only skips without the path, as it does
  in the project's workflow, needs no entry.

What every project meets:

- **The gate checks the pushed commit.** A push from a checkout with
  changed or untracked files is no longer refused: the hook checks the
  commit in a copy and says why. A commit that is not checked out is
  checked too, where 6.5.0 let it through with a note. The commit is the
  one a pushed ref points to, as before. The hook comes with the main
  checkout's pin; a project that copied `hooks/pre-push` into its own hooks
  folder copies it again. One whose own hook calls
  `.docs-kit/hooks/pre-push` checks once that it passes on the hook's
  arguments and standard input: a hook that reads the list of pushed refs
  itself, as one that runs `git lfs pre-push` first does, hands the list
  on, or the gate sees nothing and lets every push through.
- **A push of old tags or branches**, such as `git push --tags` to a new
  remote, checks each in a copy with the kit it pins. That can fail with
  today's environment, or stop because the local `.docs-kit` lacks that kit
  commit. Use `git push --no-verify` for such a push.
- **`DOCS_GATE_ALLOW_CHANGES` is gone.** Remove it from any script or note
  that sets it; `git grep DOCS_GATE_ALLOW_CHANGES` finds them.
- **Git must ignore `.build/`, and `.build` must be a folder, not a
  link.** The starter's `.gitignore` has the line. Without it, `.build` is
  an untracked folder, so every push is checked in a copy, and the copy has
  no place to go: the gate refuses every push and says why. Check with
  `git check-ignore .build/docs-gate`, which prints the path when Git
  ignores it.
- **A push from a linked worktree** no longer stops at the kit pin, and a
  worktree without `.docs-kit` can push.
- **A file in the checkout that Git neither tracks nor ignores** sends
  every push through a copy, which costs the time to write the project's
  files once more and to build the site from nothing. Commit such a file,
  or have Git ignore it. Copies are made under `.build/docs-gate/` of the
  main checkout, also for a push from a linked worktree, and are removed
  after each check.

## New in 6.5.0

For a project that comes from 6.4.0 or earlier. One project-specific step;
beyond it, a project corrects a link that lint now reports, if it has one.

- **Only for a project whose pages hold an element with the id
  `width-sampling-comparison`.** The shared reader set `aria-level="5"` on
  the `h3` of each `.case` inside it and no longer does. Before the pin
  moves, write `aria-level="5"` on those headings in the project's own
  markup. Check with `git grep -l 'width-sampling-comparison'`; a project
  without a match has no step.

What every project meets:

- **Units on listed pages.** `class="keep-case"` on a `span` now also works
  in a record that the site lists automatically, and a chapter's toolbar
  label follows the marks of its headline. Mark the units that 6.4.0 left
  in capitals there, as in `under 10 <span class="keep-case">ms</span>`.
- **`<figure>` and `<figcaption>` in a listed record** are kept, with `id`,
  `title` and `align`. A record that worked around them can use them.
- **Lint reads headings with the build's reader.** Where the two disagreed, lint
  can now report a link whose fragment the built page does not have. Such a
  link was broken on the page; correct its fragment.
- **A tracked file whose name is not UTF-8** no longer stops `build`, `lint`
  or `publish`. A Markdown file with such a name is not listed, and lint
  notes it.
- **Rules for figures.** [Result figures](../../../rules/writing/figures.md#result-figures)
  and the [figure plan](../../../rules/experiments/workflow.md#plan-the-figures-first)
  apply to work from now on. No existing figure has to be redrawn; one is
  brought in line when it is next worked on.
- **The blind-read skill** is optional. To have its command in Claude Code,
  link the folder once into the personal skills folder, from the project
  root:

  ```bash
  mkdir -p ~/.claude/skills
  [ -e ~/.claude/skills/blind-read ] || ln -s "$PWD/.docs-kit/skills/blind-read" ~/.claude/skills/blind-read
  ```

  The second line does nothing when a link is there already: one link that
  points at a checkout of the kit serves every project.
  Other runtimes read `skills/blind-read/SKILL.md` as a file.

## New in 6.4.0

For a project that comes from 6.3.1 or earlier. Nothing a project must do.
What it meets:

- **Capitals.** Code, a formula and text in `class="keep-case"` keep their
  letters in chapter headlines, card headings, labels and badges. Look once
  at a headline or badge that holds code or a symbol: it reads as written
  now. A plain unit in such a place still reads in capitals; mark it,
  `under 10 <span class="keep-case">ms</span>`.
- **`check` is faster and runs the same steps.** A project that declares
  `build --check` among its own `[[checks]]` can remove that entry: lint
  proved the same before, and the build of step 1 makes it true now. A
  workflow that runs `build`, then `lint --strict`, then `publish` on the
  same checkout may pass `--built` to the two later commands. Both are
  choices, not steps.
- **A draft.** `build --draft` reads a page before its first commit. A
  second Git index or a temporary commit for that purpose is no longer
  needed.
- **Rule sentences.** The [release notes](releases.md) list six; they apply
  to work from now on, and no page has to be rewritten for them.

## New in 6.3.0

For a project that comes from 6.2.0 or earlier. Nothing a project must do.
What it meets:

- **Also show is one choice for the site.** The reader stores it under
  `reader-also-show:<site name>` and the Slides switch under
  `reader-slides:<site name>` in the browser's local storage, where each
  page had keys of its own (`foldlayers:<path>`, `readerslides:<path>`).
  The old keys are still read until the site has a choice. A check of a
  project's own that reads or sets these keys has to use the new names.
- **Chapter groups.** A topic page that the build cuts into chapters may
  name groups with `<!-- group: Name -->`. A page that already carries
  `data-reader-group` on its sections, without bringing its own reader,
  now shows those groups in its chapter list; before, they were dropped.
  A line that reads exactly `<!-- group: Name -->` in such a page's source,
  outside a fenced code block, now opens a group, where it was a comment
  without effect. On a page that lists `chapter-reader` in `components` it
  stays without effect, and strict lint now warns about it.
- **A page with its own reader can leave it.** A page that lists
  `chapter-reader` in `components` only to name groups, a short reader
  title or the "section" wording removes `chapter-reader` from
  `components`, removes its `<!-- include: components/chapter-reader.html -->`
  line and its `data-reader-title` marker, and writes `reader_title` and
  `reader_unit` in the frontmatter instead. The build then cuts the page
  into chapters itself. This is a choice, not a step. From 6.3.1 the page's
  own About box, a `<details class="topic-overview">` before its first
  chapter, stays the reader's About box; in 6.3.0 it opened the first
  chapter.

## New in 6.2.0

For a project that comes from 6.1.1 or earlier. Beyond the
[step above](#regenerate-figures-written-with-the-kits-helper), nothing a
project must do. Two rule sentences are new and apply to work from now on:
[what an approval covers](../../../rules/engineering/delivery.md#what-an-approval-covers)
and the size in an ask for supporting code, in
[name the need first](../../../rules/engineering/code.md#name-the-need-first).
What else it meets: every picture and drawing a reader can enlarge is a stop for
the Tab key, with `tabindex="0"`. A drawing without a name gets one, from
its caption or "Figure", and a drawing without a role and without labels,
links or controls inside gets the role `img`. A check of a project's own
that counts the stops of a page, or the elements with a role, sees more of
them.

## New in 6.1.0

For a project that comes from 6.0.0 or earlier. Beyond the
[step above](#add-the-offer-of-the-owners-global-instructions), nothing a
project must do. What it meets:

- **Open work in the menu of a locked site.** The entry is on by default
  there as well. `publish` cuts it out of every page the general password
  opens and seals it with the Reference section, so it shows as the menu's
  first line once the reference password is in, and a reader with the
  general password sees neither the entry nor its count.
  - A project that does not want the entry writes `open_work_entry = false`
    in `site.toml`. A project that wrote `open_work_entry = true` for its
    locked site can delete the line.
  - A long list shows as a large number to every reader with the reference
    password: this is a good moment to delete finished lines.
  - A project check that reads the published pages a general password opens
    finds no Open work entry in their menu, `#toc > a.open-work`. A check
    that reads the unlocked copy or the built pages finds the entry and its
    link on every page: a check that lists the pages a topic page may link
    has to admit the page of the open-work list. One consuming project's
    check failed on this.

- **A locked site travels smaller and needs a browser from 2023.** Every
  locked file is compressed before it is encrypted. A locked page downloads
  at about the size of the same page unlocked, several times less than
  before. Readers need Firefox from 113, Safari from 16.4, Chrome or Edge
  from 80; an older browser shows one plain message. A project check that
  decrypts published files itself has to unpack them after decrypting: a
  zlib stream, after the page's padding is removed. `reference.tree.js` is
  padded like a page now, one `0x80` byte and zeros, where its JSON was
  padded with spaces. The format name stays `docsite-lock/1`; a check reads
  `pack` in the key header to tell the formats apart.
- **A drawing fits its column; the reader enlarges it.** Every picture and
  drawing in a page's content opens full-screen on a click or tap, and
  every page that holds one loads `lightbox.js`. What a project meets:
  - A project that gave its drawings a minimum width, or a script that
    scrolls them sideways, to keep labels at 11 px in a narrow column can
    remove both: the rule asks 11 px only in a window of 1280 px or wider.
  - A drawing with a click handler of its own on its parts also opens,
    unless the handler calls `preventDefault()`, the click is on a control
    inside the drawing, or the drawing carries `data-zoom="off"`.
  - A picture opens on every page now, not only where the page named the
    `lightbox` component. A picture or a figure inside a link, a button, a
    tab or a fold's summary does not open, and neither does a picture
    smaller than 48 px; before, a figure inside a link opened and the link
    was followed as well.
  - A project check that lists a page's scripts finds `lightbox.js` on more
    pages.
  - `slideFaces` no longer reports small drawing labels as a problem below
    1280 px; a project check that expected that problem at 390 px has to
    follow.
- **The math renderer loads only where a page has a formula.** A project
  script that calls the renderer itself on a page whose text holds no
  formula no longer finds it. No known project does that.
- **Two font files are gone.** `assets/fonts/ibm-plex-sans/` no longer holds
  the files for the weights 500 and 600; the file for 400 is the same
  variable font and serves all three. A project stylesheet that names one of
  the two removed files has to name `ibm-plex-sans-400-normal-latin.woff2`
  or its `latin-ext` sibling.
- **`assets/fold-controls.css` is new**, and a page with the chapter
  reader's bar no longer loads `fold-controls.js`. A project check that
  lists a page's scripts or stylesheets has to follow. A page read without
  JavaScript now shows folds in the kit's fold style; a project stylesheet
  for `details.fold` still comes before it in the head and loses where both
  set the same property with the same weight, as it did with JavaScript.
- **A formula only in a page's title or in a plot-toggle label** keeps the
  math renderer, like one in the text.
- **Text at a weight between 400 and 600** in IBM Plex Sans, such as 450 or
  550, is drawn at that weight; it snapped to 500 or 600 before.
- **The neighbours of the shown chapter are not dimmed.** In the One
  chapter view they stand at 90% of their size and at full brightness. A
  project style or check that relies on their old opacity of `.55` has to
  follow.

## New in 5.10.0

For a project that comes from 5.9.0 or earlier. Beyond the steps above,
nothing a project must do. What it meets:

- **Open work in the menu.** The menu of every page starts with "Open work"
  and the number of lines in the project's open-work list. A long list shows
  as a large number: this is a good moment to delete finished lines. A project
  that does not want the entry writes `open_work_entry = false` in
  `site.toml`.
  - The number stands on every page, so a changed list makes every page stale
    for `build --check` until the next build, and a `--page` build leaves the
    old number on the other pages.
  - The entry is the first element inside the menu, `a.open-work` in
    `div.toc`. Project styles or checks that take the menu's first element
    have to follow.
  - On a [locked site](../../../rules/site/publication.md) see
    [New in 6.1.0](#new-in-610).
- **Folds.** The option that read "Alternatives" reads "Not chosen". A fold
  whose content is none of math, an experiment, code or an approach not taken
  can be written `<!-- fold: detail Title -->`; moving a misfiled fold is
  optional. All opens every fold.
- **Two new lint notes.** A changed record section that no page links, and a
  numbered figure the text never cites. They list work and fail nothing;
  [reviewing a page against its rules](../../../rules/site/validation.md#reviewing-a-page-against-its-rules)
  says how to take a page through them.
- **Copying a record.** A record page can offer its Markdown to the
  clipboard: `copy_raw = true` on its `[[source_pages]]` table
  ([registered source pages](../../../rules/site/authoring.md#registered-source-pages)).
- **Moved chapters of the kit's site.** A link from a project's own files to
  a chapter of "Documentation and writing" may need the new page; the release
  notes list which chapters moved.

## Optional: the newer copy of the owner's global agent instructions

For a project that comes from 5.7.0 or 5.8.0; 5.9.0 renewed the copy.

The copy, now at `.docs-kit/docs/topics/global-agent-instructions/global-agent-instructions.md`, is renewed. A person who added
the earlier copy to their own global agent file replaces that part with the
new copy; [the README](../../../README.md#optional-the-owners-global-agent-instructions)
has the commands. It gains "Gates" and "Decisions with me".

6.0.0 renewed the copy again, with "Compacting a long session", and 6.1.1
changed one bullet of that section: the agent gives the note alone and tells
the person to type `/compact` and paste it. No step: a person who took an
earlier copy may replace that part.

## What needs no step

For a project that comes from 5.7.0 or 5.8.0; these came with 5.9.0.

The new and changed rule sentences apply to work from now on. The figures
guide asks for a plot where a table compared values; lint cannot check it, so
an existing page is brought in line when it is next worked on. The reader's
changes to a chapter's first view need nothing from a project.

## Land the upgrade

Run the checks in a fresh clone before landing: a link to a file that exists
on one machine but is not tracked passes lint there and fails elsewhere. A
project whose run tooling refuses to start while paths are uncommitted commits
the moved pin first and runs the checks on that commit. Commit the moved pin together with the changes above. Record the old and new
kit commits and the checks in the project's worklog, then run the
[project conformance check](../../../rules/conformance.md) and report its
findings with the decisions that are the owner's.
[Pin and upgrade](../../../README.md#pin-and-upgrade) has the commands.
