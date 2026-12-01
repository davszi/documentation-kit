# Figures, comparisons and access

## Figures and comparisons

A visual must answer an actual understanding or evidence need. Prefer a worked construction, comparison or counterexample; do not add a decorative plot because a formula exists. Within that, aim high: a visual that only repeats the text has not earned its place either, and the page-design guide asks for the [most telling picture](pages.md#page-design) each claim allows.

Use diagrams for structure, ownership, flow or sequence. Label the relevant
objects and transitions in place. Draw what can be drawn. Values that are
compared, ranked or change over a setting become a plot or a diagram. A table
is for exact lookup, where the reader reads off single values, and may stand
beside a figure to give its exact numbers. Show the details the reader
needs to understand or check the claim. Keep complete field mappings and
implementation inventories in linked records.

Every mechanism needs a diagram; every geometric/spatial claim needs a picture; every measured comparison, ranking or trend needs a plot, while a single value or an exact lookup may stand in text or a table. This is a completion gate. Budget visual production before declaring a section done. Figures, tables and headings alone should convey the story. A plot of measured values is a [result figure](#result-figures) and follows its rules.

A missing figure is work to do. When neither the record nor the repository has a figure for a claim that needs one, the page author makes it from what exists: measured data and run outputs for a plot, code and configuration for a structure or flow diagram, geometry and inputs for a picture. Record its generator and inputs like any generated figure. A figure computed by code checks its claim in its generator before it writes the file, so that the drawing cannot show what the sentence beside it denies: a curve said to rise without overshoot is tested for that. A number the figure shows must be in the record; a number computed for the figure goes into the record first. Leave a claim without its figure only when nothing true can be drawn, because the data was never recorded or the claim is not measured yet. Then say in the completion report which figure is missing and what would be needed to make it. Never draw invented data, and never draw a sketch that reads as a measurement. One exception: the pages in the kit's own repository explain rules and report no results, so an example there may use invented values, and its caption says that the values are invented. A project's pages never show invented values.

Every included figure has:

- A stable HTML anchor and visible numbered caption. Use page-wide numbers or a named sequence such as P1; numbers are unique and follow reading order within a sequence.
- An explanatory prose reference linking its number to that anchor. Say what to notice and why it supports the claim; identify relevant panels. Alt text, a title or caption alone is not a prose reference.
- Clickable references everywhere, including table cells, panel labels and references to other figures inside captions. A caption's own number is its identifying label.
- A named source and useful alternative text. A generated figure names its generator and its input data in a manifest or metadata. Git holds the revision, the date and the exact bytes of the figure and of its generator; the manifest does not record them again. This holds for SVG, PNG and interactive data alike.

A plot, diagram, flow, interactive comparison or evidence capture is a figure. An appearance-only image gets a short caption without a number. A deliberate unreferenced figure needs a source comment directly before its `<figure>` tag or inside it: `<!-- unreferenced figure: reason -->`.

Design comparisons together: matched orientation, scale, framing and input cases; persistent zoom across switching; overview locating a detail; consistent markers and colors across profiles/tables. Method names in controls/legends carry identity independently of color. Offer every option named in the comparison, grouped by method with roles such as current, selected, previous or rejected. An interactive comparison replaces its redundant static gallery, while retaining a useful loading/fallback image.

Draw the finding directly rather than making the eye compute it. Show the actual sample locations and construction; distinguish measurements, solved points, continuous geometry and its rendering polygon. For independent changes, show baseline, each change alone and their combination across relevant scenarios, with a neighboring ablation table and metric definitions. Explain a zero effect honestly.

A drawing fits its column: it never spreads past the column's side, and nothing makes the reader pan it on the page. Its labels are at least 11 px at the full width of a chapter, in a window of 1280 px or wider. In a narrower column the drawing shrinks with it and its labels with the drawing; the reader enlarges it: a click or tap opens any drawing or picture full-screen, where a drawing stays sharp at any size. A figure of several panels is one image per panel under one caption, in a grid that sets them side by side in a wide column and one below the other in a narrow one (`bs-grid` on a build-sheet page); as a single image its panels shrink to a strip on a phone. A picture made of pixels is saved at twice the size it is shown at, or it blurs when enlarged. Keep bar labels short or move them into a legend. Crop empty margins; avoid baked title bars, badges and debugging chronology. Use one camera/view across a series. Do not shrink an important comparison to fit a screen at the cost of legibility. Bound overview height and retain full-size inspection.

Generated figures take their colours from the kit's [figure palettes](../site/authoring.md#generated-figures), never from ad hoc per-figure styles, and each generated figure file is written in both themes: the dark file, which pages show, and a light file beside it for slides and print. Follow the shared [generated-file practices](../engineering/code.md#generated-files) when changing generated assets. Keep an explicit figure-to-generator manifest and check for missing/orphaned resources. Source-authored HTML flows count as local diagrams: their page source is the generator, and layout must pass the same collision/overflow review.

A project whose figures give a colour a meaning, such as an input, a method, a measured value or a warning, keeps those meanings in one table in its [development conventions](../documentation.md#canonical-homes). Each row names the colour by its palette name, the one thing it marks, and where that meaning holds: the whole site, or the pages of one subject. Every figure, slide face and chart that a reader compares there uses the table, and a new meaning gets its row before its first figure. A colour that only shows a control's state, such as the selected tab, is outside the table. A project whose figures use colour only to tell the series of one figure apart needs no table.

## Result figures

A result figure shows measured values: a comparison, a ranking, a trend or
the support of a verdict. A figure that sets expected, planned or modelled
values beside measured ones is one too. A diagram, a construction or a
capture of appearance is not. Its author expects the result and draws towards
it, so a result figure shows the data as it is. The
[most telling picture](pages.md#page-design) of a small, mixed or zero effect
shows that effect.

- **Every run.** A result figure shows every run, seed and case that its record
  reports. Its caption names a run that is left out and gives the reason.
- **Single values while they are few.** A group of fewer than 10 values is
  drawn as points, one for each value. A bar or a line of their mean may stand
  behind the points, never alone. The figure or its caption gives the number
  of values in each group.
- **A named spread.** An aggregate is drawn with its spread, and the caption
  says which one: the range, the standard deviation, or an interval and how
  it was computed.
- **Axes.** A bar starts at zero. A line or point plot may cut its axis; its
  caption then gives the values compared and their difference in numbers,
  such as "0.81 against 0.79, a difference of 0.02". Panels that the reader
  compares share one scale, or the caption says that they do not. A
  logarithmic axis is labelled as one.
- **Smoothing.** A smoothed or averaged curve gives its window in the caption
  and shows the raw values behind it.
- **The claim is the record's.** The sentence that states the claim quotes the
  record's numbers and claims no more than the record's verdict.

An experiment [plans its result figures before it runs](../experiments/workflow.md#plan-the-figures-first).
The person can ask for a [blind read](../site/validation.md#blind-read-of-a-result-figure)
of a result figure.

## Interaction and access

Interactive views load independently, confine drag/scroll/keys to their region and never steal page focus. Linked views follow the same selected state. Data comes from the exact run inputs/outputs, checked by hash; show a static main render while loading. SVG toggles and their zoomed/lightbox controls stay synchronized. Carousel autoplay stops on engagement and pauses while a lightbox is open.

Use shared components rather than duplicating handlers. Keep controls visible, labelled, keyboard accessible and at least 44 px touch targets. Give scrollable tables/equations labelled local regions. Nothing may overflow the page at any viewport. Apply the [site validation and review requirements](../site/validation.md#validation-and-review).

## Run visuals and experiment lifecycle

Prefer scripted captures, recorded with their generator and input data like other figures. An inherently interactive screenshot must state commit, date and scenario/preset; it illustrates appearance, never a quantitative claim. Derive overlays from recorded artifacts rather than screenshots when data exists. Show dynamic behavior through an intentionally packaged short clip or useful frame sequence, with normal captions and provenance. For large local captures, posters/keyframes and their published notices, follow the [local-media packaging rules](../site/resources.md#resource-closure-and-evidence).

A live public experiment report uses `ongoing = true`; remove it only when findings and limits are settled. Apply the [experiment retention rules](../records.md#numbers-and-staleness). The owning topic explains scope and links to evidence.

The [experiment workflow](../experiments/workflow.md) owns experiment kinds,
baselines, stopping conditions and the [required content](../experiments/workflow.md#required-content)
of every experiment, including its verdict. [Proportionate verification](../experiments/verification.md)
owns check selection and numerical implementation correctness.
[Performance guidance](../engineering/performance.md) owns production benchmarks
and engineering quick modes.

Suitable experiment visuals include actual-geometry quality overlays, convergence, reference parity, timing/scaling and trade-off plots; omit inapplicable views explicitly. Update topic, worklog and open routing in the same deliverable.
