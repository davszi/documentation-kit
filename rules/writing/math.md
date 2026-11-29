# Mathematical explanation

## Mathematical explanation

Build from the reader's known construction. Define symbols, units, mathematical terms and prerequisites before use. Show intermediate reasoning, including product/chain rules when relevant. State structural assumptions and distinguish local conditions from global validity. A non-obvious formula needs a derivation or precise companion-section citation.

Reuse Story geometry, orientation, colors and example inputs in Math. Mark variables, vectors, constraints and error terms where they act; identify inputs, geometry-derived values and solved quantities. Walk from those marks to the equation and a worked numerical example. Do not add a disconnected formula plot or duplicate picture without useful annotations.

Use `$…$` and `$$…$$` in Markdown when `math = true`; inside raw HTML use `\(…\)`. Math uses bundled KaTeX without a CDN, and lint compiles every formula of the built pages with it; the [formula check](../site/authoring.md#formula-check) says what fails. Break a formula that has break points, such as a sum or a chain of equalities, over lines, so that all of it shows in a narrow column; this holds in a fold as in the chapter. Contained scrolling is for what cannot break, such as a matrix or one long fraction. Never make type unreadably small. Typeset a symbol wherever a reader sees it: a subscript or a Greek letter in a lead, a card, a table cell, a caption or the label of a generated figure is a formula there too, and no visible text shows a raw `x_f`. Inspect rendered raw-HTML formulas too. Analytic derivative/Jacobian claims name their numerical verification tolerance and executable self-test.
