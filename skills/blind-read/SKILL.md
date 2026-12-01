---
name: blind-read
description: A reader who does not know the claim says what a result figure shows; the answer is compared with the record's numbers. For one figure or for the result figures of one or more chapters. Runs only on the person's word.
argument-hint: <page> [figure number | chapter id ...]
disable-model-invocation: true
---

# Blind read of result figures

The author of a [result figure](../../rules/writing/figures.md#result-figures)
knows what it should show and reads that into it. A blind read gives the
figure to a reader who does not know the claim and compares what that reader
concludes with the record's numbers.

## Who starts it

- The person starts it, by this skill's command or by saying so in words.
- An agent may offer a blind read when it judges that a figure could
  overstate its data. The offer names the figures, the reason and how many
  readers it would start. The agent does not start it. It waits for the
  person's yes, and a yes covers the figures that the offer named.
- A subagent or another session cannot give that yes.

## What it reads

- One figure: a page and a figure number.
- A batch: a page and one or more chapters. It then reads every result figure
  of those chapters and no other figure.

## Steps

1. **List the figures.** Find the result figures in the scope, and tell the
   person which they are and how many readers start. Diagrams, constructions
   and captures of appearance are left out; name them as left out.
2. **Capture each figure alone.** Build the site. Open the built page at the
   figure's anchor, so that its chapter is the one shown, and capture the
   figure with `captureElement`, with `unclip` set and its caption hidden
   through `hide`. Axes, labels and legend stay. Give the file a name that
   tells nothing about the claim, such as `figure.png` in a folder of its
   own: the reader sees the path.
3. **Start one reader for each figure.** A reader is an agent started without
   this conversation: it has seen neither the experiment, its record, the
   claim nor the page. It gets one capture and nothing else. In a batch the
   readers run side by side, and no reader sees a second figure.
4. **First question, the figure alone:** "What does this figure show? Give the
   conclusion in one or two sentences and the size of the difference in
   numbers. Say for each number whether you read it from a label or
   estimated it from positions."
5. **Second question, to the same reader, now with the caption's text:**
   "Check the figure's integrity: where each axis starts and whether it is
   cut, whether panels that are compared share a scale, whether the number of
   values and the spread are given, what may be missing, and anything that
   makes a difference look larger or smaller than the numbers say."
6. **Compare.** Hold both answers against the record's numbers and verdict,
   and give each figure two results.
   - *The conclusion*, one for each claim the figure carries:
     *agrees* when the reader's conclusion and size match the record;
     *overstates* when the reader concludes more than the record supports;
     *unclear* when the reader concludes less, or cannot tell. A number that
     the reader estimated from positions is a match when it lies within
     about a tenth of the record's.
   - *The defects*: what the second answer names that the result-figure
     rules forbid, each with its rule. The reader's other remarks are no
     defects.
7. **Report.** One row for each figure: its number, the reader's conclusion
   in the reader's words, what the record says, the result for each claim
   and the defects. The reader's other remarks follow under the table,
   apart. Change no figure. A fix is its own task, on the person's word; a
   figure that overstates is fixed in the drawing, not in the wording of the
   claim, and read again by a new reader.
8. **Record.** The record that owns the figure's results keeps both answers
   in the reader's words and the outcome, like the result of any review that
   was performed.

## Limits

The reader is a model like the author and can share its blind spots, so
*agrees* with no defect is no proof. A blind read does not replace the person's own look.
