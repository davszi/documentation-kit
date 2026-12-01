# The keep-case fix: release and roll-out

Open points, for the kit owner. Raised on 2026-12-01. The owner asked for the
push, the release and the roll-out to be kept as open items instead of done
on that day. Delete each item when it is done, and this record with its route
when the last one goes.

## What stands

- Commit `96aaa13` keeps `class="keep-case"` on a `span` of an automatically
  listed page and lets the reader's toolbar label carry the marks of the
  headline it repeats. The
  [worklog entry of 2026-12-01](../KIT_WORKLOG.md#2026-12-01--the-keep-case-mark-works-on-listed-pages-and-in-the-reader-toolbar)
  holds the change, the checks and the review.
- On 2026-12-01 the commit is local: not pushed, in no release. Later
  local commits of that day, listed in the release item below, wait with
  it. The current
  release is 6.4.0, and every consuming project pins it.

## Open, each on the owner's word

- **Push and release.** Release the local commits as 6.5.0, provisionally:
  the owner said on 2026-12-01 "we can do 6,5 but we'll see", so the number
  is decided at the release. The commit `96aaa13` alone was a patch for
  6.4.1 under
  [what a version number promises](../topics/releases/releases.md#what-a-version-number-promises):
  6.4.0 said marked text keeps its letters on every page, which did not hold
  on listed pages and in the toolbar label. The release now also carries new
  behaviour: listed pages keep `<figure>` and `<figcaption>` (`e92ab98`),
  tracked file names that are not UTF-8 no longer stop the build
  (`5d7b733`), and the chapter reader no longer sets `aria-level="5"` on
  `#width-sampling-comparison .case h3`, a line that named one project's
  figure (see the
  [worklog entry of 2026-12-01](../KIT_WORKLOG.md#2026-12-01--the-chapter-reader-no-longer-sets-one-projects-heading-level)).
  It also carries new rules: result figures, the figure plan of an
  experiment and the optional blind-read skill (see the
  [worklog entry of 2026-12-01](../KIT_WORKLOG.md#2026-12-01--result-figures-the-figure-plan-and-the-blind-read-skill-not-released)).
  The kit's own pages for those rule sections follow in the same release,
  and the migration guide says that a project links
  `skills/blind-read` into its runtime's skills folder to use the command.
  The release notes and the migration guide must name that removal, because a
  project that relied on the line loses the heading level unless its own
  markup carries it. The release commit follows the one of 6.4.0: the
  version in `VERSION`, `README.md`, `docs/KIT_CONTEXT.md`,
  `docs/KIT_INDEX.md`, `docs/KIT_CAPABILITY_MAP.md` and the two site rules
  that name it, the release notes and the migration guide. Run
  `tests/run_checks.sh` on the release commit before the push, then tag
  `v6.5.0` (or `v6.4.1` if the owner keeps the patch number).
- **Roll-out to the four consuming projects**, after the release:
  - Move each project's pin to the release and run its check.
  - ADP, whose Norisring width-sampling figure the removed reader line
    served, sets `aria-level="5"` on those case headings in its own
    template since its local commit of 2026-12-01, which the worklog entry
    linked above names. ADP needs that commit before, or with, the move of
    its pin to the release that drops the kit line; otherwise the twelve
    headings lose their level for screen readers.
  - Mark the units that the projects could not mark under 6.4.0, because
    they stand on listed pages: 30 table header cells in one project and 2
    spots in another. Each project's open-work record names its spots.
  - Three toolbar labels of a third project need no edit: their headlines
    are marked, and the labels follow with the release.
  - The fourth project needs the pin only. Its two marked headlines have
    short toolbar labels that hold no unit (looked at on 2026-12-01).
- **Push the projects' own commits.** On 2026-12-01 three projects hold
  local commits with the marks made under 6.4.0. They do not depend on the
  release and are pushed on the owner's word.

## Known limits of the fix

- A toolbar label that differs from its headline cannot carry a mark; it
  stays plain text.
- A `span` that a listed file opens and never closes ends with the file, as
  before, so a stray open mark keeps the letters of every heading after it
  on that page.
