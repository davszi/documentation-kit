# Page design and review

## Page design

A chapter is one `##` section of a page, or an explicit `<section class="card">` when the author wants control over its contents; it carries one claim. Give each section one coherent purpose: answer a question, show a construction or compare alternatives. Split when the purpose changes; merge thin sections into their concept, across pages too: a chapter that would only repeat what another chapter or page shows gives its remaining point to the chapter that owns the subject, and its anchor still leads there. Heading levels do not require separate cards. Use cards, tiles, tabs and callouts for distinct roles, without arbitrary word limits or one-screen constraints.

Titles state the takeaway. A one-sentence `bs-lead` states the claim before the evidence. A page starts with its first chapter: text before it has no heading that states its point, so it goes into a chapter or [stays on purpose](../site/authoring.md#authoring-paths). When reporting on the reader's questions, use each question as a heading, answer directly, then show evidence. Follow the [explanation prerequisites](explanations.md#story-and-reading-layers) and keep a formal, plain human voice. Where the project keeps a [list of its terms](../records.md#naming-and-honest-claims), pages use those terms. Internal registry tags, bug-hunt narratives, file-routing tables and debugging chronology stay off rendered surfaces. A page that explains how something works names the people who do that work by role, not by name: one role word for each role, such as "the developer", throughout the page. A name stays where the page states who decided, approved or said something, and in a method's name, a citation or a contact line. A user name inside a path is a name too and is replaced before the page is published.

A value that depends on a setting, shown at one setting alone, becomes a plot over the settings that change it. Keep a quantity in the unit of the claim it serves: a claim about accuracy is not restated in seconds, nor the reverse, unless the reader's question asks for it. Name what has not run in the place where its result would stand, as not run. Where a page describes a design that the code does not have yet, mark each such part as designed in the place where it stands, say what the code does today and link its open work. A result that carries no pass or fail says so in its heading.

When the purpose of a section is to explain a mechanism or spatial
relationship, place the figure after the heading or a one-sentence takeaway. Follow it with the
prose needed to interpret it. A table or equation may lead when exact values
or a derivation carry the explanation. Apply the
[visual completion gate](figures.md#figures-and-comparisons) to the claims in the section.

Navigation follows prerequisite order. Important comparisons have direct entries opening onto controls and plots. Follow the [shared reader contract](../site/reader.md#shared-reading-layout); do not use page-wide audience tabs. Local method, scenario and diagram-mode tabs are useful within a comparison.

Text on a page renders at 11 px or more, small labels included: tags, counts, chips, captions and group headings. The theme keeps this limit for its own text, and a page's own styles keep it too. Two things are outside it. A formula sets its subscripts and superscripts smaller by design. A slide face is a scaled picture of a slide: its text scales with it, and only the labels of its drawings keep the 11 px, as [slide faces](#slide-faces) say. A drawing shrinks with a narrow column, and its labels with it; [figures](figures.md#figures-and-comparisons) says where they keep the 11 px. The shared [browser check](../site/validation.md#reusable-browser-checks) lists the text below the limit.

Use available width. Text, figures and tables share a left edge. Avoid narrow centered text columns and half-empty rows. Expressive details may include short transitions, rich syntax colors, gradient hairlines and hover emphasis; they must respect reduced motion and accessibility.

Be visually ambitious, in chapters and on slide faces alike. Give each claim the most telling picture its content allows, and choose the form for that claim: a drawing of the mechanism, several small plots side by side, an annotated figure, a diagram beside a decisive number, a matrix, a timeline. Vary the forms across a page; a page whose chapters all show the same kind of figure has not looked for the better one. The limits are honesty, readable labels and accessibility: a picture shows only what the chapter states and its evidence supports. Caution is not a limit. A figure that works may still be improved, and improving it in the chapter is part of the work.

### Page types

A page answers one question of its reader. The question gives the page its type, and the type gives a default order for its chapters. Use a type when the page fits it. The order is a starting point: leave out a part that has nothing to say, and change the order when the subject needs it. No check reads a page's type.

| Type | The reader asks | Default order | For example |
|---|---|---|---|
| Design | How does this system, or this part, work? | purpose; parts; one step from start to end; settings; how it was checked; limits | a simulator's clocks; the environment of a learning task |
| Method | How is this problem solved, and why this way? | problem; formulation; solution; whether it worked; alternatives; limits | a route optimiser; a training scheme |
| Specification | What is agreed, or what exists, item by item? | scope; each item with its status or guarantee; origin and checks; what is left out | capability requirements; a set of benchmark tracks; the task families of a dataset |
| Investigation | What is the answer to this question? | question; answer; what was run; evidence; limits; next step | a comparison of two training schemes; a cost study |
| Qualification | Is this system accepted against its bar? | system and bar; status at a glance; verdict for each gate; exceptions; what remains | a platform release; the evaluation of a model before release |
| Related work | What did others do, and what does it mean for us? | what the other work does; what matches ours; what it means for us; sources | a comparable simulator; earlier work on the same method |

An investigation or qualification page presents the [required content](../experiments/workflow.md#required-content) of its experiment; the type adds none of its own.

A page that needs two types is usually two pages: split it and link them. A design or method page still says how it was checked, and links to the record that holds the numbers.

A project may name one of its pages as the reference for a type; a new page of that type starts from it. For a kind of page that none of these types fits, the project names its own type in its [development conventions](../documentation.md#canonical-homes): the reader's question, a default order and one reference page. A project keeps no list of the types of its pages.

### Project-owned homepages

Each project chooses its homepage composition, information hierarchy, sections,
hero treatment and visual story. Using the shared kit does not require projects
to have matching homepages. A research narrative, an engineering reference and
a navigation dashboard can use different arrangements and local presentation.

Shared visual components are optional building blocks with clear recurring
uses, such as disclosures, comparison controls and table treatment. Sharing one
component does not transfer ownership of the surrounding page. Keep project
illustrations, scientific figures, domain widgets and distinctive compositions
local. The starter homepage is an example, not a required project template.

Navigation is shared, not owned by one page. When readers expand their chapters
under the site tree, a homepage that lists its own sections instead makes every
move to a reader feel like a different site; keep the same tree on every page and
let the homepage present the pages through cards or its own composition.

## Build-sheet pages

Opt in with `page_css = ["build-sheet.css"]`. Keep page-specific extras in a separate local stylesheet. The shared theme supplies Saira Condensed headings, IBM Plex Sans body text and IBM Plex Mono labels/units. Follow the [shared dependency rules](../site/reader.md#shared-reading-layout) for fonts.

Chapter headlines, card headings, labels and badges are set in capitals. Code and formulas keep their letters there, on every page of the site. Write a symbol as a formula or as code, and put a unit or a name whose small letters carry meaning in `<span class="keep-case">`: `under 10 <span class="keep-case">ms</span>`. Plain text stays in capitals: a plain α reads as A and a plain ms as MS.

Cards keep the reader stage height. Each chapter carries its claim and a meaningful visual block: figure, flow, table or tiles. At 1600 × 1000 it should fill about half a card; merge a thin chapter rather than padding it. Main media uses full width (`bs-grid g1`); photos/renders use at most two per row; paired animations sit together. Fill every row: two, three or four items; five as three over two (`bs-checks r32`); six as three by two; seven as four over three; eight as four by two. Reflow for narrow columns.

| Block | Purpose |
|---|---|
| `bs-lead` | One-sentence chapter claim |
| `bs-specs` | Labelled key values |
| `bs-stats` | Two to four headline measurements, with units and scope |
| `bs-chips` | Short option tags; rejected options retain their reason |
| `bs-grid g1` through `g4` | Visual or parallel-content rows |
| `bs-checks`, `bs-check`, `bs-badge` | Checkable parallel claims with explicit state |
| `bs-board`, `bs-row`, `bs-state` | Single current-status board |
| `bs-flow`, `bs-node`, `bs-arrow`, `bs-back` | One-way mechanism with labelled arrows and explicit prohibited feedback |
| `bs-stack` | Two or three boxes merging or fanning out within a flow column |
| `bs-part` | Contrasting parallel lists |
| `bs-orange` through `bs-muted` | Shared semantic tones, never meaning by color alone |

A flow may use `n2` for two boxes. Keep arrow labels near 12 characters and box titles near 30; put identifiers and field details in small diagram labels, with full mappings in the topic record.

One `bs-board` holds current status: Done, Decided, Passed, Open or Parked. Use `bs-ok`, `bs-wait`, `bs-bad` and `bs-off` as appropriate. Parked includes a reopening condition. An Open row owns remaining work; do not repeat it in limits prose. Scope caveats stay beside their evidence. Status does not substitute for evidence: Decided is not implemented; a local/CPU test is not a native runtime check.

## Slide faces

A chapter may open with one slide face: a 16:9 summary that states the chapter's takeaway and shows it. The full chapter follows it and remains the complete, end-to-end readable source. A reader skimming slides sees the argument; a reader continuing sees every definition, qualification and piece of evidence.

Slide faces are added when a person wants them. Build the page's chapters first. Then ask the person whether the page should get slide faces, and add none without a yes. A delegated page author hands the question to the delegating agent with its completion report.

A face earns its place by its visual. Make each one a slide worth presenting on its own: one finding, shown by visuals that fill the canvas, with labels a person can read from the back of a room. The limit is on the message, not on the picture: a face makes one point, and any number of visual parts may carry it.

Design each face for its own content. Decide what the finding is and what shape its evidence has: a comparison, a sequence, a trend, parts of a whole, a place on a drawing. That shape sets the layout. No arrangement is prescribed, and two faces of a page share one only when their content has the same shape. A face may be one figure across the whole canvas with labels on its parts, a figure with a few points beside it, a row of steps above two conclusions, a matrix, or pictures in columns with a caption each.

The frame is what a project's faces share, not the body: the label row and the title at the top, the scope line at the bottom, the type roles and the tones.

Hold every face to what a professional slide designer would present:

- The canvas is used from top to bottom, with no band left over and nothing crowded.
- One thing draws the eye first, and it is the finding. Emphasis marks only what the title names; everything else stays plain.
- Text is short. A claim stands in bold with at most one or two sentences that explain it. A point that is only a label belongs on the visual, not in a box.
- Parts align on one grid with even spacing, thin rules take the place of a box around every item, and the type roles are few: small capitals for labels, bold for claims, regular for explanations.
- Facts a person would ask for next, such as counts, sizes and dates, may close the face as small labels over values when the chapter states them.

The shared slide components, such as ruled points, a facts row, tiles, chips and a legend, are parts to choose from. None is required on a face.

A review of existing faces sorts each one into three groups and gives the reason: a face without a real visual, or on a chapter with nothing to show, is redrawn or removed; a face with a real visual whose layout is below this standard, or repeats its neighbours' without the same shape of content, is redesigned; the others stay.

- The title states the finding as a sentence, not a topic. In a chapter that teaches how something works, the finding is how it works. The eyebrow names the subject without a chapter number; the reader card and extracted deck supply numbers.
- A claim and its limit count as one finding. The visual carries the claim and shows the limit second, smaller but on the face. Two findings that do not depend on each other do not share a title: the face takes the main one and the chapter keeps the other.
- Show the finding in the most striking honest way the content allows: one large figure, several small ones side by side, a figure beside a decisive number, a drawing of the mechanism. The chapter's figures and numbers are the material. A face may crop, split, combine, annotate or redraw the chapter's figures, and may draw numbers the chapter states only in a table or in text; it uses the chapter's numbers and no others. Repeating a chapter figure unchanged is the fallback, not the default. When a chapter figure is not good enough for a slide, improve it in the chapter as well. When the chapter has neither a figure nor numbers to draw, [make a figure](figures.md#figures-and-comparisons) for the chapter first.
- Text and text boxes sit where the face's layout puts them, beside, below or on the visual: tiles, chips, numbered steps and short notes explain it, name its parts and carry its numbers. Compose them with the visual as on a professional slide, in one clear layout. Boxes do not replace the visual: a face whose main area only repeats the title and lead in boxes is removed, and tiles that hold only numbers or counts are boxes too. The arrangement of boxes is itself the visual in two cases: the terms of a formula the chapter explains, and a grid that compares options factor by factor, with one column per option and one row per factor, so that each row compares the options. A list of the levels of each factor compares nothing and is not such a grid.
- A chapter with nothing to show gets no face. A page may have faces on some chapters and none on others.
- The visual and its text fill the canvas between the title and the scope line. A face that is half empty has a visual that is too small or does not need to exist. Draw the eye to the finding: the accent marks the result, everything else stays neutral, and labels sit on the parts they name.
- End with a scope line saying what the numbers cover and what remains unmeasured. Caveats that change a claim's meaning belong on the slide, not only in the chapter.
- No fact exists only on a slide. Every number and claim on it is stated, with its evidence, in the chapter below; update both in the same edit. This is the one sanctioned repetition of a fact: the slide is a view of the chapter, never its owner. Lint warns about a number that a face shows and its chapter does not, as [slide faces and decks](../site/authoring.md#slide-faces-and-decks) describes; claims stay with the review.
- Keep the canvas uncrowded. A face that does not fit 16:9 has too much content for one slide; move detail into the chapter instead of shrinking type. Below 720 px the face stacks into a readable column: nothing on it overflows sideways, no text is cut off and no part sticks out of the face. In a window of 1280 px or wider the labels of its drawings keep the 11 px that [figures](figures.md#figures-and-comparisons) asks of chart labels; in a narrower one the drawing fits the face and the reader enlarges it. The shared [browser check](../site/validation.md#reusable-browser-checks) reports each of these.
- A figure on a face gets a short caption without a new number; a figure taken from the chapter may name the chapter figure it comes from.
- Give each tone one meaning across all of a project's slides: `is-alert` marks failures and warnings, `is-held` marks held-out, hidden or pending items, and everything else stays neutral. Colours that carry a meaning in the drawings of a face follow the project's [colour meanings](figures.md#figures-and-comparisons).

## Completion and review

Follow the requested review arrangement: separate prototype or uncommitted in-place trial. Preserve content, evidence, media identities and public anchors during layout work. Follow the [documentation review gate](../documentation.md#rules-for-changes-and-chronology) and complete [site validation](../site/validation.md#validation-and-review), including the project-required checks. Work on several chapters is reviewed there one chapter at a time. A decision page ends with a criteria-based options table and a clear verdict.
