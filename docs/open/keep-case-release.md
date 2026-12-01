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
- On 2026-12-01 the commit is local: not pushed, in no release. The current
  release is 6.4.0, and every consuming project pins it.

## Open, each on the owner's word

- **Push and release.** Release the commit as 6.4.1. It is a patch release
  under [what a version number promises](../topics/releases/releases.md#what-a-version-number-promises):
  6.4.0 said marked text keeps its letters on every page, which did not hold
  on listed pages and in the toolbar label, and a project needs no migration
  step. The release commit follows the one of 6.4.0: the version in
  `VERSION`, `README.md`, `docs/KIT_CONTEXT.md`, `docs/KIT_INDEX.md`,
  `docs/KIT_CAPABILITY_MAP.md` and the two site rules that name it, the
  release notes and the migration guide. Run `tests/run_checks.sh` on the
  release commit before the push, then tag `v6.4.1`.
- **Roll-out to the four consuming projects**, after the release:
  - Move each project's pin to `v6.4.1` and run its check.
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
