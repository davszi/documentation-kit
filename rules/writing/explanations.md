# Explanations and reading layers

## Story and reading layers

Order by understanding: purpose, prerequisites, ingredients, mechanism, examples, evidence and limits. Introduce the instrument before its numbers and evidence before a shipping consequence. Define terms before using them. Explain each concept or formula in one canonical place and link to it elsewhere. Keep a brief result label or scope condition beside the evidence whenever it affects how the reader should interpret that evidence. Link to the owning record for the full scope and rationale. An essential repeated equation needs a back-reference.

Purpose is more than a sentence. A page that explains a method opens with chapters of their own: what the thing must do and why, each requirement with its reason; why this choice was made and which requirement each alternative fails; and what makes it hard. The method follows. An alternative that is the reason for the choice stands in the visible Story, not in a fold at the end of the page.

Keep one visible Story. Optional depth uses typed folds:

```markdown
<!-- fold: math Derivation of the bound -->
Supporting derivation.
<!-- /fold -->
```

Choose the kind by what the fold holds:

- `math`: a derivation or proof.
- `experiment`: a measurement, run or comparison behind a claim.
- `code`: code or configuration.
- `dead-end`, shown as Not chosen: an approach that was considered or tried and not taken, with the reason.

Optional detail that is none of these is a fold of no kind: `<!-- fold: detail Title -->`. It has no option of its own; All opens every fold, these included.

A fold starts closed. For one that should start open, write `(open)` after the kind or after `detail`: `<!-- fold: math (open) Title -->`. Use it for depth that most readers of the chapter need. The complete argument, narrative figures, comparison cases and verdict remain intelligible with every fold closed. Optional layers deepen that argument; they do not hide a separate required argument. A fold title is already its heading; do not repeat it inside. Preserve deep-link anchors when consolidating.

Choose by narrative weight, not element type: a table or equation may carry the Story; a plot may be supporting detail. Default to visible figures and folded reference density. Keep competing formulations together, with assumptions and verdict explicit. Add a new layer only for recurring content and follow the [maintenance procedure](../site/reader.md#extending-reading-layers).

When moving detail into a record, keep the former page anchor on the summary that replaces it and link to the matching record anchor. Keep concise lessons from rejected methods reachable, with verdict up front; detailed captures/reproduction remain evidence.

Naming and claims on a page follow the same rules as in its record: [naming and honest claims](../records.md#naming-and-honest-claims).
