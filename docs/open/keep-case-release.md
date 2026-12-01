# Release 6.5.0: roll-out to the projects

Open points, for the kit owner. Raised on 2026-12-01 as "the keep-case fix:
release and roll-out"; the release is done, and the roll-out and the push
of the projects' commits remain, each on the owner's word. Delete each item
when it is done, and this record with its route when the last one goes.

## What stands

- Commit `96aaa13` keeps `class="keep-case"` on a `span` of an automatically
  listed page and lets the reader's toolbar label carry the marks of the
  headline it repeats. The
  [worklog entry of 2026-12-01](../KIT_WORKLOG.md#2026-12-01--the-keep-case-mark-works-on-listed-pages-and-in-the-reader-toolbar)
  holds the change, the checks and the review.
- [6.5.0](../topics/releases/releases.md#650--result-figures-and-a-figure-plan-marks-on-listed-pages-one-reader-of-headings)
  of 2026-12-02 holds that commit and the later ones; its
  [worklog entry](../KIT_WORKLOG.md#2026-12-02--release-650) lists them. On
  that day every consuming project still pins 6.4.0.

## Open, each on the owner's word

- **Roll-out to the four consuming projects:**
  - Move each project's pin to `v6.5.0`, following
    [New in 6.5.0](../topics/releases/migration.md#new-in-650), and run its
    check.
  - ADP, whose Norisring width-sampling figure the removed reader line
    served, sets `aria-level="5"` on those case headings in its own
    template since its local commit of 2026-12-01, which the
    [worklog entry of that day](../KIT_WORKLOG.md#2026-12-01--the-chapter-reader-no-longer-sets-one-projects-heading-level)
    names. ADP needs that commit before, or with, the move of its pin;
    otherwise the twelve headings lose their level for screen readers.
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
