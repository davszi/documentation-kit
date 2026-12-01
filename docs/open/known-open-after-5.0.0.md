# Known open after 5.0.0

Open points, for the kit owner. Raised on 2026-11-15, at the release of
[5.0.0](../topics/releases/releases.md#500--reference-section-by-default-page-lock-and-presentation-view).
None blocked the release. Each closes on its own; delete its item when it
does, and this record with its route when the last one goes.

## Not explained

- **Why Chromium drops a locked page's scripts.** In Chromium a locked
  page replaced while its lock page was still loading sometimes ran none of
  its scripts; 5.5.2 waits for the lock page's load event first. On
  2026-12-01 step 5b of `tests/test_page_lock_browser.cjs` holds an image
  of the lock page until after the page is decrypted, so every run takes
  that order. With the wait removed, step 5b failed in Chromium 151
  (3 runs, and 11 of 12 runs under a 40 % processor quota), Firefox 153
  and WebKit 26.5 on Linux (1 run each); with the wait, the suite passed in
  all three. In the forced order every engine still ran the written page's
  scripts, so the defect itself was not reproduced on 6.4.0: 0 drops in 50
  openings without the wait at full speed, under 6 times processor
  throttling and under the 40 % quota. The cause stays unknown. Closes with
  the cause, or by deletion when the owner judges the wait enough.

## Known limits, not fixed

- **Safari, real phones and screen readers.** The kit's checks run in
  Chromium only. The page lock's browser suite was also run by hand in
  Firefox 153 and WebKit 26.5 on Linux and passes there. Safari on macOS or
  iOS, real phones and screen readers are not tested. The lock runs on a
  GitHub Pages host: the owner unlocked adaptation's live site in Firefox on a Windows PC and
  reported on 2026-11-23 "the unlocking works". Which of the two passwords
  he used, and the Firefox version, are not recorded. On 2026-11-28 the lock
  suite passed again in both, with the compressed files of 6.1.0, and so did
  the reviews of the zoom view and of the reader's work in
  `tests/test_browser_checks.cjs`, which take `DOCS_BROWSER` from 6.2.0. The
  Presentation view and the Reference tree outside the lock suite were run
  in Chromium only.
  The owner decided on 2026-12-01 not to run a Safari trial ("i wont do
  safari trial"), so Safari stays untested and this is a known limit.
- **Reference titles for general-password readers.** A page that the general
  password opens can still link to a Reference page, through a `[[nav]]`
  entry, a site-map card or a link in the text. The link's text and address
  stay visible. `publish` counts such pages in its summary;
  [page lock](../../rules/site/publication.md#page-lock) lists it among the
  limits.
- **Links outside the bundle without a remote.** With `gh_repo = ""`, a link
  to a tracked file that is not admitted keeps its local path, which leads
  outside the published bundle. See
  [tooling and ownership](../../rules/site/authoring.md#tooling-and-ownership).
- **Raw HTML on registered pages.** Only automatically listed pages are
  filtered for raw HTML. A `[[source_pages]]` file can still carry a script
  or load outside content, and so can a tracked file under `docs/figures` or
  `docs/site/fragments`. A project authors these itself.
- **Tags shown as text on listed pages.** The allowlist for automatically
  listed pages does not admit `<center>` or `<picture>`; a record that uses
  one shows the tag as literal text. The owner chose on 2026-12-01 to admit
  `<figure>` and `<figcaption>` only ("figure only").
- **Image files with a second format inside.** A listed page packages a
  raster image whose first bytes match its suffix. A file that is also valid
  in a second format is packaged; in the final review none ran in Chromium,
  Firefox or WebKit.
- **A lock-page file that never arrives.** When the lock page still waits
  for one of its files after a page is decrypted, the kit writes the page
  after 3 s. Firefox then cancels the old request and fires the written
  page's load event. Chromium and WebKit fire it only once the old file is
  answered, so if it never is, the page's `load` handlers never run: the
  lock's re-scroll to a fragment, `fitFaces`, the lightbox's `keyStops`,
  `measureAll` of slide faces and the deck's `flag`. Seen in runs on
  2026-12-01; the list of handlers is read from the code.
- **The record notes read a topic page before the build transforms it.**
  From 2026-12-01 lint, the record notes and the build read headings with
  one function and number them alike, past the ids of the page's shell. The
  record notes still do not expand includes, apply `content_transform`,
  split tabs or chapter groups, or run the callout and fold transforms, so
  a heading inside an included fragment can still shift their chapter
  numbers. Lint's anchors read a heading without the math and the raw-HTML
  filter of a listed page, so the two can differ for a heading that holds
  math or filtered HTML. Frontmatter is always skipped, while the build
  shows `+++` at the top of a registered source page as text.
