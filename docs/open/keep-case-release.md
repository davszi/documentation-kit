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

- **Push the third project's roll-out.** Two projects are pushed, as the
  [worklog entry of 2026-12-02](../KIT_WORKLOG.md#2026-12-02--650-is-live-the-roll-out-is-prepared-in-the-four-projects)
  records. One still holds the move of its pin to `v6.5.0` as a local
  commit, with its check run, on top of the earlier local commits with the
  marks made under 6.4.0. One of those earlier commits also changed three
  selectors of a stylesheet and six page hashes, which the owner has not
  confirmed; the push waits for that.
- **Merge the fourth project's branch.** Its checkout was in use by another
  session, so the pin move and two unit marks are on a branch of their own.
  The project's full check fails on that base in one test, on a file that
  the project's `main` gained on 2026-12-02 and that the upgrade does not
  touch. After `main` corrects the file: rerun the check on the branch,
  then merge it. Seen on 2026-12-02: the project's `main` and its remote
  both pin `v6.5.0`, so this item is done and waits for the owner's word to
  be deleted.
- One fragment of that project still shows a unit in capitals and waits for
  the owner's decision on a test's list of tags; the project's own record
  holds it.

- **Roll out 6.6.0.** Released on 2026-12-02; no project has it yet. Each
  project moves its pin as [New in 6.6.0](../topics/releases/migration.md#new-in-660)
  says. One project's checks read a second environment under `.build/`, so
  it adds `check_local_paths`. No project has pushed through the new hook
  yet; the first push from each, from a checkout with other files in it, is
  the trial.

## Known limits of the fix

- A toolbar label that differs from its headline cannot carry a mark; it
  stays plain text.
- A `span` that a listed file opens and never closes ends with the file, as
  before, so a stray open mark keeps the letters of every heading after it
  on that page.
