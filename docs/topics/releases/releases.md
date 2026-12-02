# Releases and upgrades

The kit's version is in [`VERSION`](../../../VERSION); each release is tagged `v<version>`.
A consuming project pins an exact commit or tag and upgrades deliberately, following
[Pin and upgrade](../../../README.md#pin-and-upgrade). This record lists what each
release changes for consumers and how to move to it. Chronology stays in the
[worklog](../../KIT_WORKLOG.md); consumer adoption status stays in each consuming project.

The kit keeps one [migration guide](migration.md), at a fixed address. The
guides of earlier versions, which the notes below name, are in the kit's
repository at the tag `v5.9.0`, under `docs/topics/releases/migrations/`.

## What a version number promises

The [stable and provisional interfaces](#100--first-stable-version) list what a
project may rely on. From 3.0.0 the version number means this:

- A **major** release removes or renames a stable interface, including a
  section anchor under `rules/`, or adds a lint error or build failure that
  stops a project that passed before. A major release also changes a default
  so that a site publishes content it did not publish before.
- A **minor** release adds to the stable interfaces. It may also add lint
  warnings, which fail `--strict`, change how the shared theme looks, and change
  or remove a provisional interface.
- A **patch** release corrects a defect or relaxes a check. A project that
  passed before still passes, and it needs no migration step.

A check that is corrected to report what is already broken on the built
page, such as a link to a fragment the page does not have, does not make a
release major. The release notes name the corrected check, and the release
is minor, not a patch, because a project can meet a new error.

The release notes list every such change, and the version's migration guide
gives the step for each. A minor upgrade can therefore need work: the
[project conformance check](../../../rules/conformance.md) runs strict lint and
shows the new warnings.

## 6.6.0 — the pre-push gate checks the commit that is pushed

6.6.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it adds
an option to `check` and a setting, changes what the opt-in pre-push gate
does and corrects one defect of it. A project that passed `check` before
still passes it, unless its kit pin is not published and the check ran
with Git's variables `GIT_DIR` and `GIT_WORK_TREE` set. What the hook does,
beyond its path, is no stable interface, and the gate can refuse a push
that 6.5.0 let through: of a commit that is not checked out and fails its
checks; from a checkout with other files in it when the checks read a path
that Git ignores; from a project where Git does not ignore `.build/` or
where `.build` is a link; and of old tags or branches.
[New in 6.6.0](migration.md#new-in-660) has the steps and says what every
project meets.

The pre-push gate:

- **It checks the commit that is pushed.** Up to 6.5.0 the hook checked
  the checked-out files. It refused a push while a tracked file had an
  uncommitted change, so one session's files stopped another session's push
  in a shared checkout, and it only said so when the pushed commit was not
  the checked-out one, so such a commit went out unchecked. The hook now
  checks the checked-out files when the checkout holds the pushed commit
  and nothing else that Git does not ignore: no changed and no untracked
  file. Otherwise it checks the commit in a temporary copy and removes the
  copy afterwards. The commit is the one a pushed ref points to; the
  commits below it are not checked, as before. A push of several refs
  checks each commit once, a tag as the commit it names, and stops at the
  first that fails.
- **Removed:** the variable `DOCS_GATE_ALLOW_CHANGES`, which made the hook
  check a checkout with uncommitted changes as it was. The hook no longer
  reads it.
- **Corrected: a push from a linked worktree.** There the gate stopped
  with "kit pin … in .docs-kit is on no remote branch of the kit" and
  named the project's commit. Git hands a hook in a linked worktree the
  variable `GIT_DIR`, and the check of the kit's pin followed it to the
  project. The hook now drops the variables with which Git names the
  repository, when the checkout's folder alone leads to that repository,
  and the pin check runs without them. With `GIT_DIR` and
  `GIT_WORK_TREE` both set, the pin check had skipped itself, so a pin that
  is not published passed; it is reported now.
- **A linked worktree without `.docs-kit` can push.** Its commit is
  checked in a copy, with the kit the commit pins, taken from the main
  checkout's `.docs-kit` repository.

Commands and settings:

- **New option `check --commit <revision>`.** It runs a project's checks on
  that commit instead of the checked-out files: a detached worktree of the
  commit under `.build/docs-gate/`, the kit that the commit pins taken from
  the local `.docs-kit` repository without a fetch, the checks in that
  copy, and the copy removed afterwards, also after a failure or an
  interrupt. The next run removes the copy of a run that was killed. Git
  must ignore `.build/`, as the starter's `.gitignore` does, and `.build`
  must be a folder of the checkout, not a link; otherwise the command stops
  and says so. A commit without `docs/site/site.toml`, or whose kit is
  older than 5.2.0 and has no `check` command, has nothing to check and
  passes.
- **New setting `check_local_paths`.** A copy holds what the commit tracks
  and nothing that Git ignores. A project names the ignored paths its
  checks read, such as a second environment, as a top-level list in
  `docs/site/site.toml`; each is linked into the copy from the checkout or
  the main checkout. The run names what the checkout has more than the
  copy.

The option and the setting join the stable interfaces.
[One command and a pre-push gate](../../../rules/site/validation.md#one-command-and-a-pre-push-gate)
has the rule.

## 6.5.0 — result figures and a figure plan, marks on listed pages, one reader of headings

6.5.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it adds
rules and a skill, admits one class and two tags on automatically listed
pages, and corrects four defects. One correction makes a check stricter:
lint can report a link to a fragment that the built page does not have and
that it accepted before. The rule linked above says since this release that
such a corrected check does not make a release major; the owner decided so
on 2026-12-02. It removes one line of the shared reader that served a single
project's figure. [New in 6.5.0](migration.md#new-in-650) has the one step
that follows from that and says what every project meets.

Rules, for work from now on:

- [Result figures](../../../rules/writing/figures.md#result-figures): a
  figure that shows measured values shows every run, single values while a
  group holds fewer than 10, a named spread, a bar from zero, a cut axis
  with its values in the caption, one scale across compared panels or a
  caption that says they differ, a labelled logarithmic axis and the raw
  values behind a smoothed curve; its claim quotes the record.
- [Plan the figures first](../../../rules/experiments/workflow.md#plan-the-figures-first):
  an experiment names its result figures before it runs, and a figure added
  or changed afterwards says "made after the results". An exploratory
  experiment that cannot name its figures yet plans none.
  [Keep experiments small](../../../rules/experiments/workflow.md#keep-experiments-small)
  excepts that plan by name.
- [Blind read of a result figure](../../../rules/site/validation.md#blind-read-of-a-result-figure):
  a reader who does not know the claim says what a figure shows, and the
  answer is compared with the record's numbers. It is optional: an agent
  may offer it, and only the person starts it. Its steps are the kit's first
  skill, `skills/blind-read/SKILL.md`.

Automatically listed pages:

- **The keep-case mark works there.** 6.4.0 said marked text keeps its
  letters on every page; a listed page dropped the class. A `span` now keeps
  `class="keep-case"` when that word is the whole value. Every other class
  is dropped as before.
- **`<figure>` and `<figcaption>` are kept**, with `id`, `title` and
  `align`. `<picture>`, `<source>` and `<center>` still show as text.
- **A file whose name is not UTF-8** is not listed, and lint notes it;
  where lint runs with `--built`, `build --notes` prints the note.

The reader:

- **A chapter's toolbar label carries the marks of its headline**, so a
  marked unit reads the same in both. A label that differs from its
  headline stays plain text.
- **Removed:** the reader set `aria-level="5"` on
  `#width-sampling-comparison .case h3`. The line named one project's
  figure; that project carries the level in its own markup.

Build, lint and the record notes:

- **One reader of headings.** Lint's anchor list, the record notes and the
  page numbers read headings with the build's reader, so `lint` now needs
  Mistune, which `requirements.txt` already holds. They agree with the
  build on a setext heading, a heading indented or inside a quote, a list
  or an HTML block, a heading that holds a link and a heading inside a
  comment, and the record notes number a chapter past the ids of the page's
  whole shell. Lint can therefore report a fragment that the built page
  does not have and that it accepted before. The build's ids are unchanged.
- **A tracked file whose name is not UTF-8** stopped `build`, `lint` and
  `publish` with `UnicodeDecodeError`. Every read of Git's file list now keeps or
  skips such a name, and `docsite.py` prints it as an escape.

The kit's own checks: a test scans the theme for every id its scripts look
up and holds the list of protected ids against it, and the page-lock suite
forces a page to be decrypted before its lock page has loaded.
[Known open after 5.0.0](../../open/known-open-after-5.0.0.md) lists what
stays open.

## 6.4.0 — one render per check, a draft build, capitals that leave code alone

6.4.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it adds
options to three commands, changes how the shared theme sets capitals and
adds rule sentences. A project has nothing it must do;
[New in 6.4.0](migration.md#new-in-640) says what it meets.

The check:

- **`check` renders the site once.** It rendered it up to three times: its
  build, the render inside lint that proves the built site current, and the
  build inside the trial publish. On one project whose site has 373 built
  pages the three kit steps took 277 s and take 144 s now. `check` passes three new options to
  do it, and each command run alone behaves as before.
- **`lint --built`** skips the render that proves the built site current.
  It is for a run right after `build`, from the same sources.
- **`publish --built`** exports the site as it is built and does not build
  first.
- Both fail without a built site, and both refuse a site built with
  `--draft`: its record says that it is one.
- **`build --notes`** names each tolerated problem of an automatically
  listed reference page, as lint does, in place of their count.
- `check` no longer proves that two renders of the same sources give the
  same bytes; `build --check` after a build still does.

A draft:

- **`build --draft` and `lint --draft`** also read the files Git neither
  tracks nor ignores, so a page can be built and read before its first
  commit. The build ends with a line that says so and lists them, and
  writes `"draft": true` into `site-build.json`. `check` and `publish`
  never run as a draft. The error about an untracked input names the
  option.

The theme:

- **Capitals leave code and formulas alone.** Chapter headlines, card
  headings, labels and badges are set in capitals, and a badge that read
  "ε = 1" showed a capital epsilon. `code`, `kbd`, `samp`, `var`, a formula
  and text in `class="keep-case"` now keep their letters on every page,
  with everything inside them. Plain text is still set in capitals.

Rules, for work from now on:

- [Story and reading layers](../../../rules/writing/explanations.md#story-and-reading-layers):
  on a page that explains a method, purpose takes chapters of its own.
- [Figures and comparisons](../../../rules/writing/figures.md#figures-and-comparisons):
  a figure computed by code checks its claim in its generator; a figure of
  several panels is one image per panel, in a grid that stacks.
- [Page design](../../../rules/writing/pages.md#page-design): a design the
  code does not have yet is marked where it stands.
- [Build-sheet pages](../../../rules/writing/pages.md#build-sheet-pages):
  a unit or a name whose small letters carry meaning is marked `keep-case`.
- [Numbers and staleness](../../../rules/records.md#numbers-and-staleness):
  a ratio shows the two numbers it divides.
- [Mathematical explanation](../../../rules/writing/math.md#mathematical-explanation):
  a formula with break points is broken over lines, in a fold too; a symbol
  is typeset wherever a reader sees it.

## 6.3.1 — a page's own About box stays the About box

6.3.1 is a patch release under
[what a version number promises](#what-a-version-number-promises). It
corrects one defect of 6.3.0, and a project has nothing to do.

6.3.0 said a page that brings its own reader can leave it for the common
way. Four pages of one project did, and each showed its About box at the
top of its first chapter: the build took a `<details class="topic-overview">`
written before the first chapter for opening text, joined it to that
chapter, and put an empty box of its own in the reader's About panel. The
build now uses the page's box as the About box, as the page's own reader
did. Other text before the first chapter still opens that chapter. A box
inside a single styling element around the whole page stays where it is.

## 6.3.0 — one choice of Also show for the site, chapter groups on every page

6.3.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it adds
to the stable interfaces and changes how the shared reader behaves. A
project has nothing it must do; [New in 6.3.0](migration.md#new-in-630)
says what it meets.

Also show:

- **The options are one choice for the whole site.** The switches under
  Also show (Math, Experiments, Code, Not chosen, and All) and the Slides
  switch were remembered per page, so a reader set them again on every
  page. They are now remembered once per site, in the reader and in the
  fold bar of a page without the reader. A fold a reader opened or closed
  by hand is still remembered for its page alone.
- **All switches every kind.** It also opens folds that have no kind.
- **Other pages follow.** A page shown again from the browser's history,
  and a page open in another tab, take the changed choice, and the text
  the reader was looking at keeps its place.
- A choice stored by an earlier version is read until the site has one.
- Two things stay as they are and may surprise: a fold changed by hand on
  one page keeps that state when its kind is switched on at another page,
  and after All, folds without a kind stay open on other pages while every
  offered kind shows as off.

Chapter groups and reader settings:

- **A page names its chapter groups with a marker.** A line
  `<!-- group: Name -->` before a chapter opens a group in the reader's
  chapter list. Until now only a page that brings its own reader could
  name groups, with `data-reader-group` on a section; on every other page
  the build dropped that attribute. The build now keeps it, so a page that
  brought its own reader for the groups can leave it; the
  [migration guide](migration.md#new-in-630) lists the three lines to
  remove. On a page with its own reader the marker has no effect, and
  strict lint warns.
- **Frontmatter `reader_title` and `reader_unit`.** `reader_title` is the
  page's short name in the reader; `reader_unit = "section"` makes the
  reader say sections where it says chapters. Both were settings of a page
  with its own reader only.
- [Authoring paths](../../../rules/site/authoring.md#authoring-paths) and
  the [reader contract](../../../rules/site/reader.md) describe them.

## 6.2.0 — the zoom view from the keyboard and on a phone

6.2.0 is a minor release under
[what a version number promises](#what-a-version-number-promises). It
corrects defects of the zoom view of 6.1.0 and one line of the reader, and
it changes what the figure helper writes, which is why it is not a patch: a
project whose generators call the helper has one
[migration step](migration.md#regenerate-figures-written-with-the-kits-helper).
The helper is a provisional interface, which a minor release may change.
[New in 6.2.0](migration.md#new-in-620) says what else a project meets.

The figure helper: `figure` in `tooling/svg_figures.py` wrote each drawing
into a box that was a region with a name and a stop for the keyboard, for
drawings wide enough to scroll. Since 6.1.0 a drawing fits its column, so
the stop led to nothing that scrolls, and with the stops below a reader
would meet two in a row for one figure. The box is plain now. A page
generated with the helper is stale until its generator runs again.

The zoom view:

- **It could not be opened from the keyboard.** Only a click or a tap
  opened a picture or drawing. Each one a reader can enlarge is now a stop
  for the Tab key; Enter or Space opens it, Tab stays in the view, Esc
  closes it and focus returns to the figure. After a click or a tap, focus
  returns to where it was before, as in 6.1.1. A drawing without a role, and
  without labels, links or controls inside, is given the role `img`; one
  without a name is named by its caption, or "Figure"; each says what Enter
  and Space do. A figure too small to enlarge, not shown, kept from a screen
  reader (`aria-hidden`, an empty `alt`, the role `presentation`) or part of
  a formula has no stop. In the reader the arrow and page keys go on turning
  chapters while a figure has the focus. A carousel stops turning once one
  of its slides has the focus, as it does after a click on one.
- **The hint line and the close button lay over the figure.** A figure as
  high as the window, as most are on a phone held sideways, opened with its
  lower edge under the hint line: 17 px of a square drawing in a window of
  844 by 390 px. A figure that nearly filled the window, such as a tall
  drawing on an upright phone, had the close button over its corner. It now opens between the two. The hint line, half the window
  wide and in two lines on a phone, spans the window, and on a touch screen
  says only what a finger can do. A turned phone or a resized window fits
  the figure again; a change of the window's height alone, as when a
  phone's address bar slides away, keeps what the reader has zoomed to.
- **How far a drawing enlarged depended on its coordinate system.** The
  limit was 40 px per unit of the drawing: in a window 1,600 px wide a chart
  100 units wide stopped at about 2.7 times the size it opened at, one of
  1,200 units at about 32 times. Every figure now goes from a quarter of the size it opened at to 25
  times it.

The drawn parts of a formula, such as a wide root sign, no longer open in
the zoom view.

The zoom view's hidden line of help has the id `lb-how`. It joins the ids
the kit keeps for itself: an automatically listed record that uses it loses
that id on its page, as with the other protected ids.

The reader: in Two chapters, a link or the chapter list can send one column
to another chapter, so that the left column shows chapter 3 and the right
one chapter 2. The stepper named that "3–2 of 8", which reads as a range
that runs backwards. It now says "3 and 2 of 8", as its spoken status did;
two chapters that follow each other keep the dash. The arrangement itself is
unchanged: a chosen chapter goes to the selected column.

Checks added, each seen to fail with its change undone: the reader measures
every slide face before it changes one, the bridges of all faces are in the
page before the first is measured, a chapter that scrolls looks only at its
own face, All chapters looks for the chapter at the top once per frame and a
view chosen before that frame starts from it, a carousel the window does not
show does not turn, and the build loads the formula renderer, the zoom view
and the fold rules only on a page that holds what they serve.
`tests/test_browser_checks.cjs` takes `DOCS_BROWSER=firefox` or `webkit` for
the reviews of the zoom view and of the reader's work; both pass in Firefox
153 and WebKit 26.5 on Linux, as does the page lock's suite. Safari and a
real phone are not tested.

Two rule sentences are new, both decided by the owner on 2026-11-29 from
the questions the [approval record](../approval-failed-open/approval-failed-open.md)
left open.
[What an approval covers](../../../rules/engineering/delivery.md#what-an-approval-covers):
the ask and the work it plainly needs; a tool or module the ask did not name
needs an ask of its own. And in
[name the need first](../../../rules/engineering/code.md#name-the-need-first):
each option for supporting code states its size in files and lines. They
apply to work from now on; lint checks neither.

The kit's records name the person who owns it as "the owner" throughout;
232 places that used a user name are changed, in the worklog as well.

The [open list](../../open/known-open-after-5.0.0.md) lost four points that
projects have since met, and the record of the frozen-record machinery,
which is finished, is deleted; Git keeps it at `5c5a911`.

## 6.1.1 — a drawing's lines keep their width in the zoom view

6.1.1 is a patch release under
[what a version number promises](#what-a-version-number-promises): it
corrects a defect of 6.1.0 and needs no migration step.

The zoom view of 6.1.0 enlarged a drawing as it enlarges a picture, by
stretching it. A drawing whose lines are set to keep their width however
large it is drawn (`vector-effect: non-scaling-stroke`) had them stretched
with it: on a consuming project a slide face's chart with lines of 1 to 4
px opened with lines about 15 times as thick and dots 165 px across. The
zoom view now enlarges a drawing by its own size, so such lines keep their
width as they do on the page; a picture is stretched as before. The defect
was in the capture looked at before 6.1.0 was tagged and was taken for a
true enlargement of a small chart.

The kit's copy of its owner's
[global agent instructions](../global-agent-instructions/global-agent-instructions.md)
changes in one bullet of "Compacting a long session": the agent gives the
note alone and tells the person to type `/compact` and paste it, where it
gave a command ready to paste. A person who took the copy of 6.0.0 or 6.1.0
may replace that bullet; nothing requires it.

## 6.1.0 — Open work in the menu of a locked site

6.1.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it changes
a default, no project that passed before stops, and no reader sees anything
they could not already open. Two things a project has to know all the same.
A locked site now needs a browser from 2023: a reader on Safari before 16.4,
which includes every device that stays on iOS 15, or on Firefox before 113,
such as Firefox ESR 102, gets a plain message and no page. And a project
check that decrypts published files itself now gets compressed bytes, with
no error to say so: the format name stays `docsite-lock/1`, and the key
header's `pack` tells the two apart.

The menu's [Open work entry](#open-work-at-the-top-of-every-menu) was off on
a [locked site](../../../rules/site/publication.md#page-lock) unless the
project wrote `open_work_entry = true`, because the pages the general
password opens would have shown that the list exists and how long it is. The
entry is now on by default on every site. On a locked site `publish` cuts it
out of every page the general password opens and seals it, with its count,
beside the sidebar's Reference section. A reader sees it as the first line of
the menu once the reference password is in, which is the password that opens
the list. A reader with the general password sees no entry and no count.
Before any password, a locked page shows nothing of the menu, as before.

- No reader sees more than before. The entry exists only where the site
  already shows the list as a page, and on a locked site that page needs the
  reference password, as the entry now does. The Reference pages and the tree
  file now carry the entry and its count, which come from that list.
- Every lock page of a page with the kit's sidebar that the general password
  opens carries the place of the menu's first line, `data-entry-at`, with or
  without an entry; the tree file is padded as before. So neither shows
  whether the site has an entry.
- For every page it cut the entry or the Reference section out of,
  `publish` checks that the page goes back together from what was sealed,
  and stops when it does not. The check runs in Python; the browser's own
  joining is covered by the kit's tests, not by `publish`.
- A page with the kit's sidebar whose entry leads to no page of the bundle
  has the entry cut out as well. Such a page with an entry different from
  the other pages' stops `publish`. The kit builds no such page.
- `open_work_entry = false` still leaves the entry out. A project that wrote
  `open_work_entry = true` for its locked site can delete the line: the
  general password's readers no longer see the entry.
- A project check that reads the published pages a general password opens
  finds no Open work entry in their menu, `#toc > a.open-work`. A check
  that reads the unlocked copy, `publish --plain-copy`, or the built pages
  finds the entry and its link to the list on every page; a check that
  lists the pages a topic page may link has to admit the list's page.

Checked by the page lock's unit tests, the WebCrypto cross-check and the
browser suite in Chromium, Firefox and WebKit.
The [migration guide](migration.md#new-in-610) lists what a project meets.

### A locked page travels at the size of an unlocked one

The page lock encrypted each page as it was. Encrypted bytes do not compress
on their way to the reader, and the lock stores them as text, which adds a
third. `publish` now compresses every locked file before it encrypts it,
and the reader's browser unpacks it after decrypting. Measured on five pages
of a consuming project, published locked with throwaway passwords, sizes as a
server sends them with gzip:

| Page | Unlocked | Locked, 6.0.0 | Locked, 6.1.0 |
|---|---|---|---|
| home | 25 KB | 119 KB | 26 KB |
| a reader page | 87 KB | 613 KB | 88 KB |
| a reader page | 118 KB | 923 KB | 118 KB |
| a reader page | 89 KB | 594 KB | 90 KB |
| a page with 3.4 MB of inline data | 938 KB | 3,858 KB | 896 KB |

Opening a page takes the same time as before within what the measurement
shows: unpacking is not seen in it.

- Passwords, keys and a remembered login stay as they are. The key header
  gains `"pack": "deflate"`; a lock page of 6.0.0 has none and opens as
  before.
- A reader needs a browser with `DecompressionStream`: Firefox from 113,
  Safari from 16.4, Chrome and Edge from 80. An older browser shows one plain
  message. Until 6.0.0 the lock needed WebCrypto only.
- The sealed tree file and the Reference index page are padded as before,
  now after compression: a tree of 500 files hides in the same 64 KiB as an
  empty one.
- A lock page now shows the compressed size of its page.
  [Page lock](../../../rules/site/publication.md#limits) says what that
  tells and why compressing before encrypting is safe for a static site.

Checked by the page lock's unit tests, the WebCrypto cross-check, and the
browser suite in Chromium 151, Firefox 153 and WebKit 26.5.

### A drawing fits its column and opens to be enlarged

The figure rule asked 11 px of a chart's labels in whatever column it sat
in. A vector drawing shrinks with its column, so in the Two chapters view or
on a phone its labels fell below that, and a project met the rule by giving
its drawings a minimum width and letting the reader pan them sideways inside
the page: on a phone a window one sixth as wide as the drawing. The kit's
owner looked at it and decided against it.

- **The rule.** A drawing fits its column and nothing makes the reader pan
  it on the page. Its labels are at least 11 px at the full width of a
  chapter, in a window of 1280 px or wider. In a narrower column they
  shrink with the drawing, and the reader enlarges it.
  [Figures](../../../rules/writing/figures.md#figures-and-comparisons) and
  [page design](../../../rules/writing/pages.md#page-design) say so.
- **Every drawing opens.** A click or tap on any picture or drawing in a
  page's content opens it full-screen. The zoom view took only drawings the
  kit had inlined from a figure file; it now takes a drawing a project wrote
  into its page as well, and copies the look that the page's own styles
  give its parts, also where a page rule is marked important. A drawing
  fills the window when it opens, where it opened at the size of its own
  units, and stays sharp at any size. A drawing the page stretches to a box
  keeps that box's shape, and a figure keeps a background of its own.
- **Two fingers zoom.** The zoom view had a wheel and a drag; a phone could
  open a drawing and not enlarge it. It also has a button to close, is a
  dialog for a screen reader, and gives the focus back where it was.
- **Every page with a picture or a drawing loads the zoom view.** A page
  had to name the `lightbox` component.
- **The check.** `slideFaces` counts a face's drawing labels below 11 px at
  every width and reports them as a problem only in a window of 1280 px or
  wider.

`data-zoom="off"` on a drawing or a picture, or around it, keeps it from
opening; an icon, a meter, and a drawing or picture inside a link, a
button, a tab or a fold's summary do not open.
[Site authoring](../../../rules/site/authoring.md) lists the cases. An
automatically listed Reference page does not load the zoom view. Checked in
Chromium by new cases of the kit's browser checks, and looked at on a
consuming project's pages at 390 and 1600 px. Not run in Firefox or WebKit,
and not on a real phone. A drawing cannot be opened from the keyboard yet.

### Less to download and less to lay out on every page

Two reviews of the code a site sends to the browser, one of the kit's and
one of a consuming project's, and their measurements led to these changes.
Two of them show: a page without JavaScript now gets the kit's fold styles,
and text set at a weight between the three the font was shipped in, such
as 450 or 550, is drawn at that weight where it snapped to 500 or 600.

- **The math renderer loads only where a page has a formula.** `math = true`
  loaded it, 300 KB of script and stylesheet, on every such page. It now
  loads where the page's content holds a formula the renderer would draw or
  the formula check would report. On the project measured, 5 of 12 pages
  with `math = true` held none.
- **IBM Plex Sans is downloaded once, not three times.** The files for the
  weights 400, 500 and 600 were byte for byte one variable font. The
  stylesheet names it once for the weights 400 to 600, and the two copies
  are gone from `assets/fonts/ibm-plex-sans/`: 91 KB less on a first visit
  of any page with the build-sheet theme.
- **The fold styles are a stylesheet.** `fold-controls.js` added them as a
  style element after the page was parsed, which made the browser restyle
  the page. They are `assets/fold-controls.css` now, linked last in the
  head, and a page that carries the chapter reader's bar no longer loads
  the script, which it never used beyond those styles.
- **The reader measures all chapters, then changes them.** The face fitting
  measured and changed one chapter after the other, and the slide-face
  script measured each face between two insertions; each made the browser
  lay the page out once per chapter. On a page of 15 chapters the layout
  passes these scripts force while it loads went from 51 to 53 down to 35
  to 39, three runs each.
- **Scrolling runs less script.** In the All chapters view the chapter at
  the top of the window is looked up once per frame, not on every scroll
  event, and a scroll moves only the "Continue reading" button of the faces
  inside what scrolled, where every face on the page was measured.
- **A carousel that is off screen, or in a hidden tab, does not turn.**

Measured in headless Chromium with the processor slowed four times: a page
with `math = true` and no formula lost about 280 KB of script and 5 of 26
requests. The work to load two large reader pages went from 2,038 to 1,855
ms and from 1,751 to 1,588 ms in single runs, 9% each, which is within what
such runs vary by. Steps and changes of view cost what they did. A change that left
chapters far from the shown ones out of layout was tried and is not in: it
made a step heavier on a project whose own script measures every drawing on
every click.

### A step to the next chapter no longer fades the chapters

In the One chapter view the neighbouring chapters showed at the edges at 90%
of their size and dimmer, and a step animated three things at once: the row
slid, the two chapters changed size, and both faded. On a page whose chapters
hold large drawings the browser redrew both chapters on every frame of that.
Measured in headless Firefox on two such pages of a consuming project, four
steps: 14 to 17 of about 150 frames took more than 33 ms, the worst 66 to
117 ms; on a page of the kit's own site, none. With the neighbours at full
size and full brightness, 6 to 11 frames, the worst 34 to 50 ms; with the
size change kept and only the fade gone, 11 to 13, the worst 66 to 67 ms. A
headless browser draws on the processor, so these numbers compare the
variants and are no measure of a reader's machine.

The kit's owner tried both on a published site, on the machine where he had
felt the lag: first with neither size change nor fade, then with the size
change and no fade. He found the steps smooth both times. The neighbours
now stand at 90% of their size, as before, and at full
brightness; a step slides the row and changes the size of two chapters, and
fades nothing. Hovering a neighbour's strip no longer changes its
brightness. The shown chapter keeps its border colour. A reader whose system
asks for reduced motion gets no animation, as before.
[Chapter reader](../../../rules/site/reader.md) says so.

### Every project offers the owner's global agent instructions

A project made from the starter tells its agents to offer the person, once
per session, the kit's copy of its owner's
[global agent instructions](../global-agent-instructions/global-agent-instructions.md).
For a project that existed before 5.1.0, the guide of that version made the
section optional, so not every project has it. The migration guide now has
the step
[Add the offer of the owner's global instructions](migration.md#add-the-offer-of-the-owners-global-instructions):
a project without the section adds it, unless its owner has decided against
the offer. Nothing checks the section, so no project stops without it.

## 6.0.0 — the owner's global agent instructions move beside their own page

6.0.0 is a major release under
[what a version number promises](#what-a-version-number-promises): it can
stop a project that passed before. The kit's copy of its owner's global
agent instructions moved from `examples/global-agent-context.md` to
`docs/topics/global-agent-instructions/global-agent-instructions.md`, and
nothing is left at the old path. A project whose files link the old path
gets a dead-link error from lint after it moves its pin. The path was not
among the stable interfaces; the release is major because of that error,
and because every router written from the starter names the file.

Two cases, both run on this release:

- The starter's router names the file in its section "Offer the kit owner's
  global instructions" as a path in code, not as a link. Such a project
  still builds and passes strict lint before it changes the line. Only its
  agent's optional offer points at a file that is not there.
- A file that links the old path, such as
  `[the copy](.docs-kit/examples/global-agent-context.md)`, fails lint with
  `dead link .docs-kit/examples/global-agent-context.md` until the link
  names the new path.

The [migration guide](migration.md) has the old and the new text of the
router's line.

What a project meets after moving its pin:

- The copy is at `.docs-kit/docs/topics/global-agent-instructions/global-agent-instructions.md`;
  the README's two commands name the new path.
- The starter's router names the new path, so a project that runs `init`
  from now on gets the right line.
- The copy is now of 2026-11-28 and gains the section "Compacting a long
  session": an agent that gets a new task after a finished one, and judges
  that compacting first would help, asks the person to compact before it
  starts. A person who took an earlier copy may replace it; the README has
  the commands.

### A page for the owner's global agent instructions

The kit's own site gains the page "Global agent instructions" in its menu,
under "start here". It explains what a person's global agent file sets that a
project rule cannot, what the owner's copy holds, how to add it to a global
file or replace one with it, and where it needs edits for another person's
setup. A chapter follows one instruction, the new section on compacting,
from the problem through the evidence to its wording. The full text moved
to the page `global-agent-instructions-text.html`, which keeps the button
that copies it. The home page and Get started point
to the new page. A consuming project's site is not changed.

### A capture of a whole chapter that opens with a slide face

Corrected: since 5.9.0, `captureElement` with `unclip: true` timed out on a
chapter that opens with a slide face. The reader measured the room around
the face from the height of the chapter's window; with the height limit
removed, the page grew on every frame. The reader now gives a face no room
when the chapter body's height follows its content. The capture finishes
whether it aims at the face, at the chapter body or at the whole chapter;
nothing needs changing in the project.

## 5.10.0 — the kit's pages brought up to its rules, one migration guide, a button that copies a record

5.10.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it adds two
settings and one fixed entry to every site's menu. No lint error or warning
is added, and a project that passed before still passes. Several guides
change their text: site authoring, publication, the reader and validation;
explanations and figures; the documentation system, resources and
conformance. The [migration guide](migration.md) has two small steps for every
project: a changed router row, and links to the removed guides.

What a project meets after moving its pin:

- The menu of every page starts with "Open work" and a number. It is the
  first element inside `div.toc`. A changed list makes every page stale for
  `build --check` until the next build.
- On a locked site the entry is off unless the project asks for it.
- A link from the project's own files to a migration guide of an earlier
  version shows as a lint note, not as an error.
- The starter router's row for upgrading names the guide's new, fixed
  address.
- The option "Alternatives" under Also show reads "Not chosen", and All
  opens every fold. A page may write a fold of no kind with `detail`.
- Lint may print two kinds of note it did not print before: a changed
  record section that no page links, and a numbered figure the text never
  cites. Neither fails a run.

### Open work at the top of every menu

Every project keeps a list of what is owed, `docs/open/OPEN.md`, one line per
piece of work. It was published, but only the folder browser led to it. The
menu of every page now starts with "Open work" and the number of lines in
that list, drawn as a tile in the warm colour so that it does not read as one
more page. It opens the list as a page. A site that does not show the list as a page
gets no entry, so the entry publishes nothing by itself.
`open_work_entry = false` leaves the entry out.
[Site authoring](../../../rules/site/authoring.md) names the setting.

### Notes that keep pages from falling behind, and a review as a task

Four of the kit's pages had fallen behind the rules because nothing said
so: lint listed the pages that link a changed record section, and a new
section that no page linked raised nothing. Lint has two more notes. It
names a changed section that no page links when a page explains other
sections of the same record, and it names a numbered figure that the text of
its page never cites. Notes never fail a run.
[Reviewing a page against its rules](../../../rules/site/validation.md#reviewing-a-page-against-its-rules)
describes the review as a task of its own: one page per agent, chapter by
chapter, findings first.

The [figures guide](../../../rules/writing/figures.md#figures-and-comparisons)
forbids invented data. The pages in the kit's own repository explain rules
and report no results; an example there may use invented values and says so.
A project's pages never do.

### A fold without a kind, and "Not chosen"

A fold had to be one of four kinds, and no rule said what a kind is for.
Pages filed optional detail of no kind under a wrong one, so the option
"Code" opened notes that are not code. `<!-- fold: detail Title -->` is a
fold of no kind: it has no badge and no option of its own, and All opens it
with every other fold. The
[explanations guide](../../../rules/writing/explanations.md#story-and-reading-layers)
now says in one line each what `math`, `experiment`, `code` and `dead-end`
are for. Fifteen of the 27 folds on the kit's pages moved to `detail`.

The kind written `dead-end` was shown as "Alternatives". It holds an
approach that was considered or tried and not taken, and is now shown as
"Not chosen". The word in page sources and what a reader's browser has saved
stay as they are. On the kit's own site, the fifteen folds that moved to
`detail` lose a reader's saved clicks, because a click is kept under the
fold's kind.

### A record page can offer its Markdown

`copy_raw = true` on a `[[source_pages]]` table adds "Copy raw Markdown" to
the page's source line. The page carries the file's text itself, so the
button needs no request and works on a page opened from disk. The kit's site
uses it on the page of the owner's global agent instructions, which a person
is meant to take into their own file.
[Registered source pages](../../../rules/site/authoring.md#registered-source-pages)
names the setting.

### One migration guide

The kit carried a guide for every version since 1.1.0. Every project that
uses the kit pins 5.7.0 or later, so the eleven guides for 1.1.0 to 5.8.0
are deleted, 15,671 words; they stay in the repository at the tag `v5.9.0`.
One guide remains, at a fixed address, `docs/topics/releases/migration.md`.
It holds every step from 5.7.0 and says for each step which versions need
it. A project's link to a removed guide is a lint note, so strict lint still
passes; the build treats such a link on a record page the same way. Build messages that
pointed a project to an old guide name that tag.

### The kit's own pages follow the kit's rules

The rules moved on for many releases and the pages that explain them stayed
behind: the Engineering page did not mention the capability map, and a
review of the seven pages for people at 5.8.0 counted 10 of 28 numbered
figures without a sentence that cites them and about 23 of 53 chapters with
text boxes only. Each page was held against its rule sections chapter by chapter.

| Page | Chapters | Numbered figures, before → after | Source words, before → after |
|---|---|---|---|
| Engineering | 12 | 4 → 12 | 7,113 → 6,369 |
| Experiments | 10 | 4 → 10 | 3,978 → 4,759 |
| Records and documents | 10 | 7 → 14, on the two pages together | 13,768 → 8,252, on the two pages together |
| Writing pages | 7 | | |
| Build a site | 10 | 4 → 11 | 5,311 → 7,714 |

Source words count the figures' markup, which is why two pages grew while
their prose shrank. Every numbered figure is now cited from the text, and
every chapter of these pages has a figure or a lookup table.

"Documentation and writing" answered two questions and is now two pages:
[Records and documents](../documentation-practices/index.md), where a
document lives and what a record says, and
[Writing pages](../writing-practices/index.md), how a page presents its
record. Nine chapters moved from `writing-practices.html` to
`documentation-practices.html` and keep their ids: `homes`, `record-first`,
`open-to-topic`, `topics`, `records-and-pages`, `page-and-record-in-step`,
`changes-and-publishing`, `honest-claims` and `evidence`, with their figures.
On Engineering, `#performance-claims` now lands in the performance chapter;
on Experiments, `#routes` lands in the first chapter. The home page names
four practice areas.

Not verified: Firefox and Safari; a real phone; a printed page of the new
pages; the Two chapters view of the reworked pages.

## 5.9.0 — the path of work, rules for decisions, a kit line on every site

5.9.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it adds
rule text and one setting and changes how the shared theme looks. No rule
anchor is removed or renamed, no lint message is added, and a project that
passed before still passes. The [migration guide](migration.md#add-the-router-row)
holds its one step, a new row in the router.

What a project meets after moving its pin:

- Every page's sidebar ends with a line that links the kit and shows when
  the site was last built. `kit_link = false` in `site.toml` leaves it out.
  A site with `gh_repo` set also shows a link to its repository there.
- The build writes one more file, `html/build-info.js`, which holds the day
  and hour of the last build and nothing else. A site therefore publishes
  two things it did not publish before: that it is built with the kit, with
  the version, and when it was last built. On a locked site the sidebar is
  sealed with its page, so only the build time, in `html/build-info.js`,
  stays readable without a password. `kit_link = false` removes both. A project
  check that lists the files of the built site has to know the file.
- The reader shows a leading slide face alone in a chapter's first view.
- The starter router has one more row, for the discussion before the work.
- Every group of the menu opens and closes at its label. In the markup a
  group is a `details` element with a `summary`, where it was a `div` with
  a `span`; the classes `nav-section` and `nav-group` stay. Project styles
  or checks that name the elements have to follow.

### Discussion before the work

The rules described work from the record onward. A new section in the
[delivery guide](../../../rules/engineering/delivery.md#discussion-before-the-work)
covers what comes first: chat is the main channel; a page is built during
the discussion when the person asks for one, marked as a proposal; nothing
is agreed until the person accepts it in words; work that outlives the chat
gets its agreement written into its open item or plan before building. The
starter router and the kit's own router gain a row for it. The page-design
guide now says what a chapter is.

### Questions, reports, settings and numbers

Four additions came from a working session on an experiment in a project.

- A question to the person names the strongest case against the
  recommendation. An option that rests on a number names the measurement;
  one that rests on a premise nobody measured says so
  ([decisions and blockers](../../../rules/engineering/delivery.md#decisions-and-blockers)).
- When a rendered page covers the work, the report gives the result in a
  few lines and links the page; what waits on the person stays in the report
  ([reporting completion](../../../rules/engineering/handoffs.md#reporting-completion)).
- A setting the person decides is decided on a measurement where measuring
  is cheap; when a later run is sized from an earlier run's cost, the report
  first gives that run's measured cost against its estimate
  ([start from evidence](../../../rules/experiments/workflow.md#start-from-evidence-and-bound-the-question)).
  A decision the person made keeps its date, who decided, the person's
  words and its known weakness ([naming and honest claims](../../../rules/records.md#naming-and-honest-claims)).
- On a page, a value that depends on a setting is plotted over that
  setting, a quantity stays in the unit of its claim, and what has not run
  is named as not run ([page design](../../../rules/writing/pages.md#page-design)).

The figures guide changes its stance on tables: what can be drawn is drawn,
a measured comparison, ranking or trend needs a plot, and a table is for
exact lookup or a single value
([figures and comparisons](../../../rules/writing/figures.md#figures-and-comparisons)).
Before, a table counted as the equal of a plot for a comparison. Lint cannot
check this; existing pages with comparison tables are reworked when they are
next touched.

### A kit line on every site

The sidebar of every page ends with "Built with the documentation kit" and
the pinned version, linked to the kit's site, and under it "Site built" with
the day and hour in the reader's time zone. The time is the one thing a
build does not derive from the sources, so it is kept out of the pages: the
build writes it to `html/build-info.js` when it changes the site, the
navigation script loads that file afresh on each visit, and `build --check`
does not compare it. An export into an existing publication replaces the
older copy of the file without it being named. [Site authoring](../../../rules/site/authoring.md)
names the setting.

Above that line stands "Source on GitHub", a link to the project's own
repository, on every site whose `gh_repo` names one. The address is the one
each page's source line already links into. The starter's placeholder
address gets no link. The kit's home page links its repository as well.

### A shorter sidebar foot and menu groups that close

On a 1440 by 900 window the foot of the reader's sidebar took 224 px, so
the page list kept 544 px. "Also show" now sets its options on one line and
takes 91 px where it took 157 px, and the foot under it, the repository
link and the kit line, takes 64 px. Every menu group is a disclosure: its label opens and closes
its pages, the choice is remembered, and the group of the current page
opens all the same. A group starts open; `folded_groups` names the groups
that start closed, where it used to name the only groups that could fold.
The kit's own site folds its twelve release pages that way.

### The kit's own site

The kit's site did not say what a record, a page and a chapter are, nor how
work runs from an idea to a landed change. The home page now tells the kit's
story in five figures, a new page "Discuss, build, record" holds the three
words and the path of work, and Get started keeps only setup. Five anchors
moved from `getting-started.html` to `index.html`: `#what-the-kit-provides`,
`#how-it-works`, `#practice-areas`, `#fig-kit-pin` and `#fig-routing`.

### The owner's global agent instructions, renewed and on the site

The kit ships a copy of its owner's global agent instructions,
`examples/global-agent-context.md`. The copy was of 2026-11-15; it is now of
2026-11-27 and gains two sections: "Gates", four checks at fixed moments,
and "Decisions with me", how an agent explains and asks. The site did not
mention the copy. It is now [a page of its own](../global-agent-instructions/global-agent-instructions.md),
linked from the home page and from Get started. A person who added the
earlier copy to their own file may replace it; the
[README](../../../README.md#optional-the-owners-global-agent-instructions)
has the commands. The kit still does not load it.

### Inside the kit

Tests build their throwaway projects through one helper, and build, lint
and the record notes read Markdown headings through one function. The built
output is byte-identical. Names inside `tooling/` went with the copies:
`lint.slugify`, `build.slugify`, `record_changes.headings` and its heading
patterns, `worklog_entries.MARKDOWN_HEADING`, and the `slugify` argument of
`record_change_notes`, `changed_sections`, `page_links` and
`page_number_notes`. None is a stable or provisional interface; a script
that imports them has to follow.

### A slide face stands alone in a chapter's first view

This part corrects two defects of the 5.7.0 reader.

Both defects are in the one-chapter view of a chapter that opens with a
[slide face](../../../rules/site/authoring.md#slide-faces-and-decks).

- **Wide windows.** A face is 16:9. In a 16:10 window about a quarter of the
  chapter's height stayed free under it, so the headline and the first lines
  of the full chapter showed there, and the rule of the Full chapter row ran
  through a line of text. The owner saw this on a 16:10 laptop. Measured on
  Tempo's lessons page at 1440 by 900: the face ended at 573 px, the
  headline started at 601 px and the row's rule sat at 819 px, inside the
  text.
- **Narrow windows.** Continue reading sat above the stepper and covered the
  last lines of a face taller than the window. On the same page at 390 by
  844 it covered the fourth of four lessons.

What the reader does now:

- The script measures the room a leading face leaves in the chapter's
  window and puts it above and below the face. The face stands in the middle
  of the room above the row, drawn as a band with a rule above and below,
  and the headline starts at the fold. At 1440 by 900 the headline now
  starts at 887 px, the lower edge of the chapter's window. A face taller
  than the window gets no room and scrolls as before.
- The layer that fades text out above the bottom controls is solid from the
  row's rule down, so no line shows through the rule or the controls.
- In a window up to 900 px wide, Continue reading is a round arrow button
  at the right end of the stepper's line. Its words stay in the button,
  hidden from sight, as its accessible name. A chapter under 300 px wide,
  which is a window up to about 350 px, keeps the button above the stepper,
  because the two do not fit on one line there.
- Two chapters shares the fade layer: its solid part grows from about 54 px
  to 72 px. Nothing else changes there.
- A reader who is past the face keeps their line when the window's height
  changes.

Paper is not affected: print drops the measured room, and the band with its two rules is drawn on screen only.

The browser review of the kit's own site checks both at three window
heights and at 390 px. Run against the 5.8.0 code it fails with "the
headline starts below the first view at 900 px".

Not verified: Firefox and Safari; a real phone; a screen reader; a printed
page; a window up to about 350 px wide, where the fallback applies.

## 5.8.0 — no Introduction chapter: a page's opening joins its first chapter

5.8.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it changes
how the reader lays out a page and adds one lint warning, which fails
`--strict`. The [migration guide](migration.md#decide-about-the-text-before-each-first-chapter) gives the step
for it.

The owner asked why pages had an Introduction chapter at all: it gave him small
chapters of text alone that did not fill the screen. The reader made that
chapter from whatever a page has before its first chapter, because the kit
hides nothing an author wrote. ADP's built site had ten of them on topic
pages, from 59 to 352 words, nine with no picture or table. The page rules
ask for the opposite: each chapter carries a visual block, and a thin
chapter is merged.

- **The opening joins the first chapter.** Text before the first chapter of
  a page opens that chapter, under the chapter's heading. This holds for
  topic pages and for records shown as pages, whatever the length; for
  records only a short opening joined before. A page without any chapter
  keeps its text as its one chapter.
- **Lint asks the author to decide.** Strict lint warns for each topic page
  that has such text and gives its length in words. The author moves the
  text into a chapter, or keeps it on purpose with `opening = "keep"` in the
  page's frontmatter, a new key; any other value stops the build. Records
  get no warning. See
  [authoring paths](../../../rules/site/authoring.md#authoring-paths).

What a project can meet. A page that had an Introduction chapter has one
chapter fewer, so the stepper counts one less and a check of the project
that counts chapters sees the new number. A link to `#reader-introduction`
still lands on the text. Strict lint fails on such a topic page until its
author decides; ADP has ten. The kit's own site, adaptation and Tempo have
none.

Not covered. The warning reads the built page, so it names the page, not
the line of its source. On a page with several groups, each group's
opening joins that group's first chapter, and the warning gives the word
count of the first such opening on the page only. An opening that holds a
slide face of its own stays a chapter, as before, and gets no warning: it
is a built chapter. Chromium only.

## 5.7.0 — a calmer chapter reader, a project's own site colours, site names in browser tabs

5.7.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it adds
to the stable interfaces, changes how the reader looks and works, corrects
one defect of the build, and removes nothing a project may rely on. It needs
no migration step; a project moves its pin to `v5.7.0`. Three things change
on a site without any action, and a project should look at them once: the
chapter reader has a new frame, the browser tab names the site first, and a
reader's choice of section options now holds for the whole page. A project
whose own browser checks read `document.title` or a page's `<title>` must
expect the new tab text: the kit's own tests changed in four files for it.

### A calmer chapter reader

The owner put adaptation's home page beside one of its chapters and found the
chapter less inviting: the frame around a chapter competed with the chapter.
Four prototypes and a fifth built from his choices led to this reader; he
tried each step in a browser before it was built into the kit.

- **No top bar while the sidebar is docked.** One row of icons under the
  site name holds one chapter, two chapters, all chapters, Presentation on a
  page with a slide face, About and Help. When the sidebar is hidden, or the
  window is 900 px wide or narrower, a bar with the menu button and the page
  name stays and the same controls are in the drawer.
- **A floating stepper.** Previous, the position such as "4 of 6" and next
  sit in one island at the bottom centre of the chapter. It steps back while
  the chapter scrolls. The chapter's text fades out above that line.
- **The Full chapter row sits on the stepper's line** while a chapter is at
  its top: the label and the reading time at the left, Continue reading at
  the right. It leaves when the chapter is scrolled. Where the chapter is
  narrow, the reading time gives way first, then the label.
- **A chapter's name is its headline.** In One chapter view the strip with
  the number and the name is gone, and the headline that starts the full
  chapter is large. A chapter without a headline of its own keeps the strip.
- **The neighbouring chapters still peek.** The chapter in front takes 89.8%
  of the stage, where it took 88%; the neighbours are drawn at 90% of their
  size and dimmer. The click zone of a neighbour is exactly the strip of it
  that shows. A sideways swipe turns the chapter too; a drag that starts on
  a control, a link, an inline SVG figure, a canvas or anything that scrolls
  sideways, such as a wide table, is left alone, and so is any drag while
  the page is zoomed. A drag on a picture or on plain text turns the chapter.
- **One set of section options for the page.** Under "Also show" at the
  bottom of the sidebar, an option opens every fold of one kind in every
  chapter and in both columns. A page offers only the kinds of fold it has.
  "All" is a switch, and there is no "Story" button: with nothing switched
  on, the story is what shows. The buttons under each chapter heading are
  gone. A reader who returns keeps the choice the first column had. In All
  chapters the Slides switch sits there as well.
- **A fold can start open, and it remembers its reader.** An author writes
  `<!-- fold: math (open) Title -->`; a fold written as HTML with `open`
  counts the same. A reader's own click on a fold is saved for that fold, up
  to 200 folds a page, and wins on the next visit until an option sets its
  kind again. See [story and reading layers](../../../rules/writing/explanations.md#story-and-reading-layers).
- **"From start" is gone.** The Presentation starts at the current chapter.
- **Pages without the reader** get the same reduced set in their bar of fold
  controls: no "Story", "All" as a switch, only the kinds the page has.
- **The rules say that the home page has the reader off.** All four sites
  already set `reader = false` there; see
  [shared reading layout](../../../rules/site/reader.md#shared-reading-layout).

### A project's own site colours

A consuming project asked for its whole site in its own colours, a warm dark
brown instead of the kit's navy. The base colours lived in `base.css`, many
theme rules wrote navy and grey colours directly, and generated figures drew
on the kit's navy background.

- **The `[theme_colors]` table.** A project sets any of the fifteen base
  colours in `site.toml`. The build writes `assets/theme-colors.css` and
  links it right after `base.css` on every page, the lock page of `publish`
  and the decks of `slides`. It refuses an unknown key, naming the keys there
  are, and a value that is not a 3 or 6 digit hex colour. See
  [theme colours](../../../rules/site/authoring.md#theme-colours).
- **Readable text is checked.** The build and lint fail when the colours
  leave text below 4.5:1 or a mark below 3:1 on its surface, naming each
  pair: text on the page and card surfaces, `accent` and `red` on raised
  cards, the sidebar text, the `is-alert` and `is-held` slide tones and the
  dark figure palette.
- **Every theme colour follows the table.** Each navy or grey colour the
  theme CSS wrote directly now reads a custom property on `:root`. Those
  without a base colour of their own are derived, each a mix of two base
  colours, and keep the kit's exact value until a project sets one of the
  two. The controls that scripts draw (lightbox, carousel, plot-toggle chips,
  the lock page's notice) read the same properties, and the six group tones
  and the sidebar's glows follow the hue colours. The new reader's parts and the bar of fold
  controls that `fold-controls.js` draws follow the table as well. Syntax
  colours, the four fold hues, the tinted edges of diagram boxes, print colours and the light backdrop of
  site-map pictures stay as they were. Colours written in a project's own SVG
  or HTML stay as written.
- **Figures in the project's colours.** `figure_themes.palette("dark")`,
  and with it `write_both`, `matplotlib_rc` and the `svg_figures` colours,
  takes its surfaces and text from the project's table, and its four series
  and its alert from `accent`, `secondary`, `orange`, `blue` and `red` when
  the table sets them, in the fixed order accent, violet, warm, blue. The build checks the series
  as a categorical chart palette: lightness band, chroma, neighbours apart
  with full colour vision and with three colour deficiencies, any two series
  apart, the alert apart from every series, and 3:1 on both surfaces. The
  site's `accent` is always the first series, so it is held to the band too,
  on a project without generated figures as well; a palette that fails stops the build and names the
  pair, and `write_both` writes no file. See
  [generated figures](../../../rules/site/authoring.md#generated-figures).

Without the table the colours are the kit's, as before: every rule of the
eight theme stylesheets that 5.6.1 had resolves to the colour it had, and
before the reader changed, screenshots of a project's reader, record, listed,
Reference index, home and lock pages at 1600 and 390 px were pixel-identical.
The bytes of the theme's stylesheets and scripts change, so each page gets
new `?v=` queries for them, as for any theme change.

### Browser tabs name the site first

A tab showed the page's title alone, often a long sentence. Each tab now
starts with the site's `title`:

- **Pages.** "`title` · short name": the page's `[[nav]]` label, or, for a
  page without an entry, such as a Reference page, a listed file or the
  Reference index, its title. The home page shows `title` alone.
- **Decks.** A deck from `slides` shows "`title` · deck title".
- **Unchanged.** The page's heading and the title in its top bar stay the
  page's own. A lock page from `publish`, `404.html` included, keeps
  "Locked page" and names neither the page nor the site. A site without
  `title` keeps today's tab titles. See
  [authoring paths](../../../rules/site/authoring.md#authoring-paths).

Every built page of a site with `title` changes in its `<title>` element.
### Figures inlined into a page without the reader no longer repeat ids

ADP reported it: its home page repeated 242 ids. This correction was built
as 5.6.2 and ships in 5.7.0; there is no separate 5.6.2.

- **The defect.** The build inlines an SVG figure written as
  `<img src="../figures/name.svg">`. On a page with the chapter reader it
  names every id of the figure after the figure. On any other page, such as
  a home page whose cards carry figure thumbnails, it left the ids as the
  file has them. Two figures from the same plotting library share ids, so
  the page held each of them several times: a clip path or a glyph of one
  figure could bind to another figure, and from 5.5.0 strict lint warned
  about a repeated id that no project could remove.
- **The correction.** On a page without the reader, the build now renames
  an id that an earlier figure of the same page already has. Inside that
  figure it rewrites the references written as `url(#id)`, `href="#id"` and
  `xlink:href="#id"`, and a rule of the figure's own `<style>` that selects
  the id. The first figure with an id keeps it. A page with the reader is
  built as before.

What a project can meet with this correction. On a page without the reader, an id inside the
second or a later inlined figure changes when an earlier figure has the
same id. A link from the page's text to such an id reached the first
figure before and still does. A group of plot toggles keeps the start of
its id, `tg-<group>`. Strict lint no longer warns about an id that two
figures share.

Not covered. An id of a figure that repeats an id of the page's own text,
such as a heading, is not renamed, and neither is an id that one figure
file holds twice; lint warns. A reference in another form, such as
`url('#id')` with quotes or `aria-labelledby`, is not rewritten and reaches
the first figure, as before. On a page with the reader, a `<style>` rule
that selects an id is not rewritten; that is older than this release. The
correction was run on fixtures and on 1,092 SVG files of local projects,
not on ADP's built home page.

### What a project can meet with the new reader

- **Styles or checks of a project that reach into the reader.** These hooks
  are gone: `[data-reader-view-select]`, `[data-reader-present-start]`,
  `.chapter-layers` inside a chapter and `[data-reader-preset]`. The bar
  `#chapter-reader` is not visible while the sidebar is docked. The reader's
  class names are provisional interfaces; a project that styled or tested
  them looks at its pages once.
- **A fold title that starts with "(open) ".** It is now read as the word
  that starts the fold open. "(Open)", "(open)" alone and a title with the
  word elsewhere are titles as before.
- **A fold written as HTML with `open`.** The reader closed it before; it
  now starts open, as its author wrote.
- **Two columns, one choice.** The Two chapters view no longer keeps a
  choice of options for each column.

### Not covered

Chromium only, as before. No real phone was used: swipe, the drawer and the
stepper at phone width were run in an emulated touch browser. The swipe
exemptions for a slider and for a zoomed page are covered by logic tests,
not in a browser. The bar of fold controls on a page without the reader was
not looked at under a project's colours. The page types of 5.6.0 and the
showcase are unchanged, except that the six reader pictures of the showcase
are retaken with this reader.

## 5.6.1 — the showcase pictures retaken, and a line on what each shows

5.6.1 is a patch release under
[what a version number promises](#what-a-version-number-promises): it
corrects the showcase that 5.6.0 added to
[Build a site](../build-a-site/index.md) and needs no migration step. Only
the kit's own pages, records and README change, nothing that a project
builds from; a project moves its pin to `v5.6.1` and builds as before. A review from the adaptation project
named the three points.

- **One picture showed a defect of the page it came from.** In the picture
  of the chapter "Against the minimal reference" the page's footer lay over
  the bottom of the reader. The picture is retaken at the same commit,
  `d22ef36`, with the footer hidden.
- **Each reader picture shows its chapter's main figure.** Two of the six
  showed only the opening text of their chapter. All six are retaken,
  scrolled so that the figure starts the view.
- **A line says what each example shows.** Under the figure, five lines
  name the kind of chapter and what to look at.

Not covered. The chapter "Step downhill, but not too far" has two figures,
the error valley and the recorded failed run, with text between them; one
picture cannot hold both, and it shows the valley. The failed run is on
that chapter's slide face. Hiding the footer changes what a reader of
that page saw at `d22ef36`; the adaptation project has since removed the
footer in a commit of its own.

## 5.6.0 — page types, five smaller rules and a showcase of chapters

5.6.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it adds
rules and one section anchor, changes where the carousel puts its arrows
and adds no check. It needs no migration step; a project moves its pin to
`v5.6.0`. The rules come from a refactor of adaptation's site. Each is
worded so that an engineering project can follow it as well as a study: it
opens with the condition that makes it apply, and a project without that
condition has nothing to do.

- **Page types.** A page answers one question of its reader, and the
  question gives a default order for its chapters. The new section
  [page types](../../../rules/writing/pages.md#page-types) names six:
  design, method, specification, investigation, qualification and related
  work. They come from sorting the 48 pages for people of ADP, adaptation,
  Tempo and the kit by their chapter headings. A page takes a type where it
  fits; a project names its own type where none does, and may name one of
  its pages as the reference for a type. A page that needs two types is
  usually two pages.
- **Colour meanings in one table.** A project whose figures give a colour a
  meaning keeps the meanings in its development conventions, each with the
  pages where it holds; see
  [figures and comparisons](../../../rules/writing/figures.md#figures-and-comparisons).
- **A list of terms.** A project that has renamed terms, or whose pages use
  simpler words than its records, keeps a list of them that links to the
  defining records; see
  [naming and honest claims](../../../rules/records.md#naming-and-honest-claims).
- **A new reading of saved results is a result.** A breakdown or a count
  that the record does not give goes into the record that owns the results
  before a page shows it; see
  [numbers and staleness](../../../rules/records.md#numbers-and-staleness).
- **One chapter at a time.** Page work on several chapters is reviewed by
  eye one chapter at a time, then once as a whole; see
  [validation and review](../../../rules/site/validation.md#validation-and-review).
- **A chapter with nothing new is merged.** A chapter that would only
  repeat another chapter or page gives its point to the chapter that owns
  the subject; see
  [page design](../../../rules/writing/pages.md#page-design).
- **A showcase.** The showcase figure of [Build a site](../build-a-site/index.md) shows
  six chapters of the adaptation project in twelve pictures: each slide
  face and its chapter in the reader. They are examples of what a project
  can build, not templates, taken at that project's commit `d22ef36` and
  not maintained. They replace two captures of the kit's own site, and the
  README shows one of them.
- **The carousel's arrows stay on the picture.** They sat at half the
  height of the whole carousel, dots and label included, so with many
  slides at phone width they covered the dots. They now follow the middle
  of the slide shown.

What a project can do. Nothing is required and no check reads any of this.
A project that has colour meanings or renamed terms writes the table or the
list into its development conventions when it next touches them.

Not covered. The page types rest on chapter headings, not on a full reading
of the 48 pages, and several ADP pages mix types today. No type is defined
for a history page or a guide: each had too few pages outside the kit. The
showcase comes from one project. The carousel change was run in Chromium
only.

## 5.5.2 — a locked page that opened without its scripts, and two smaller corrections

5.5.2 is a patch release under
[what a version number promises](#what-a-version-number-promises): it
corrects three defects and needs no migration step; a project moves its pin
to `v5.5.2`, and a project that follows the
5.5.0 migration guide uses this tag in its place. The
three were open points of the kit's own list after 5.5.1.

- **A locked page opened from a saved key runs its scripts.** A reader whose
  key is saved in the tab or on the device gets the page without typing a
  password. The lock then replaced its page while the lock page was still
  loading, and in Chromium the written page sometimes ran none of its
  scripts: no chapter reader, no menu, no folder tree, no code chips. The
  page lock's browser suite failed once in the Pages workflow for 5.5.0, at
  the line where this shows. Slowed to 40 % of a processor, 4 of 10 local
  runs of that suite failed this way; on the released form of the fix, 10
  of 10 passed at the same limit. The lock now waits for the lock page's
  load event and replaces the page in the task after it. A reader who types
  the password is usually past that point already; the wait covers a fast
  submit too.
- **Inline code wraps in the content of every page.** 5.5.1 let it wrap on
  Reference pages. A topic page without the chapter reader had the same
  defect: a 108-character command made it 1235 px wide in a 1100 px window.
  Inline code now wraps in the content of any page, as it already did in
  the chapters of the reader and at phone width. Code blocks, code in table
  cells and slide faces are as before, and so is a component that sets
  `white-space` for its own code, such as a build-sheet label.
- **A heading no longer takes an id of the shell around its page.** Every
  page has the shell's ids `top`, `menu`, `sidebar`, `toc` and `backdrop`; a
  site with a Reference section adds `repo-tree-label`, a page that holds
  the reader's bar `chapter-reader`, and a page with labelled plot toggles
  `plot-toggle-labels`. A heading "Menu" got the id `menu` as well, so a
  link to it reached the shell's button, the reader could not open it as a
  chapter, and from 5.5.0 strict lint warned. The build now numbers such a
  heading past the ids its page holds: `menu-1`. On an automatically listed
  page the heading had no id at all and now has one.

What a project can meet.

- A link to `#menu` still reaches the shell, as it did; the heading is at
  `#menu-1`, and the sidebar and the reader use that id. On a page that had
  the headings "Menu" and "Menu 1", the second moves from `menu-1` to
  `menu-1-1`, and an explicit `{#menu}` becomes `menu-1` too. Such a page
  had the repeated-id warning of 5.5.0.
- Lint reads a Markdown file as GitHub shows it, where the heading is
  `#menu`: a link from another file to `file.md#menu` passes lint and, on
  the built site, reaches the shell element, as before.
- An id written by hand in raw HTML is not renamed; lint still warns when
  it repeats an id of the shell. Ids that scripts create while a page runs
  and the ids of the lock page are not reserved.
- The reader's id is taken where the build places the bar or the page's own
  source does, through the include of the component or the id written out.
  A page that only lists the `chapter-reader` component keeps a heading
  "Chapter reader" at `#chapter-reader`. A bar that arrives through a
  project's own fragment is not seen: the heading then shares its id, as
  before, and strict lint warns.
- On a locked site, a reader with the general password gets a page without
  its Reference section. A heading "Repo tree label" is at
  `#repo-tree-label-1` for that reader too, and `#repo-tree-label` then
  reaches nothing.
- Inline code that relied on the theme's general rule to stay on one line
  now wraps when its line is full: in a page-header bar of the home page or
  of a build sheet, and inside a project's own element that sets
  `white-space: nowrap` on itself and not on its code.

Not covered. Chromium only: whether Firefox or Safari ever dropped the
scripts of a page opened from a saved key is not known; the wait applies to
every browser. Why Chromium drops the scripts was not found; the fix avoids
the state in which it happened. When the lock page's load takes more than
three seconds after the page is decrypted, the lock stops waiting and
replaces the page in the old state. The browser suite tells the fix from
the defect only in a run where the page is decrypted before the lock page
has loaded; nothing in the suite forces that order. The [open list](../../open/known-open-after-5.0.0.md) keeps these
points.

## 5.5.1 — a long command as inline code no longer widens a Reference page

5.5.1 is a patch release under
[what a version number promises](#what-a-version-number-promises): it
corrects one defect and needs no migration step; a project moves its pin to
`v5.5.1`, and a project that follows the
5.5.0 migration guide uses this tag in its place.
adaptation reported the defect on 24 November 2026; it is as old as the
Reference pages.

- **Inline code wraps on Reference pages.** The theme keeps inline code on
  one line, except at phone width, in table cells and in the chapters of the
  reader. A command longer than the text column then widened the whole
  page: in the kit's fixture a 109-character command made a listed page
  1242 px wide in a 1100 px window. On Reference pages, listed and
  registered, inline code now wraps as it does at phone width. A code block
  keeps its lines and scrolls in its own box, and code in a table cell
  breaks as before, so a wide table still scrolls in its box.
  `tests/test_page_shell.cjs` checks this at 1440, 1100 and 901 px.

What changes to the eye: on a Reference page a short piece of inline code at
the end of a line can break at a space or a hyphen, as it already does on a
phone. Topic pages are unchanged, except one that sets
`body_class = "reference-page"`: it gets the same wrapping, in the labels of
its build-sheet blocks too.

Not covered: Chromium only. The width adaptation measured on its own page,
1507 px in a 1440 px window, was not measured again. A topic page without
the reader still keeps inline code on one line; whether a long command
widens it was not measured, and the
[open list](../../open/known-open-after-5.0.0.md) has the point.

## 5.5.0 — text of 11 px or more, lint for records outside `docs/`, a warning for a repeated id

5.5.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it adds
two settings and two browser checks, adds one lint warning and changes how
small labels of the shared theme look. It closes the two findings of
adaptation's review of 23 November 2026 that 5.4.1 left open. The
5.5.0 migration guide has the steps.

- **All text of a page is 11 px or more.**
  [Page design](../../../rules/writing/pages.md#page-design) now states the
  limit for all text; before, it held for chart labels and the drawing labels
  of slide faces only. The owner decided this on 24 November 2026, with two
  things outside the limit: formulas, whose subscripts and superscripts are
  smaller by design, and slide faces, which are scaled pictures of a slide
  and keep their own limit for drawing labels.
- **The theme keeps the limit.** It had 24 font sizes between 9 and
  10.6 px: tree counts, code chips, fold tags, chapter numbers in the
  sidebar, group headings, badges, callout labels, labels on flow arrows and
  the home page, and the classes for drawing text. Each is 11 px now. Inline
  code stays at 0.88 em and stops at 11 px, so code in a small label or a
  table heading no longer renders at 10.1 px; on a slide face it scales with
  the face as before. Measured before the change in headless Chromium, 27
  kinds of text rendered below 11 px on the 61 built pages of the kit's site
  and its starter; text on slide faces was among them and is outside the
  limit. After it, none does on the 60 pages of the kit's site, at 1440 and
  390 px. The eyebrow of the Presentation view's title card was sized in
  container units alone, 4.7 px in a 390 px window; it stops at 11 px now.
- **A browser check lists small text.** `smallText` and `assertTextSize` in
  `tooling/browser_checks.cjs` take a Playwright page, as the
  [reusable browser checks](../../../rules/site/validation.md#reusable-browser-checks)
  describe. They read HTML text whether it is shown or not, generated text,
  and SVG labels at their size on screen. `tests/test_text_size.cjs` runs
  them on every page of the kit's site.
- **Lint reads records outside `docs/`.** `record_roots` in `site.toml`
  names folders and Markdown files whose tracked Markdown joins the link,
  anchor, snippet and figure-reference checks, and `record_roots_exclude`
  names folders or files that stay out, such as `studies/*/results`.
  [Records outside `docs/`](../../../rules/site/authoring.md#records-outside-docs)
  gives the format. Without the setting lint reads what it read before. The
  setting lists no page on the site.
- **Lint warns about an id that a built page carries more than once.** A
  link to such an id reaches only its first element. 5.4.1 numbers repeated
  headings against each other, so the warning finds the rest: raw HTML, a
  `{#id}` that names a taken id, a fragment included twice, two inline
  drawings that share the id of a marker or gradient, and a heading whose
  id is also an id of the page shell. A heading "Top", "Menu", "Sidebar",
  "TOC", "Backdrop" or "Chapter reader" gets such an id; a link to it
  reached the shell before this release as well. On an automatically
  listed page the finding is a note.

A rule of a project that sets one of the raised sizes still wins: the
theme's selectors for them are as before. Nothing checks a project's own
text sizes unless the project calls `assertTextSize` in its browser checks.

Not covered: the checks ran in Chromium only. `smallText` does not read
text in an SVG loaded as an image and does not see a `transform` that scales
HTML text. No project was built against 5.5.0 before the release, so the
number of repeated ids and of small texts on a project's pages is not known.
The shell's ids are not reserved: a heading can still take one, and lint
then warns.

## 5.4.1 — seven corrections from adaptation's accessibility, print and phone review

5.4.1 is a patch release under
[what a version number promises](#what-a-version-number-promises): it
corrects defects, adds no interface and needs no migration step; a project
moves its pin to `v5.4.1`. adaptation reported the defects after a review of
its site on 23 November 2026. Each was measured again on 5.4.0 in headless
Chromium before it was fixed, and `tests/test_page_shell.cjs` now checks them.

- **The closed drawer takes no keyboard focus.** On a page without the
  reader, the home page and the Reference pages, the sidebar slides off
  screen below 900 px. Its links stayed in the focus order: 6 of the first 12
  Tab stops of a home page landed off screen. The closed sidebar is now
  inert, and so is the page behind an open drawer, except its top bar.
  Without JavaScript nothing is inert, because the off-screen links are then
  the only way to the other pages.
- **The menu button is a disclosure control.** It states `aria-controls`
  and `aria-expanded`. Opening the drawer moves focus into it. Escape or the
  backdrop close it and return focus to the button. The button closes it
  too: the drawer covers it for a pointer, but it stays reachable by
  keyboard and screen reader.
- **Source links of a Reference page and code chips are 24 px tall.** They
  were 22.1 and 20.5 px. A chip inside a reader fold was 44 px already.
- **Reference prose wraps a long address.** A page with one long URL was
  1451 px wide in a 390 px window.
- **A formula in a wide table no longer widens the page.** KaTeX hides a
  MathML copy of each formula with `position: absolute`; a formula far right
  in a scrolling table widened the page to 578 px in a 390 px window. The
  kit's own box for a display equation did not show the defect.
- **Print never catches a fade.** The reader opens every fold just before
  printing, and the fold's fade started at opacity .35. Print now switches
  that fade off, and the panel switcher's, which started at .4 the same way.
- **A repeated heading gets its own id.** Two headings with the same text
  had the same `id`, on topic pages and on Reference pages. They are now
  numbered as GitHub numbers them: `result`, `result-1`, `result-2`. The
  build, lint and the record notes number through one function, across the
  tabs of a page too. The first keeps its id, and every id a page had before
  is still one of its ids, so lint passes where it passed. One rare case
  moves where a link lands: after two "Result" headings, a heading whose own
  id is `result-1`, from the text "Result 1" or from an explicit
  `{#result-1}`, now gets `result-1-1`, and `#result-1` reaches the second
  "Result". Lint reads headings line by line and the build reads Markdown;
  where the two disagreed about what a heading is, they still do, and on a
  page with repeated headings such a disagreement now also shifts the
  numbers after it. The [open list](../../open/known-open-after-5.0.0.md)
  names the cases.

A project that worked around these in its own CSS can delete the workaround;
leaving it does no harm. A project script that sets the body class
`nav-open` keeps working: the drawer's state follows the class.

Not covered: the fixes ran in Chromium only. Whether small targets of 5.4.0
failed WCAG 2.5.8 was not established, since its spacing exception may have
applied. Two findings of the same review wait for a minor release: kit text
below 11 px, where no rule covers interface text yet, and lint for records
outside `docs/`.

## 5.4.0 — a page's source for a project's checks

5.4.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it adds a
helper to the stable interfaces and removes nothing. It needs no migration
step; a project moves its pin to `v5.4.0`. adaptation asked for it: its
checks imported two undocumented functions of `tooling/build.py`.

- **New helper `tooling/page_source.py`.** `page_source(path, project)`
  returns a page's frontmatter and its body, up to a `<!-- page-end -->`
  marker, with every include expanded. A problem raises `PageSourceError`,
  whose `problems` names every one. The module reads no environment variable
  when imported. `page_source`, `PageSourceError` and its `problems` join
  the stable interfaces; see
  [a page's source for checks](../../../rules/site/validation.md#a-pages-source-for-checks).
- **One implementation.** `build.py` reads frontmatter, cuts at the page-end
  marker, expands includes and looks up tracked files through the helper's
  functions. The built pages of the kit and of the starter are unchanged.
- **Three build failures get a message in place of a traceback.** An include
  with an absolute path or `..`, an include that cannot be read as text, and
  a link loop are now reported like other include problems, each with its
  include chain, and the build names the problems after them too. The build
  failed in these cases before and still fails.

A project that imports `parse_frontmatter` or `expand_includes` from
`tooling/build.py` switches to `page_source`. Both names still work in
5.4.0, but they were never an interface and may go in any release. They
record a problem in the build's error list and return text all the same, so
a check that calls them can pass on a page whose include is missing;
`page_source` raises.

## 5.3.0 — a plain copy of the bundle for checks, and a lock that proves it opens

5.3.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it adds an
option and an environment variable and removes nothing. It needs no migration
step; a project on 5.2.0 or 5.2.1 moves its pin to `v5.3.0`. adaptation asked
for it: with the page lock on, its checks could not read its published pages.

One change can stop a `check` that passed before, which the promise reserves
for a major release: `check` no longer hands the page lock's passwords to
`build`, `lint` and the declared checks. Only a locked project that ran
`check` with both passwords in the environment and a declared check that
used them is affected; none is known, and the lock is on in no project. Such
a check reads `DOCSITE_PLAIN_BUNDLE` instead.

- **`publish --plain-copy DIR`.** Writes the same bundle, as it is before
  the page lock step, into a second fresh directory outside `--out`. Checks
  that read published pages read it; only `--out` is deployed. Without the
  lock it equals the bundle. The option joins the stable interfaces.
- **`check` names its trial bundle to the project's checks.** Each
  `[[checks]]` command finds the plain copy of the trial bundle in the folder
  that the environment variable `DOCSITE_PLAIN_BUNDLE` names. Up to 5.2.1
  the trial bundle was removed before those checks ran, and a check that
  published for itself failed for a locked site, because it got no
  passwords. The variable joins the stable interfaces.
- **The lock opens what it wrote.** After locking, `publish` opens the keys
  with each password through the key derivation a browser runs, reads every
  locked file back and compares what it opens to with what was locked; a
  page whose Reference section was cut out must go back together to the
  page it was. It fails and publishes nothing on a difference. The check
  runs in Python and does not test the reader script. A locked publish
  derives five keys for this in place of three.
- **`check` keeps the passwords and a foreign bundle folder away from the
  checks.** The lock's two passwords reach its trial publish only, and
  `DOCSITE_PLAIN_BUNDLE` is unset without a trial publish, whatever the
  caller's environment holds.
- **New rule section**
  [Checks that read published pages](../../../rules/site/publication.md#checks-that-read-published-pages),
  with the workflow steps. No check enforces it: keep the plain copy out of
  every uploaded artifact.

A project whose checks read `_site` or publish for themselves can change them
to read `DOCSITE_PLAIN_BUNDLE`, set that variable in its workflow, and drop a
`[[checks]]` entry that only published; with the page lock on it has to. A project without such checks, or
without the lock, changes nothing.

## 5.2.1 — no rule on the lock's passwords

5.2.1 is a patch release under
[what a version number promises](#what-a-version-number-promises): it relaxes
a check, changes nothing for a project that passed before, and needs no
migration step. A project on 5.2.0 moves its pin to `v5.2.1`.

- **`publish` sets no rule on the length or the characters of a page-lock
  password.** Up to 5.2.0 it failed when a password was shorter than 20
  characters, started or ended with whitespace, or held a control or
  invisible character. The owner of the kit decided that the choice of a
  password belongs to the site's owner. `publish` still fails when a password
  is missing, when the two are equal, or when one is not valid UTF-8 text. For a password that starts or ends
  with whitespace or holds a control or invisible character it prints a note
  and goes on: a secret pasted with a line break would lock every reader out
  without any message. The strength of a password is now the owner's
  decision alone; [Limits](../../../rules/site/publication.md#limits) says
  what a short one costs.

## 5.2.0 — figures in a dark and a light theme, and checks before a push

5.2.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it adds
lint warnings, a command, a tooling module and a rule that no check enforces,
and it removes nothing. All three changes were asked for from adaptation.

- **New lint warnings, which fail `--strict`.** A file or folder directly
  under a tooling root that is not tracked yet and that no row of the
  capability map links, and an untracked file whose imports change the
  Imported by column or would bring an import warning. Up to 5.1.0 lint
  passed while such a file was untracked and failed once it was committed.
  A project that runs tooling before lint has Git ignore `__pycache__`;
  lint skips that folder, but not other generated files.
- **New command `check` and an opt-in pre-push gate.**
  `docsite.py check --project .` runs `build`, `lint --strict`, a trial
  `publish` when `[publication]` is configured, and the checks a project
  declares in new `[[checks]]` tables of `site.toml`, and stops at the first
  failure. `hooks/pre-push` calls it before a push and refuses the push
  while tracked files have uncommitted changes; a clone switches the gate on
  with one `git config core.hooksPath` line. The command, the `[[checks]]`
  table with `name` and `command`, and the hook's path join the stable
  interfaces. See
  [one command and a pre-push gate](../../../rules/site/validation.md#one-command-and-a-pre-push-gate).
- **Generated figure files are written in both themes.** `<name>.<ext>` is
  the dark file, which pages show; `<name>.light.<ext>` lies beside it, for
  slides and print. The rule is in
  [generated figures](../../../rules/site/authoring.md#generated-figures). No
  lint check enforces it. Pages and the reader do not change, and `publish`
  does not export a light file, because no page shows it. Lint's
  figure manifest check no longer warns about the light file of a shown
  figure in `docs/figures/` when the manifest gives both the same script.
- **New module `tooling/figure_themes.py`.** A dark and a light palette,
  `matplotlib_rc(theme)` with the settings that colour a matplotlib figure,
  `variant_path` for the naming and `write_both(path, draw)`, which writes
  both files from SVG text or a matplotlib figure. The kit does not depend on
  matplotlib. The module is provisional: its names and the light colours may
  change in a minor release.
- **The dark colours are unchanged**, so existing figures look the same;
  `svg_figures.py` now takes its constants from the dark palette. New is a
  fixed order for series colours: accent, violet, warm, blue. In the dark
  palette violet and blue stay close for a reader with a colour deficiency;
  a dark chart that shows both labels its lines. Every pair of light series
  colours stays apart. `tests/test_figure_themes.py` measures both palettes.
  A project that loads `svg_figures.py` by file path, or keeps a copy of it,
  now also needs `figure_themes.py` beside it.

The 5.2.0 migration guide has the steps.

## 5.1.0 — the Reference section lists named folders only

5.1.0 is a minor release by the owner's decision of 2026-11-15: "this is a
pretty small thing for 6.0". It removes the configuration key
`reference_exclude`, which 5.0.0 added to the stable interfaces; under
[what a version number promises](#what-a-version-number-promises) a removal
makes a release major. The exception rests on one fact: no known project had
moved to 5.0.0 when 5.1.0 was prepared, so no known project that passed
before fails now. A 5.0.0 consumer that names `reference_exclude` gets a
build error that names the replacement.

What changes for a project:

- **The Reference section lists `docs/` only by default.** 5.0.0 listed every
  tracked Markdown file of a project, so a new folder with Markdown was
  published unless the project remembered to exclude it. From 5.1.0 the
  [automatic reference listing](../../../rules/site/authoring.md#automatic-reference-listing)
  takes the tracked Markdown files under `docs/`, or under the folders and
  files a project names instead. Root files such as `README.md` and
  `AGENTS.md` are no longer listed unless named.
- **New setting `reference_roots`.** It names the folders and single Markdown
  files that are listed, as plain paths from the project root; its default is
  `["docs"]`. It joins the stable interfaces as a configuration key. An entry
  that lists no file gets a `NOTE:` line in lint.
- **`reference_exclude` is removed.** A file of a listed folder that must
  stay off the site is named in `private_prefixes` of the `[publication]`
  table. `reference_listing = false` works as before.
- **New optional snapshot of the owner's global agent instructions.** A
  person may add `examples/global-agent-context.md` to their own global agent
  file or replace theirs with it, and the starter's `AGENTS.md` has agents
  offer it; see [the README](../../../README.md#optional-the-owners-global-agent-instructions).

No other command, flag, configuration key or marker changes, and no section
anchor under `rules/` is removed or renamed. The
5.1.0 migration guide has one content step and says
how a project on 4.0.0 combines it with the 5.0.0 guide.

## 5.0.0 — Reference section by default, page lock and Presentation view

[5.1.0](#510--the-reference-section-lists-named-folders-only) narrows the
listing default described here to `docs/` and removes `reference_exclude`.

5.0.0 is a major release under
[what a version number promises](#what-a-version-number-promises) for seven
reasons:

- **A default now publishes more.** Every tracked Markdown file of a project
  becomes a page of its site and is listed in the sidebar's Reference section,
  unless one of the exceptions in
  [automatic reference listing](../../../rules/site/authoring.md#automatic-reference-listing)
  keeps it out. **A private repository with a public site publishes these
  files at its next publish, unless it excludes them or turns the listing
  off.** The first step of the 5.0.0 migration guide
  settles the list before the moved pin reaches a branch that publishes.
- **`publish` refuses a private source page.** `publish` now fails when a
  `[[source_pages]]` table registers a file that the project's own
  `[publication]` `private_prefixes` or `private_suffixes` cover. Up to 4.0.0
  such a page was published. A project in that case passed before and fails
  now.
- **A new lint error for slide faces.** `docsite.py lint` now fails on a
  chapter with more than one slide face, on a face that does not open its
  chapter and on a face outside every chapter. Up to 4.0.0 such a page built
  and linted clean. A project in that case passed before and fails now.
- **The path and evidence adapter hooks and the kept-copy settings are removed.** The kit no longer loads
  a project module named by `path_resolver` or `evidence_validator`, nor the
  evidence adapter's `document_origin`. A `site.toml` that still names one of
  the two settings fails the build, and the links that only the adapter
  resolved fail lint. The owner decided it, asked which of three options: "remove
  all 3". The hooks let a project keep old documents as unedited copies in its
  live tree, which the rule on
  [finished working documents](../../../rules/records.md#finished-working-documents)
  ended in 4.0.0. At this release adaptation still names both settings; ADP
  and Tempo name none. Two settings of the kit's own that served the same
  practice go with them: `evidence_manifests`, which declared collections of
  copies that had to stay byte for byte, and `legacy_files`, which mapped
  single old paths to current files. A `site.toml` that names either fails the
  build the same way. The owner decided it: "Yes, remove both". No known project
  sets either.
- **A new lint error for HTML links to repository files.** Lint now checks a
  link written as `<a href="…">` that points at a repository file, in a topic
  page, a fragment it includes or a registered source page: the target must
  exist, and a fragment into a Markdown file must match an anchor. Up to 4.0.0
  only Markdown links were checked, so a dead HTML link passed strict lint. A
  project in that case passed before and fails now. The owner decided it: "add
  it". Measured on 2026-11-15 with this check: ADP's 129 such links, read from
  its last build output, all resolve;
  adaptation at `e28472e` has 78, of which 42 fail once its path adapter is
  gone, 41 because they name paths only the adapter mapped and one because
  its target is an ignored local file that nothing declares.
- **A new lint error for formulas.** Lint now compiles every formula on the
  built pages with the KaTeX the kit ships, whenever it finds Node.js, and
  fails on a formula that does not compile, on one that Markdown split and on
  an opening delimiter that does not close. Up to 4.0.0 such a formula showed
  as raw text on the page and lint passed. A project in that case passed
  before and fails now. The owner decided to move ADP's own formula test into the
  kit: "lets move it to kit".
- **A new lint error for a missing `tooling_roots`.** Every project now sets
  `tooling_roots` in `docs/site/site.toml`: its tooling folders, or `[]` when
  it has none. Lint fails without it, so every project that passed 4.0.0 fails
  until it adds the line. The owner decided it, asked whether the capability map
  is optional or required: "Required".

Apart from the two adapter settings and the two kept-copy settings, no
command, flag, configuration key or marker is removed.
No section anchor under `rules/` is removed or renamed: every heading of every
file under `rules/` at `v4.0.0` is still present.
`rules/site/authoring.md` gains the sections "Automatic reference listing",
"Capability map settings" and "Formula check", and `rules/site/publication.md`
gains "Page lock" with five subsections. `rules/engineering/code.md` gains
"Where code lives", "Name the need first" and "The capability map";
`rules/experiments/workflow.md` gains "Show the total" and "Step back across
experiments". The new lint errors are the six reasons above; a problem in an
automatically listed file is a lint note, which never fails. The slide-face
checks also add a warning, which fails `lint --strict`, for a number that a
face shows and its chapter does not, and the capability map check adds
errors and warnings for a project that names a tooling folder.

The new top-level `site.toml` settings `reference_listing`,
`reference_exclude`, `formula_check_required` and `tooling_roots` and the `[publication]` key
`lock` join the stable interfaces as configuration keys. `site.toml` has no check for unknown
top-level keys, so a project that already used `reference_listing` or
`reference_exclude` for its own value now fails the build when that value is
not valid for the new setting.

What is provisional:

- **The page lock's rule text.** Details of the
  [page lock](../../../rules/site/publication.md#page-lock) are still being
  finished. This record names its settings; the rule section owns how it
  works and what it does not protect.
- **The capability map's format and check.** The settings `capability_map`
  and `experiment_roots`, the command
  `docsite.py capability-map`, the table's columns and the wording of the
  generated column were tried on the kit's own tooling only. They may change
  in a minor release.
- **What the slide-face number check reads.** Which numbers count as one and
  which are not counted were tried on the faces of the kit's own site, the
  starter and one consuming project. They may change in a minor release; the
  check's level, a warning, and the `data-face-only` mark do not.
- **New generated files and component internals.** `reference.tree.js`,
  `reference.index.html`, the `reference_tree` key of `site-build.json`, the
  components `page-lock.js` and `page-lock.css`, and the reader's new controls
  and classes are build output or theme internals. None is in the
  [stable list](#100--first-stable-version).

Known open points are in the [open record](../../open/known-open-after-5.0.0.md).

Measured by the code review on 2026-11-15: lint on the kit takes 1.52 s
against 1.00 s at 4.0.0, and on a synthetic project with 300 topic pages and
3,051 Python files 32.8 s against 18.0 s, most of the difference from the
automatic Reference listing doubling the built pages.

| Area | Consumer change | Owning contract |
|---|---|---|
| Configuration | Changed default: every tracked Markdown file is a source page with its own public address, listed in the Reference section. Not listed: files inside a Git submodule, the kit's `.docs-kit/` included; files whose path has a folder or file name starting with a dot; files that start with `+++` frontmatter, and topic entry pages; symbolic links and files below one; files that match `reference_exclude`; files that the `[publication]` private prefixes or suffixes cover. A file with `---` YAML frontmatter is listed and shows the frontmatter as text. A `[[source_pages]]` table still wins and is never excluded | [Automatic reference listing](../../../rules/site/authoring.md#automatic-reference-listing) |
| Configuration | New `reference_listing = false` turns the automatic listing off; the site then lists only its `[[source_pages]]` tables, as in 4.0.0. New `reference_exclude = [...]` takes repository-relative glob patterns; `**` spans folders and a pattern ending in `/` matches everything below that folder. A wrong type or pattern fails the build with a `site.toml:` error | [Automatic reference listing](../../../rules/site/authoring.md#automatic-reference-listing) |
| Build | An automatically listed page has a route derived from its path: lowercased parts joined with `.`, ending `.md.html`, so `README.md` becomes `readme.md.html`. Moving or renaming the file changes its address. A collision adds eight hexadecimal digits of the path's SHA-256 and never fails | [Automatic reference listing](../../../rules/site/authoring.md#automatic-reference-listing) |
| Build | An automatically listed page never fails the build. Dead links, missing anchors, external images and images that are unpackageable or not PNG, JPEG, GIF, WebP or AVIF, unsafe raw HTML, a missing level-one heading and bytes that are not UTF-8 are shown tolerantly. The build prints how many problems it tolerated; `lint` prints each as a `NOTE:` line, also under `--strict`. Registered pages keep their strictness | [Automatic reference listing](../../../rules/site/authoring.md#automatic-reference-listing) |
| Build | Raw HTML in an automatically listed file cannot run a script or load content from outside the bundle: it keeps only an allowlist of tags and attributes, without `class`, `style`, `data-` or `on…` attributes; any other tag shows as text, and addresses are read as browsers read them. Registered and topic pages are not filtered | [Automatic reference listing](../../../rules/site/authoring.md#automatic-reference-listing) |
| Theme | The Reference section now ends the sidebar of every page whenever at least one file is listed, also on a site without `[[source_pages]]` tables | [Registered source pages](../../../rules/site/authoring.md#registered-source-pages), [shared reading layout](../../../rules/site/reader.md#shared-reading-layout) |
| Build | On a source page, a link to a tracked Markdown file that is listed automatically now goes to that file's page. In 4.0.0 it was a source link to the repository | [Registered source pages](../../../rules/site/authoring.md#registered-source-pages) |
| Build output | Above 60 listed files, or with the page lock on, the folder tree is written once as `reference.tree.js` and as the page `reference.index.html` in the html root, and each page carries a short form of the section. `site-build.json` gains `reference_tree`, which names both files or is `null`; its `source_pages` also maps every automatic route to its file. The name `reference.index.html` is reserved in that case: another page with that address fails the build with `route collision` | [Registered source pages](../../../rules/site/authoring.md#registered-source-pages) |
| Configuration | Removed: the settings `path_resolver` and `evidence_validator`, and the evidence adapter's optional `document_origin`. A `site.toml` that names either setting fails the build with `site.toml: <setting> was removed in kit 5.0.0`, which points to the migration step, and lint prints that error. The kit resolves links with its own rules only, so a link that only the project's adapter mapped is a dead link or a missing anchor in lint. `content_transform` and `worklog_links_checked_from` stay | [Resources](../../../rules/site/resources.md#resource-closure-and-evidence) |
| Publication | New optional page lock: `lock = true` in `[publication]`, the passwords `DOCSITE_GENERAL_PASSWORD` and `DOCSITE_REFERENCE_PASSWORD` from the environment of the `publish` step, and the optional dependency `requirements-lock.txt`. The general password opens the topic pages; the reference password also opens the Reference pages and the exported Markdown files. It is not access control; its limits are listed in the rule. A project that does not set `lock = true` gets the same bundle as from `publish` without the lock | [Page lock](../../../rules/site/publication.md#page-lock) |
| Publication | `publish` refuses a `[[source_pages]]` table whose file the private prefixes or suffixes cover, with `Private source cannot be published as a page`. Its summary line also counts the automatically listed Reference pages it publishes | [Configured publication](../../../rules/site/publication.md#configured-publication) |
| Publication | Fix: an exported source link carries `data-repo-exported`, and `filelinks.js` leaves it alone. With a source remote, a link to an admitted file such as `tools/fit.py` no longer becomes a GitHub address with a wrong `docs/html/` part. This changes the published bytes of admitted links | [Configured publication](../../../rules/site/publication.md#configured-publication) |
| Publication | Fix for a project without a source remote (`gh_repo = ""`): source links keep their local paths, and HTTP previews no longer rewrite them to GitHub. `publish` rewrites the source links of every generated page in the html root, not only the pages named in `[publication] pages`. A link to a tracked file that is not admitted keeps its local path, which leads outside the bundle | [Tooling and ownership](../../../rules/site/authoring.md#tooling-and-ownership) |
| Reader | New fourth view, Presentation, on pages with at least one slide face: the slide fills the window at 16:9 and the full chapter follows when the reader scrolls. "Presentation" starts at the current chapter, "From start" at the first; the address keeps `?view=present` and the chapter. On such pages the view buttons move into the view menu at 980 px | [Shared reading layout](../../../rules/site/reader.md#shared-reading-layout) |
| Reader | All chapters hides slide faces until its Slides switch shows them. The choice is remembered per page, and printing from All chapters follows it. One chapter, Two chapters and Presentation always show the faces | [Shared reading layout](../../../rules/site/reader.md#shared-reading-layout) |
| Rules | Slide faces get no prescribed arrangement. Each face's layout follows the shape of its content; the faces of a project share a frame: the label row, the title, the scope line, the type roles and the tones. The shared slide components are parts to choose from. A review of existing faces sorts them into three groups: redraw or remove, redesign, keep | [Slide faces](../../../rules/writing/pages.md#slide-faces) |
| Rules | Chapters and slide faces are asked for visual ambition: the most telling picture each claim allows, in the form that fits it, varied across a page. A face is limited to one finding, not to one visual. It may crop, combine, annotate or redraw the chapter's figures and draw numbers the chapter states in a table or in text, using the chapter's numbers and no others | [Page design](../../../rules/writing/pages.md#page-design), [slide faces](../../../rules/writing/pages.md#slide-faces) |
| Rules | A report or message names a file by its full path from the repository root, as a link's text where the reader's tool opens links; a file outside the repository gets an absolute path | [Reporting completion](../../../rules/engineering/handoffs.md#reporting-completion) |
| Rules | Before building supporting code, such as a harness, a judge or a run recorder, an agent writes the need in one sentence that names no experiment and reads the project's capability map. It uses code the map lists as `exists`; otherwise it adds the need to the map's list of needs seen but not built, stops and brings the person three options: build it once as a tool, build the minimum inside the experiment, or do not build. A project with tooling keeps the map at `docs/CAPABILITY_MAP.md`: one table with the columns Need, Code, State and Imported by, and the list of needs seen but not built with the person's decisions | [Name the need first](../../../rules/engineering/code.md#name-the-need-first), [the capability map](../../../rules/engineering/code.md#the-capability-map) |
| Rules | At each attempt an experiment's record gets one line with the running total: attempts, usable results, lines of supporting code and of its tests, and the person's minutes. The total counts the machinery, not the runs, seeds, controls or repetitions; it is information for the person, has no threshold and stops nothing, and an experiment is never weakened to shrink it. After every third finished experiment, or another interval the project names, and whenever the person asks, a fresh agent that only reads looks for needs solved more than once, work the person keeps doing by hand and what the totals show | [Show the total](../../../rules/experiments/workflow.md#show-the-total), [step back across experiments](../../../rules/experiments/workflow.md#step-back-across-experiments) |
| Lint | New error: a chapter with more than one slide face, a face that does not open its chapter and a face outside every chapter, each with the page and the chapter; on an automatically listed page each finding is a note. Lint reads the built pages; a face opens its chapter when nothing readable comes before it there | [Slide faces and decks](../../../rules/site/authoring.md#slide-faces-and-decks) |
| Lint | New warning, which fails `--strict`: a number that a slide face shows and its chapter does not show outside the face, with the page, the chapter and the numbers. It needs no list from the project. Thousands separators, the Unicode minus, trailing zeros and a space before a percent sign do not make two numbers; numbering such as `01`, figure and table numbers, versions and digits after a letter are not counted. `data-face-only="<reason>"` on an element that holds exactly one number on a face accepts that number; lint prints the acceptance as a note, and a mark without one number, without a reason or no longer needed as a warning | [Slide faces and decks](../../../rules/site/authoring.md#slide-faces-and-decks), [module description](../../../tooling/slide_face_checks.py) |
| Browser checks | `slideFaces(page, {within?})` measures faces where the page shows them, in a page at reader widths or in a deck: a stacked face's sideways overflow, text cut off by a box and parts that stick out of the face, as `problems`, besides the 16:9 fit. Per face it also reports `emptyBand`, the height of the largest empty band of the canvas, as information with no threshold, and `drawingText`, the smallest rendered size of a label in the face's inline SVG drawings; a label below the 11 px of the figure rule is a problem, at every width. A face the page does not show has `shown: false`, `chapter` and `problems` only; a harness written for 4.0.0 that reads `fits`, `compact` or `width` checks `shown` first. `settle`, and with it `goHash` and `slideFaces`, waits for running transitions such as the reader's chapter slide. New `assertSlideFaces(page, {within?, expectShown?})` fails with every problem. The kit's own browser review and the starter review call it at 1600 and 390 px | [Reusable browser checks](../../../rules/site/validation.md#reusable-browser-checks) |
| Theme | Fix: in a chapter narrower than 520 px the slide face that opens it bled 22 px into a chapter body padded 14 px, so the chapter scrolled sideways by 8 px and cut the face's edges at phone width. The bleed now matches the padding | [Slide faces](../../../rules/writing/pages.md#slide-faces) |
| Rules | A claim and its limit are one finding: the visual carries the claim and the face shows the limit second, smaller. Two findings that do not depend on each other do not share a title; the face takes the main one and the chapter keeps the other. A stacked face does not overflow sideways, cut text or let a part stick out | [Slide faces](../../../rules/writing/pages.md#slide-faces) |
| Rules | Clarified where the slide-face rule gave two readings: tiles that hold only numbers or counts are boxes, not a visual; the grid of options that may stand as the visual has one column per option and one row per factor, and a list of each factor's levels is not such a grid; in a chapter that teaches, the finding a title states is how the thing works. A notice that a project writes itself for vendored code or data is named after its subject; only files that arrive with third-party code keep their names. A user name inside a path on a page is a name and is replaced before publishing. The accent and warm tones no longer stand for the compared methods; `is-alert` and `is-held` keep their meanings | [Slide faces](../../../rules/writing/pages.md#slide-faces), [README is the bounded exception](../../../rules/documentation.md#readme-is-the-bounded-exception) |
| Rules | Faces are checked in their page as well as in the deck, because page styles add space the deck lacks. A review by eye says for each face what draws the eye first and whether a band of the canvas is empty; "no band left over" and the designer's standard stay judgment with no number. The kit's lint checks the slide-face part of the numbers rule; the ledger of sources stays the project's | [Validation and review](../../../rules/site/validation.md#validation-and-review), [numbers and staleness](../../../rules/records.md#numbers-and-staleness) |
| Configuration | Removed: the settings `evidence_manifests` and `legacy_files`. Lint no longer verifies the bytes of a declared collection of copies, resolves a copy's links from its original path, applies a collection's recorded `source_root` to worklog links, or maps single old paths to current files. A `site.toml` that names either setting fails the build with `site.toml: <setting> was removed in kit 5.0.0`, which points to the migration step. `worklog_links_checked_from` stays the way to stop checking links in old worklog entries; the declared local evidence of `local_artifacts_manifest` and `local_media` is unchanged | [Resources](../../../rules/site/resources.md#resource-closure-and-evidence) |
| Configuration | New top-level setting `tooling_roots`, which every project sets: its tooling folders, or `[]` when it has none; lint fails without it. Optional `capability_map` and `experiment_roots` go with it. A wrong value, or `capability_map` or `experiment_roots` while `tooling_roots` names no folder, fails the build with a `site.toml:` error. With a tooling folder named, lint fails when the map is missing or untracked, when a tracked file or folder directly under a tooling root has no row, when a link in the map is dead wherever it lies, and when the generated Imported by column is out of date; a Python file under a tooling root that imports from an experiment folder, and one under either root that does not parse, is a warning. The new command `docsite.py capability-map` rewrites the Imported by column from Python imports | [Capability map settings](../../../rules/site/authoring.md#capability-map-settings) |
| Rules | An experiment's folder holds only that experiment's own code, inputs and records. Code that other experiments or tools reuse lives in the project's tooling or source tree, and is moved there before a second user imports it, or copied when it sits in a finished experiment | [Where code lives](../../../rules/engineering/code.md#where-code-lives) |
| Rules | A run names its environment by package versions and file hashes and does not copy it. A project keeps one environment per toolchain, and proposes deleting an environment that a new one replaces | [Dependencies](../../../rules/engineering/code.md#dependencies) |
| Build output | Changed shared files get a new `?v=` query on every page that loads them: `base.css`, `chapter-reader.css`, `chapter-reader.js`, `filelinks.js`, `lightbox.js`, `nav.js`, `plot-toggles.js` and `slide-face.css`. A locked bundle also holds `assets/page-lock.js` and `assets/page-lock.css` | [Authoring and configuration](../../../rules/site/authoring.md) |
| Starter | The starter's `site.toml` explains the listing and excludes `CLAUDE.md`, and sets `tooling_roots = []`. The starter adds an empty `docs/CAPABILITY_MAP.md` with a short explanation, linked from `docs/index.md`, and its `AGENTS.md` gains the route "Building tooling, a harness or other supporting code". The guide's text on slide faces describes the layout as one example | [Automatic reference listing](../../../rules/site/authoring.md#automatic-reference-listing), [slide faces](../../../rules/writing/pages.md#slide-faces), [the capability map](../../../rules/engineering/code.md#the-capability-map) |
| Build | Fix: a `**INVARIANT:**` or `**DON'T-REDO:**` marker inside a fenced code block, with backticks or tildes and also one left open to the end of the page, stays text in the block. Up to 4.0.0 it became a card and broke the block, which failed the reader build or showed a stray closing tag. A marker paragraph followed by a fence without a blank line ends where the fence starts. `lint --registry` no longer lists a marker inside a fenced block or a code span, and lint no longer warns about a line that names the markers in code spans | [Rules for changes and chronology](../../../rules/documentation.md#rules-for-changes-and-chronology) |
| Theme | Fix: in the zoomed figure the plot toggle chips show the colour of their series; up to 4.0.0 every dot there was grey, because the lightbox built its chips on a copy of the figure that was not yet in the page, and a detached element has no computed colour. A chip keeps its label on one line, and the zoomed figure's chip bar spans the window less a margin and wraps whole chips; up to 4.0.0 the bar was half the window wide, so at 390 px a label such as "Menger joints (default)" broke inside its chip. A click beside the chips still closes the zoomed figure | [Authoring paths](../../../rules/site/authoring.md#authoring-paths) |
| Lint | New error: a link written as HTML with a double-quoted `href`, `<a href="…">`, to a repository file whose target does not exist, or whose fragment into a Markdown file matches no anchor. Lint reads the source links the build marked in the built pages, so it uses the build's resolution, with a source remote and without one. It covers topic pages, the fragments they include and registered source pages; the message names the page's source, the built page and the repository path. On an automatically listed page the problem is a note; links in worklog entries before `worklog_links_checked_from` are not checked. A built relative link without a source remote is no longer also reported as `dead relative href` | [Authoring paths](../../../rules/site/authoring.md#authoring-paths) |
| Lint | New error: a formula on a built page that does not compile with the kit's KaTeX, with KaTeX's message; a formula that Markdown split with markup; an opening `$$` or `\(` whose closing delimiter is not in the same text. Each names the page's source, the built page and the formula. Lint finds the formulas as the page's renderer does, on every page that loads it, and compiles them in Node.js: `DOCS_NODE`, or `node` on `PATH`. Building still needs no Node. Without Node, or with one that cannot run the compiler, lint prints a note and passes; with the new setting `formula_check_required = true` it fails, so that a project's checks cannot skip the check silently. After the check lint prints how many formulas compiled. A project test that compiles its formulas itself may be dropped | [Formula check](../../../rules/site/authoring.md#formula-check), [mathematical explanation](../../../rules/writing/math.md#mathematical-explanation) |
| Kit checks | `requirements-lock.txt` pins `cryptography` 50.0.2 for the page-lock checks; the Pages workflow installs it. New checks: `tests/test_formula_checks.py`, `tests/test_reference_listing.py`, `tests/test_capability_map.py`, `tests/test_page_lock.py`, `tests/test_slide_face_checks.py`, `tests/test_markers.py`, `tests/test_source_links.py`, the WebCrypto cross-check and two browser suites, `tests/test_reference_tree.cjs` and `tests/test_page_lock_browser.cjs`. `tests/test_browser_checks.cjs` now checks stacked slide faces at 390 px and the plot toggle chips in the zoomed figure | [README](../../../README.md#develop-the-kit) |
| Kit site | New page for people, "Approval that failed open", and its record: how supporting code piled up in ADP, the project the kit was extracted from, measured from its Git history, and which kit rules answer each pile. Its figures are generated from the measurement by a script beside the record, which `tests/run_checks.sh` runs with `--check`. No consumer change | [Approval that failed open](../approval-failed-open/approval-failed-open.md) |

## 4.0.0 — finished working documents, neutral theme names and group colours

4.0.0 is a major release under
[what a version number promises](#what-a-version-number-promises) for one
reason: it removes a section anchor under `rules/`. `rules/records.md` loses
`#evidence-identity-and-frozen-records`; its section is replaced by
[finished working documents](../../../rules/records.md#finished-working-documents),
which says the opposite: a finished plan, decision record, review or
coordination note is deleted and cited from Git, not kept as an unedited copy.
Lint fails on a Markdown link to the old anchor until the project repoints it;
links written as HTML `<a href>` are not checked. No other anchor under
`rules/` changed, and no command, flag, configuration key, marker or adapter
signature is removed. The new `build --check-reader` flag and the new
`site.toml` settings `worklog_links_checked_from`, `[group_colors]` and
`[plot_toggle_labels]` join the stable interfaces. A project that already
used one of these three names as a top-level `site.toml` key for something
else fails the build until it renames its own key. Follow the 4.0.0 migration guide.

Removed or renamed interfaces, with their status under the
[stable and provisional interfaces](#100--first-stable-version):

- The section anchor `rules/records.md#evidence-identity-and-frozen-records`:
  stable, removed. This makes the release major.
- The CSS variables `--adp` and `--ada`: theme internals, never listed as
  authoring markup, so provisional. Renamed to `--accent` and `--secondary`,
  which they only pointed to.
- The classes `badge adp`, `badge ada`, `card ada`, `band-adp`, `band-ada`,
  `b-adp` and `b-ada`: theme class names outside the documented authoring
  markup, so provisional. Renamed to `badge accent`, `badge secondary`,
  `card secondary`, `band-accent`, `band-secondary`, `b-accent` and
  `b-secondary`, with the same styling. The new variable and class names are
  provisional as well: no guide under `rules/` lists them as authoring markup.
- The colours of the navigation groups `method`, `road`, `racing`, `sim` and
  `related work`, hard-coded in four theme stylesheets: provisional theme
  styling, removed. `[group_colors]` replaces them.
- The `reader-drawer-pin` button: a theme class, provisional, removed. The
  reader built it and never added it to the page.
- The chip labels of nine plot group keys in `plot-toggles.js`, such as
  "Menger joints (default)" for `menger`: undocumented component internals,
  so provisional, removed. `[plot_toggle_labels]` replaces them.

No lint or build check reports a project that still uses one of the renamed
theme names; the element only loses its style. The migration guide gives a
search for each.

| Area | Consumer change | Owning contract |
|---|---|---|
| Rules | Removed: the section "Evidence identity and frozen records". New: finished working documents. A plan, decision record, review or coordination note is deleted once its work has landed and its lasting content is in the owning record, with the person's approval; Git keeps it, and whatever still needs it cites the commit and path. No unedited copy stays in the tree or moves into an evidence folder | [Finished working documents](../../../rules/records.md#finished-working-documents), [rules for changes and chronology](../../../rules/documentation.md#rules-for-changes-and-chronology) |
| Rules | Run output that a stated number or verdict rests on is tracked in the experiment directory before the experiment is reported complete; a claim that rests on output only in an untracked folder is not measured. Keeping run output outside Git is the person's decision, recorded as an unresolved choice until answered. The 3.2.1 sentence that let repository size decide where material is stored is gone | [Numbers and staleness](../../../rules/records.md#numbers-and-staleness) |
| Rules | Uncommitted code of a run is kept as a diff against the commit the run started from, with new files and submodule changes; a run does not copy the working tree, and an unavoidable copy holds no ignored files. A plan, protocol or review document that a run recorded by hash is identified by its commit, path and hash | [Numbers and staleness](../../../rules/records.md#numbers-and-staleness) |
| Rules | Work alone happens in the project's checkout on its current branch. A separate branch or worktree is used only when other work changes the same repository at the same time, when a running job depends on files the work would change, when the project's workflow asks for one, or when the person asks for one | [Parallel work](../../../rules/engineering/delivery.md#parallel-work) |
| Rules | A question for the person that is not answered before work stops is written into open work as an unresolved choice, routed from `OPEN.md` | [Decisions and blockers](../../../rules/engineering/delivery.md#decisions-and-blockers) |
| Rules | New section: scratch files. An agent deletes the untracked drafts, review captures and temporary test folders its own work created, without approval; run output is never scratch. A record cites no scratch file by path or hash | [Scratch files](../../../rules/engineering/handoffs.md#scratch-files), [validation and review](../../../rules/site/validation.md#validation-and-review) |
| Rules | A full refactor deletes a caller that is a finished probe or one-time script instead of updating it, when nothing imports it, no rerun is planned and its result is recorded with a source pin; claims that rest on it are historical from then on. A source pin still stands for code after the code is deleted from the current tree | [Refactoring over compatibility](../../../rules/engineering/code.md#refactoring-over-compatibility), [Numbers and staleness](../../../rules/records.md#numbers-and-staleness) |
| Rules | New section: dependencies. Every dependency is declared in the project's dependency file and installed; a pinned Git submodule counts as declared | [Dependencies](../../../rules/engineering/code.md#dependencies) |
| Rules | A repository has one `README.md`, at its root; any other folder's guide is named after its subject. Not enforced by lint; the conformance check lists it | [README is the bounded exception](../../../rules/documentation.md#readme-is-the-bounded-exception), [conformance](../../../rules/conformance.md) |
| Rules | A page that explains how something works names the people who do the work by role, not by name | [Page design](../../../rules/writing/pages.md#page-design) |
| Rules | Slide faces are added only when the person says yes, after the chapters are built. A face shows one finding with a real visual; a face whose main area only repeats its title and lead in boxes is removed. A missing figure is work for the page author, made from what exists | [Slide faces](../../../rules/writing/pages.md#slide-faces), [figures](../../../rules/writing/figures.md#figures-and-comparisons) |
| Rules | A generated figure names its generator and its input data; the manifest no longer records revision, date or output hash, which Git holds. Lint reads only `script`, as before | [Figures](../../../rules/writing/figures.md#figures-and-comparisons) |
| Rules | The path and evidence adapters exist only for projects that keep old documents whose links name old paths; a project removes its adapter once no record that is not edited afterwards names an old path. The hooks still work in 4.0.0, and the kit removes each one once no project uses it | [Resources](../../../rules/site/resources.md#resource-closure-and-evidence) |
| Configuration | New optional `worklog_links_checked_from = "YYYY-MM-DD"`: lint checks links only in worklog entries dated on or after that day. Any value but a `YYYY-MM-DD` date is an error | [Resources](../../../rules/site/resources.md#resource-closure-and-evidence) |
| Configuration | New optional `[group_colors]` table: one hex colour per navigation group, written to `assets/group-colors.css` and linked on every page after `base.css`. The build rejects a value that is not a table, a colour that is not a 3, 4, 6 or 8 digit hex colour, and a name no visible `[[nav]]` entry uses. Groups without an entry take the `nav.js` tones | [Authoring paths](../../../rules/site/authoring.md#authoring-paths) |
| Build | A worklog registered as a source page applies `worklog_links_checked_from`: in an entry dated before that day, a link or image whose target is gone renders as its text, unlinked, in `<span class="link-gone">` with a dotted underline from `base.css`, and a fragment into a registered page is not checked. Links whose target exists stay links; newer entries fail on a missing target as before. The build, not only lint, now rejects a value that is not a date | [Resources](../../../rules/site/resources.md#resource-closure-and-evidence) |
| Configuration | New optional `[plot_toggle_labels]` table: one chip label per plot group key for pages that load `plot-toggles`, written into each such page as a JSON block. The build rejects a value that is not a table and a label that is not text | [Authoring paths](../../../rules/site/authoring.md#authoring-paths) |
| Command | New `docsite.py build --project . --check-reader`: renders every topic page with and without the chapter reader, writes nothing and exits with status 1 when the reader changes a page's content | [Validation and review](../../../rules/site/validation.md#validation-and-review) |
| Theme | `--adp` and `--ada` renamed to `--accent` and `--secondary`; seven classes renamed, as listed above. The hard-coded colours of five group names are gone, so those groups take `nav.js` tones until the project sets `[group_colors]`; with the table, their home-map card edges take the group colour. The unused pin button is removed | [Authoring paths](../../../rules/site/authoring.md#authoring-paths) |
| Theme | `plot-toggles.js` no longer holds the labels of nine group keys, which were one project's plot series; without `[plot_toggle_labels]` a chip shows its group key | [Authoring paths](../../../rules/site/authoring.md#authoring-paths) |
| Theme | New slide-face classes `slide-points` and `slide-facts`, and a keyed `figcaption.slide-legend` inside `slide-figure` | [Slide faces and decks](../../../rules/site/authoring.md#slide-faces-and-decks) |
| Build output | Changed shared files get a new `?v=` query on every page: `base.css`, `chapter-reader.css`, `chapter-reader.js`, `panel-switcher.css`, `plot-toggles.js`, `slide-face.css`, `home.css`, `build-sheet.css` and three font `SOURCE.txt` notices. A site with `[group_colors]` gains `assets/group-colors.css`; no other built file is added or removed | [Authoring and configuration](../../../rules/site/authoring.md) |
| Lint | A configuration error in `site.toml` was reported as a stale site; lint now prints the build's error | [Validation and review](../../../rules/site/validation.md#validation-and-review) |
| Starter | The guide page's two slide faces are rebuilt around SVG figures in two new fragments. The starter router is unchanged | [Slide faces](../../../rules/writing/pages.md#slide-faces) |
| Kit checks | Node checks of the reader, fold controls and panel switcher run in an imitation page without a browser; a test checks that a built site ships the kit's component files unchanged | [README](../../../README.md#develop-the-kit) |
| Kit checks | The browser suites load Playwright from the kit's own `node_modules/`, installed by `npm ci` from a root `package.json` and `package-lock.json` that pin version 1.62.1; the Pages workflow installs from the same files. `DOCS_PLAYWRIGHT` and `DOCS_CHROMIUM` are gone. Only kit development is affected: building a site needs no Node.js | [README](../../../README.md#develop-the-kit) |

## 3.2.1 — rule wording corrected

3.2.1 is a patch release under
[what a version number promises](#what-a-version-number-promises): it corrects
rule text, changes no tooling, and needs no migration step.

- [Rules for changes and chronology](../../../rules/documentation.md#rules-for-changes-and-chronology)
  said that `INVARIANT` and `DON'T-REDO` markers must not appear on rendered
  pages. The build renders a marker at the start of its own
  paragraph as a labelled card, and lint says that such declarations belong on
  pages. The rule now says what the tooling does: a page may carry a marked
  statement as an unindented paragraph of its own, followed by a blank line.
  Anywhere else, such as inside a sentence, a list item or a quote, the raw
  label still shows. ADP met the disagreement: 28 of the 35 markers on seven
  of its pages already rendered as cards.
- Two sentences used "evidence" for different things, and together they read
  as a contradiction. [Rules for changes and chronology](../../../rules/documentation.md#rules-for-changes-and-chronology)
  now says that its limit concerns byte-exact copies of superseded documents,
  kept for the purposes that
  [evidence identity and frozen records](https://github.com/davszi/documentation-kit/blob/v3.2.1/rules/records.md#evidence-identity-and-frozen-records)
  names, and that it does not shorten what an experiment retains.
  [Numbers and staleness](../../../rules/records.md#numbers-and-staleness)
  gains the principle behind it: repository size decides where an
  experiment's material is stored, not whether it is kept, and material held
  outside Git is located and identified from the experiment directory.
- [Numbers and staleness](../../../rules/records.md#numbers-and-staleness)
  listed "producing code" and "source pins" side by side and did not say when
  one replaces the other. It now does: a pin stands for code in the repository
  when the run started from a clean tree with its submodule pointers
  committed, the commit stays reachable on a branch or tag that is never
  rewritten, and the experiment directory records the pin, the command and the
  input identities.
  Uncommitted code, or code outside the repository, is kept as a copy or a
  diff. A project need not copy its source into every run folder.
- [Rendered pages are for people](../../../rules/documentation.md#rendered-pages-are-for-people-records-stay-markdown)
  told a project to preserve a hidden stub while dated or frozen links depend
  on a removed page, while
  [refactoring over compatibility](../../../rules/engineering/code.md#refactoring-over-compatibility)
  leaves such a choice to the owner and tells it to add no redirects when
  compatibility is not needed. The first rule now defers to the second: the
  owner chooses between a hidden stub, which keeps the published address, and
  the project's path adapter, which keeps the links resolving for lint and
  lets the address go. Lint rejects an uncovered link in the files it checks.

## 3.2.0 — topic group folders and folded navigation groups

3.2.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): it adds two
optional settings to the stable interfaces, and a project that sets neither
builds the same pages, addresses and sidebar as before. The
3.2.0 migration guide gives the steps.

- `topic_group_folders = ["parked"]` in `docs/site/site.toml` lets topic
  folders live one level deeper, at `docs/topics/<group>/<topic>/index.md`.
  A nested topic counts like any other in the build, in lint, in the
  record-or-`page_only` check and in the lint notes. Its address stays
  `<topic>.html`, so moving a topic into a group folder changes no published
  address. [Topic group folders](../../../rules/site/authoring.md#topic-group-folders)
  has the rules: one group level, no Markdown file directly in a group folder,
  and no two topics with the same folder name.
- `folded_groups = ["parked"]` folds the named navigation groups in the flat
  site tree, on pages with and without the chapter reader. A folded group is
  closed unless it holds the current page, remembers a reader's choice in the
  browser and works without JavaScript.
  [Authoring paths](../../../rules/site/authoring.md#authoring-paths) describes
  it beside `nested_nav`, which folds every group and only on pages without
  the reader.
- Lint prints a note for a page two levels below `docs/topics/` whose parent
  folder is not a declared group folder and has no page of its own. Such a
  page was never built, and before this release nothing said so. The note
  never fails lint.

`site.toml` has no check for unknown top-level keys, so a project that already
used a key named `topic_group_folders` or `folded_groups` for something else
must rename its own key.

ADP asked for both settings, to keep four parked topics apart from its current
ones in the source tree and in the sidebar.

## 3.1.0 — one site name in the sidebar header, two lint warnings relaxed

3.1.0 is a minor release under
[what a version number promises](#what-a-version-number-promises): the header
change alters how the shared theme looks, every key still parses and no project
that built before fails. One stable key loses its effect, as the first item
says. The 3.1.0 migration guide gives the steps.

- The sidebar header shows the site's name on every page: `home_label`, or
  `title` when `home_label` is not set or blank. Up to 2.0.0 a page with the
  chapter reader showed `home_label` in its drawer and a page without the
  reader showed its own `brand` frontmatter. 3.0.0 showed the page's `brand`
  everywhere, so a project whose pages set different values got a header that
  named the current page while linking to the home page. 3.1.0 returns to one
  name for the site and applies it to every page.
- The page frontmatter key `brand` is deprecated. It is still accepted and has
  no effect; there is no per-page replacement. Registered source pages, which
  showed `title`, now show `home_label` too when it is set.
- The browser stores a reader's open navigation groups and pinned drawer under
  the site's name. A project that changes or removes `home_label` resets those
  two saved preferences once for its readers.
- A one-character `brand_mark` is drawn larger. At the size meant for two or
  three characters it was faint in its tile.
- A link to a file that the local-artifact manifest lists under
  `omitted_files` now gets a note when the file is absent. It was a warning,
  so `lint --strict` failed on a state the project had declared on purpose.
  A missing file that the manifest does not list is still an error.
- Lint no longer warns about a worklog entry without a commit hash. The check
  recognised only entries written as a bold bullet, so it skipped every other
  entry, and an append-only worklog could never clear its old hits. The rule
  that a landing records its commit stays in
  [rules for changes and chronology](../../../rules/documentation.md#rules-for-changes-and-chronology).
- Two migration guides gain an instruction that ADP's upgrade showed was
  missing. The 2.0.0 guide tells a
  project to add the router rows for the two experiment guides and to compare
  its router with the starter's. The
  3.0.0 guide says that a link about the
  experiment floor goes to the experiment workflow guide, not to the figures
  guide that the anchor table names.

The starter no longer sets `home_label`, and neither the starter pages nor the
kit's own pages set `brand`. [What a version number promises](#what-a-version-number-promises)
gains the patch level.

## 3.0.0 — router anchors removed, topic records and repository files in the sidebar

3.0.0 is a major release under
[what a version number promises](#what-a-version-number-promises) for one
reason: it removes section anchors under `rules/`. `rules/writing.md` and
`rules/maintenance.md` lose their section anchors, sections move out of
`rules/documentation.md` and `rules/writing/explanations.md`, and
`rules/writing/evidence.md` is removed. Lint fails on a Markdown link to an old
location until the project repoints it; links written as HTML `<a href>` are
not checked. No command, configuration key, marker or adapter signature is
removed.
Follow the 3.0.0 migration guide.
One check can fail a strict lint run: a topic page without a record
must add one or declare `page_only`. Two provisional tooling modules that no
known consumer imported are removed. A project that wants to keep the
∿ sidebar mark sets `brand_mark = "∿"`. Build-sheet flows now stack
vertically when their chapter card or page is narrow; grids, checks and
chapter headlines follow the card's width; box lists use dashes and tinted code
chips, and code keeps its case inside uppercase titles.

| Area | Consumer change | Owning contract |
|---|---|---|
| Sidebar | A site with at least one `[[source_pages]]` entry gets a **Reference** section after its navigation: records with `pinned = true` listed first, then a **Browse by folder** tree of every registered file, closed on pages for people. Sites without registered files are unchanged | [Registered source pages](../../../rules/site/authoring.md#registered-source-pages) |
| Assets | Pages load shared assets with a content-hash query, `assets/<file>?v=<hash>`, so browsers fetch a changed stylesheet or script after a rebuild; unchanged assets stay cached | [Authoring and configuration](../../../rules/site/authoring.md) |
| Sidebar header | The ∿ mark is no longer shared: optional `brand_mark` sets a project's own mark (up to three characters or a tracked SVG); without it the mark is the title's initials. To keep ∿, set `brand_mark = "∿"`. The reader drawer shows the same mark and name as other pages and no longer shows a chapter counter; hiding the menu applies across the site instead of per page. Groups without a CSS colour get tones in order | [Authoring and configuration](../../../rules/site/authoring.md) |
| Topics | Every topic has a record; a topic page without one declares `page_only = "<reason>"` in its frontmatter. Lint warns about a topic page with neither, so `--strict` fails until the project adds a record or the declaration | [Rendered pages are for people](../../../rules/documentation.md#rendered-pages-are-for-people-records-stay-markdown) |
| Lint | When a record section changes, lint prints notes naming the pages that link to it; `--since <rev>` compares with an older commit. Notes never fail lint | [Rendered pages are for people](../../../rules/documentation.md#rendered-pages-are-for-people-records-stay-markdown) |
| Lint | New optional setting `page_number_notes = true`: lint prints a note for each number in a topic page's prose that none of the page's linked records state. Values shown as code, labels, versions, dates and ratios are not read; a page that links no record is skipped. Notes never fail lint. Off by default, and not meant for pages that report measurements from experiment data | [Rendered pages are for people](../../../rules/documentation.md#rendered-pages-are-for-people-records-stay-markdown) |
| Reader rule | The sidebar docks by default on screens wider than 900 px; the guide now states the value the shared reader already used | [Shared reading layout](../../../rules/site/reader.md#shared-reading-layout) |
| Conformance | New guide: the project conformance check to run when a kit pin moves or a repository changes hands; the starter router routes to it | [Project conformance check](../../../rules/conformance.md) |
| Configuration | A registered source page no longer needs a `[[nav]]` entry; topic pages still do. `[[source_pages]]` accepts optional `pinned = true` | [Registered source pages](../../../rules/site/authoring.md#registered-source-pages) |
| Rules | Removed: the stub headings in `rules/writing.md` and `rules/maintenance.md`, which only forwarded old links. Both files are now plain indexes of the focused guides. A link to one of their former anchors must point at the focused guide's own section; links to the files without an anchor still work | Router anchors |
| Rules | Records and pages are documented in a fixed order: the working agent writes the record first, and a page for people is made on request, by a separate agent where the runtime supports delegation. New guide `rules/records.md` gathers what a record needs; `rules/writing/` now covers pages; its rules about what a code excerpt, a formula or an experiment visual may claim still apply to records. `rules/writing/evidence.md` is removed and six sections moved, so links to them must be repointed. The starter router has three documentation rows in place of two | [Record first, page on request](../../../rules/documentation.md#record-first-page-on-request), sections that moved |
| Theme | Sidebar groups are toned sections, wrapped in `div.nav-section` in the built HTML. The home hero (`.home-hero`) lays out in two columns with a larger headline. Numbered steps in build-sheet boxes show their number in the box's tone | [Shared reading layout](../../../rules/site/reader.md#shared-reading-layout) |
| Rules | The Git guide now says what the pin check always did: it counts the kit's remote branches, not tags | [The shared kit submodule](../../../rules/engineering/git.md#the-shared-kit-submodule) |
| Rules | Every visual change is reviewed by eye before it is reported done, from whole-element captures at each supported width and reader view | [Validation and review](../../../rules/site/validation.md#validation-and-review) |
| Rules | A worklog entry and its commit message cover the same landing on purpose and are written in the same step. `OPEN.md` format, which lint already checked, is now stated | [Rules for changes and chronology](../../../rules/documentation.md#rules-for-changes-and-chronology), [open work](../../../rules/documentation.md#from-open-work-to-subject-knowledge) |
| Starter | The home page links `../PROJECT_CONTEXT.md`; the 2.0.0 starter linked a file that does not exist. The reading index has three documentation rows in place of two | Starter home link, reading index |
| Build fix | A paragraph that follows a fold now renders as Markdown, with or without a blank line after the closing marker. Before, the paragraph, typically a "Full guide" line with links, appeared as raw text. Pages with such paragraphs change in the built output | [Story and reading layers](../../../rules/writing/explanations.md#story-and-reading-layers) |
| License | The kit's own rules, tooling, theme and starter are under the MIT License; bundled fonts and KaTeX keep their own licenses. Earlier versions granted no license. Every built site gains one file, `html/assets/documentation-kit/LICENSE`; a project asset with that output name fails the build | [License](../../../README.md#license) |
| Tooling | Removed: `tooling/number_ledger.py` and `tooling/verbatim_blocks.py`, both provisional since 1.0.0. The rule that a redesign records number sources in a ledger and locks kept blocks stays; each project keeps its own ledger format and checks. `tooling/svg_figures.py` stays | [Numbers and staleness](../../../rules/records.md#numbers-and-staleness) |

## 2.0.0 — source pages, kit website, configured publication and compatibility removals

2.0.0 is a major release because it breaks the 1.x contract in two places,
under [refactoring over compatibility](../../../rules/engineering/code.md#refactoring-over-compatibility):
the exporter no longer renames or relocates files, and the old local-artifact
manifest location is no longer read. `docsite.py lint` also fails a project
whose pinned kit commit is on no remote branch of the kit. Everything else adds
to the 1.x surface. Every consumer follows the
2.0.0 migration guide; a consumer that uses neither
removed form only adds one router row. The 1.0.0 stable and provisional
interfaces below still apply to 2.x, apart from these removals.

| Area | Consumer change | Owning contract |
|---|---|---|
| Configuration | Optional `[[source_pages]]` tables render an existing tracked Markdown file as a whole-file page at a chosen route; links and media resolve from the file's own folder | [Registered source pages](../../../rules/site/authoring.md#registered-source-pages) |
| Build checks | Fragments into a registered page, and every fragment a registered page links, must match a rendered anchor; registry, containment and route-collision errors fail the build | [Registered source pages](../../../rules/site/authoring.md#registered-source-pages) |
| Lint | Registered files' Markdown links are checked as ordinary records | [Registered source pages](../../../rules/site/authoring.md#registered-source-pages) |
| Theme | Additive `base.css` rules for the source line (`.source-origin`) and the opt-in `reference-page` body class, whose Markdown tables also get the labelled narrow-screen scroll region; existing pages render unchanged | [Registered source pages](../../../rules/site/authoring.md#registered-source-pages) |
| Build manifest | `site-build.json` gains a `source_pages` map from route to source file | [Registered source pages](../../../rules/site/authoring.md#registered-source-pages) |
| Navigation | Optional `nested_nav = true` folds navigation groups and nests the current page's sections under its entry; the flat tree remains the default | [Authoring paths](../../../rules/site/authoring.md#authoring-paths) |
| Reader | A registered page with `reader = true` merges a short opening and its source line into the first chapter; longer openings stay a separate chapter | [Registered source pages](../../../rules/site/authoring.md#registered-source-pages) |
| Sidebar | A registered page without the reader that is listed in the navigation keeps the site tree in its sidebar, marked as current; hidden registered pages, and pages under `nested_nav`, still list their sections | [Registered source pages](../../../rules/site/authoring.md#registered-source-pages) |
| Theme fixes | A carousel inside a build-sheet grid figure now shows one slide at a time (its rule outranks `.bs-grid figure img`); the reader help describes docking with `«` and `☰` instead of a pin button that is not shown | [Reader](../../../rules/site/reader.md#shared-reading-layout) |
| Repository | Extraction history is removed: `provenance.json`, `verification/`, `preview/`, the extraction record and `rules/extraction-map.md`. Nothing consumers run or route to used them; they remain at the `v1.1.0` tag | [Kit context](../../KIT_CONTEXT.md) |
| Starter | Entry files are stored as `*.tmpl` and written under their real names by `init`, which gains `--title` and `--repository` for `site.toml`; generated projects are unchanged apart from those values | [Start a project](../../../README.md#start-a-project) |
| Lint | Optional `open_work` setting names the open-work file (default `docs/open/OPEN.md`); every worklog check now honours the existing `worklog` setting | [Resources and evidence](../../../rules/site/resources.md) |
| Repository | The kit's own entry files are `docs/KIT_CONTEXT.md`, `docs/KIT_INDEX.md`, `docs/KIT_WORKLOG.md` and `docs/open/KIT_OPEN.md`; its `AGENTS.md` and `CLAUDE.md` state they apply only to the kit repository | [Kit context](../../KIT_CONTEXT.md) |
| Engineering guide | New "Refactoring over compatibility" section in the code guide: ask the owner, with evidence, before changing a form others may still use; once the owner decides no compatibility is needed, update every reference and remove the old form. The documentation guide no longer allows compatibility routes by default | [Refactoring over compatibility](../../../rules/engineering/code.md#refactoring-over-compatibility) |
| Publication export | Removed: `export_pages` no longer takes `page_routes`; every generated file keeps its name. `public_files` is a list of tracked paths published at the same path, not a mapping | [Publication export](../../../rules/site/publication.md) |
| Evidence configuration | Removed: an absent `docs/evidence/local-artifacts.json` no longer falls back to `docs/project/local-artifacts.json`. The resources guide records why the path adapter is kept and when a project removes it | [Resources and evidence](../../../rules/site/resources.md#resource-closure-and-evidence) |
| Publication command | New `docsite.py publish --project . --out _site` builds and exports a fresh public bundle configured by `[publication]` (`assets_manifest`, `pages`, `private_suffixes`, `private_prefixes`); other keys fail. `site-build.json` gains `resource_origins` | [Configured publication](../../../rules/site/publication.md#configured-publication) |
| Kit pin | `docsite.py lint` fails when a consumer's pinned kit commit is on none of the kit's remote branches. The Git guide forbids commits inside `.docs-kit` and the starter router routes kit changes there | [The shared kit submodule](../../../rules/engineering/git.md#the-shared-kit-submodule) |
| Kit website | The kit builds its own reference site from the repository root | [Website record](../website/website.md) |
| Experiment guides | New shared guides: experiments are investigations or qualifications, start small and state a budget; a pre-stated bar and verdict are required for confirmatory investigations and qualifications; terms for learned or fitted models, such as final runs, are scoped to their own section; claim-scoped verification and regression gates; routes added to the starter's `AGENTS.md` | [Workflow](../../../rules/experiments/workflow.md), [verification](../../../rules/experiments/verification.md) |

When the kit website was added, the starter's generated pages were
byte-identical to 1.1.0 output, with only `assets/base.css` and
`site-build.json` differing; later 2.0.0 changes were not compared byte for
byte. Validation is recorded in the
[worklog](../../KIT_WORKLOG.md#2026-11-07--build-the-kits-reference-website).

## 1.1.0 — focused engineering and documentation guides

1.1.0 adds compatible policy routes and optional evidence configuration to the
1.0.0 stable surface. Existing commands, configuration and adapter signatures
remain available. Follow the 1.1.0 migration guide; adopting
the kit does not require moving an existing consumer's documentation layout.

| Area | Consumer change | Owning contract |
|---|---|---|
| Engineering and delivery | Focused code, performance, execution, delivery and handoff guides; shared Git rules require an explanatory commit body and explicit ownership of shared staging | [Engineering guides](../../../README.md#focused-guides), [Git](../../../rules/engineering/git.md) |
| Contributor entrypoints | One task-triggered `AGENTS.md` router, with a bare `@AGENTS.md` import for Claude; revised starter orientation and reading index | [Agent entrypoints](../../../rules/documentation.md#agent-entrypoints-import-versus-point) |
| Writing and site ownership | Focused `rules/writing/` and `rules/site/` guides; original writing/maintenance routes and their anchors remain available (the anchors until 3.0.0) | [Writing](../../../rules/writing.md), [site](../../../rules/maintenance.md) |
| Visual and evidence guidance | Figures lead mechanism/geometric explanations; scope stays beside evidence; representation follows the question; failed attempts and original settings remain with their evidence | [Page design](../../../rules/writing/pages.md#page-design), [figures](../../../rules/writing/figures.md#figures-and-comparisons), [evidence](../../../rules/records.md#numbers-and-staleness) |
| Optional project layout | New starter uses `docs/PROJECT_CONTEXT.md` and `docs/index.md`; existing project destinations and historical routes stay project-owned | [Canonical homes](../../../rules/documentation.md#canonical-homes), optional layout migration |
| Local media inventories | Optional `local_artifacts_manifest` selects the inventory path; omitted settings retain the legacy fallback and explicitly missing configured files fail | [Resources](../../../rules/site/resources.md#resource-closure-and-evidence) |
| Exact source snapshots | Optional evidence-adapter `document_origin(path, *, root)` preserves registered snapshot origins, with containment checks and all link/anchor/snippet validation retained | [Evidence adapter](../../../rules/site/resources.md#resource-closure-and-evidence) |

### Validation and adoption scope

The integrated kit passed starter strict lint with zero warnings, all 86 Python
tests, reader-content preservation and both Node checks. Real Chromium checks
covered 1600 × 1000 and 390 × 844 reader/home layouts, paired navigation,
browser-helper and panel-switcher fixtures, slide fit and Continue/Back, deck
presentation/print and narrow no-JavaScript reading. Saved wide, narrow, paired
and deck screenshots were inspected. The [worklog](../../KIT_WORKLOG.md#2026-11-07--integrate-upstream-releases-and-slide-support)
records failed browser attempts, corrected harness settings and cleanup scope.

These are kit/starter checks. Each consumer still owns its exact-pin adoption,
source/content comparison, required checks and wide/narrow rendered review;
no consumer adoption or deployment is established by this release record.

## 1.0.0 — first stable version

1.0.0 is the first version with a stable contract. Later 1.x releases add to it
without breaking it; a 2.0.0 would announce a breaking change here with its
migration steps.

| Stable in 1.x | Provisional in 1.x (may change in a minor release, with a note here) |
|---|---|
| `docsite.py` commands and flags (`init`, `build`, `lint`, `slides`) | `tooling/svg_figures.py`, `tooling/number_ledger.py`, `tooling/verbatim_blocks.py` |
| `site.toml` keys and `[[nav]]` keys (`evidence_manifests` and `legacy_files` were removed in 5.0.0); page frontmatter keys | `tooling/browser_checks.cjs` exports |
| Markers: `<!-- include: … -->`, `<!-- site-map -->`, `<!-- slide -->`, `<!-- page-end -->`, typed folds | `tooling/publication.py` (`export_pages`) |
| Shared components by name and their authoring markup | Theme CSS class names other than documented authoring markup |
| Project adapter signatures (`content_transform`; `path_resolver` and `evidence_validator` were removed in 5.0.0) | |
| `rules/` policies (wording may be refined) | |

### What 1.0.0 contains (since 0.1.0)

| Area | Change | Owning contract |
|---|---|---|
| Reader | Chapter slide faces (`<!-- slide -->`), the `slides` deck command, wider One-chapter cards (88% of the stage) | [maintenance](../../../rules/site/authoring.md#slide-faces-and-decks), [writing](../../../rules/writing/pages.md#slide-faces) |
| Components | `panel-switcher` local comparisons | [panel switcher](../panel-switcher/panel-switcher.md) |
| Includes | Shared theme includes resolve first; included fragments may include others (eight levels, cycles fail) | [authoring paths](../../../rules/site/authoring.md#authoring-paths) |
| Configuration | `[[nav]]` tables accept only `label`, `file`, `group`, `short`, `hidden`; project adapters (`path_resolver`, `evidence_validator`, `content_transform`), `extra_assets`, `body_class`, a configured `worklog` path (`extra_components` already existed in 0.1.0) | [maintenance](../../../rules/maintenance.md) |
| Home page | Site-map cards use frontmatter `description` and `thumbnail` when present; guidance to keep the same site tree on every page (`toc = []` on a reader-free home) | [shared reading layout](../../../rules/site/reader.md#shared-reading-layout), [writing](../../../rules/writing/pages.md#project-owned-homepages) |
| Publication | Exporter into an existing publication (`tooling/publication.py`) | [exporting](../../../rules/site/publication.md#exporting-into-an-existing-publication) |
| Generators and checks | `tooling/svg_figures.py`, `tooling/number_ledger.py`, `tooling/verbatim_blocks.py`; browser helpers `slideFaces` and `captureElement` | [generated figures](../../../rules/site/authoring.md#generated-figures), [browser checks](../../../rules/site/validation.md#reusable-browser-checks) |
| Rules | Numbers restated by a redesign need ledger sources; generated SVG uses literal colours | [numbers and staleness](../../../rules/records.md#numbers-and-staleness) |

### Migrating to 1.0.0

Do this as one reviewed deliverable in the consuming project, on its own branch.
Run the commands with the project's documentation interpreter, written `python`
below: the Python environment that has `.docs-kit/requirements.txt` installed.
The 4.0.0 guide says how to find or create
it.

1. **Record where you start.** Note the current pin (`git -C .docs-kit rev-parse HEAD`)
   and keep a build of the current site for comparison:

   ```bash
   python .docs-kit/docsite.py build --project .
   (cd .build/docs && find . -name '*.html' -type f | sort | xargs sha256sum) > /tmp/docs-before.txt
   ```

2. **Move the pin.**

   ```bash
   git -C .docs-kit fetch --tags
   git -C .docs-kit checkout v1.0.0
   python -m pip install -r .docs-kit/requirements.txt
   ```

3. **Fix configuration the build now rejects.**
   - A `[[nav]]` entry with any key other than `label`, `file`, `group`, `short` or
     `hidden` fails the build. This almost always means a top-level setting was
     written below a `[[nav]]` header, where TOML assigns it to that table: move
     the setting above the first `[[nav]]`.
   - A fragment that contains a literal `<!-- include: … -->` marker it does not
     mean to expand would now be expanded. Includes expand before Markdown, so a
     fenced code block does not protect the marker: write such examples in raw
     HTML as `<code>&lt;!-- include: … --&gt;</code>`. No known consumer had one.
   - Includes resolve a shared theme file first (since 37ac1dc): a project fragment
     named like a theme file, such as `components/shell.html` or
     `components/chapter-reader.html`, is no longer used. Rename it.
   - Include paths must be relative and contained; an absolute path or `..` stops
     the build. Move the file under `docs/site/` or the theme.
   - `description` and `thumbnail` are now page frontmatter keys. If a content
     transform already emits keys with these names, they must be non-empty strings.

4. **Build, lint and compare.**

   ```bash
   python .docs-kit/docsite.py build --project .
   python .docs-kit/docsite.py build --project . --check
   python .docs-kit/docsite.py lint --project . --strict
   (cd .build/docs && find . -name '*.html' -type f | sort | xargs sha256sum) > /tmp/docs-after.txt
   diff /tmp/docs-before.txt /tmp/docs-after.txt
   ```

   For projects pinned at 37ac1dc or later, pages without slide markers or nested
   includes were byte-identical in the compatibility builds below, except site-map
   cards: their thumbnails are now marked decorative (`data-decorative`, and an
   inlined SVG thumbnail gets `aria-hidden="true"` instead of an unlabelled image
   role). Shared CSS and JavaScript assets change. From older pins, expect page
   differences from the reader and include changes. Explain every page that differs. Run the project's own checks and its rendered wide/narrow review.

5. **Commit the pointer with any adaptations** and record the adopted version,
   the comparison and the checks in the project's worklog.

### Optional adoption after upgrading

None of these is required; adopt them when a page needs them.

- **Slide faces.** Add one `<!-- slide -->` block at the start of a chapter. A
  face summarises its chapter and shows no number the chapter does not show.
- **Consistent navigation.** On a reader-free home page, set `toc = []` and add
  `<!-- site-map -->`; give each listed page a `description` and, when its first
  image is not a good card picture, a `thumbnail`.
- **Generated figures.** Import `svg_figures` from `.docs-kit/tooling` in a project
  generator with a `--check` mode, and run that check with the project's tests.
- **Number ledgers and verbatim locks.** When a redesign restates numbers, keep a
  ledger per section and call `number_ledger.check` from a project test with the
  project's evidence namespace; lock blocks kept unchanged with `verbatim_blocks`.
- **Captures.** Use `captureElement` from `tooling/browser_checks.cjs` for figure,
  slide and whole-chapter screenshots in review scripts.

### Compatibility evidence

Before release, both known consumers were built with this version without source
changes, from pins 37ac1dc and 80b42f4; [the receipt](https://github.com/davszi/documentation-kit/blob/v1.1.0/verification/v1.0.0-consumers.json)
records inputs, commands and results. No consumer pinned at v0.1.0 was available
to test. Each consumer still adopts 1.0.0 through its own reviewed change.
