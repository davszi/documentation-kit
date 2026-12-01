#!/usr/bin/python3 -I
"""Draw the result-figure example of the page "Writing pages".

Usage (from the repository root):
    python3 -I docs/topics/writing-practices/draw_figures.py [--check]

Reads invented-values.csv beside this script: accuracy of a baseline and a
method over five seeds each. The values are invented for the kit's own page,
which explains a rule and reports no result (rules/writing/figures.md allows
that there, and the caption says so).

Draws one figure twice side by side from the same values: on the left, mean
bars on an axis cut below zero, without the seeds; on the right, every seed as
a point with the mean and the range, as rules/writing/figures.md#result-figures
asks. Before writing, it asserts what the page says about the figure: the
values compared, their difference and how much taller the cut axis makes the
method's bar.

Writes figures/result-axes.svg in the dark theme, which the page shows, and
figures/result-axes.light.svg beside it for slides and print
(tooling/figure_themes.py), with figures/manifest.json. With --check it writes
nothing and exits 1 when a file differs. Stdlib only.
"""
from __future__ import annotations

import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tooling"))
from figure_themes import THEMES, palette, variant_path  # noqa: E402
from svg_figures import MONO, SANS, num, standalone, svg_open, text  # noqa: E402

TOPIC = os.path.relpath(HERE, REPO)
SCRIPT = f"{TOPIC}/draw_figures.py"
INPUT = f"{TOPIC}/invented-values.csv"
PAGE = os.path.join(HERE, "index.md")
FIGDIR = os.path.join(HERE, "figures")
NAME = "result-axes.svg"

W, H = 540, 376
AXIS_LOW, AXIS_HIGH, STEP = 0.76, 0.84, 0.02   # both panels share this one scale
PLOT_TOP, PLOT_BOTTOM = 100, 296
PANELS = (0, 280)                              # left edge of each panel, each 260 wide; at 24 units a label
# stays at 11 px or more while the drawing is shown 248 px wide or more
GROUPS = ("baseline", "method")


def read_values():
    groups = {name: [] for name in GROUPS}
    with open(os.path.join(REPO, INPUT), newline="") as fh:
        for row in csv.DictReader(fh):
            groups[row["group"]].append(float(row["accuracy"]))
    return groups


def y_of(value):
    return PLOT_BOTTOM - (value - AXIS_LOW) / (AXIS_HIGH - AXIS_LOW) * (PLOT_BOTTOM - PLOT_TOP)


def claims(groups):
    """What the page states about the figure, computed from the values."""
    mean = {name: sum(vals) / len(vals) for name, vals in groups.items()}
    base, meth = round(mean["baseline"], 2), round(mean["method"], 2)
    taller = (mean["method"] - AXIS_LOW) / (mean["baseline"] - AXIS_LOW)
    larger = mean["method"] / mean["baseline"]
    return mean, [
        f"{num(meth, 2)} against {num(base, 2)}, a difference of {num(meth - base, 2)}",
        f"{num(taller, 1)} times as tall for a value {num(larger, 2)} times as large",
        f"{len(groups['baseline'])} seeds",
    ]


def check_claims(groups):
    mean, stated = claims(groups)
    for name, vals in groups.items():
        # Fewer than 10 values in a group are drawn as points: the right panel draws each one.
        assert len(vals) < 10, f"{name}: {len(vals)} values; the rule draws points only below 10"
        assert all(AXIS_LOW < v < AXIS_HIGH for v in vals), f"{name}: a value lies outside the shared axis"
    assert len({len(v) for v in groups.values()}) == 1, "the groups differ in their number of seeds"
    # The left panel must mislead: its bars exaggerate the ratio of the means.
    assert (mean["method"] - AXIS_LOW) / (mean["baseline"] - AXIS_LOW) > 1.5 * mean["method"] / mean["baseline"]
    page = open(PAGE).read()
    for claim in stated:
        assert claim in page, f"the page does not state: {claim!r}"


def draw(colors, groups):
    series = {"method": colors.series[0], "baseline": colors.series[1]}
    mean, _stated = claims(groups)
    desc = ("The same invented accuracies drawn twice on one axis from 0.76 to 0.84. Left, marked misleading: "
            "two bars of the means, cut at 0.76, so the method's bar looks far taller and no seed is shown. "
            "Right, as the rules ask: every seed of baseline and method as a point, with the mean as a line and "
            "the range as a whisker; the points of the two groups overlap.")
    out = svg_open(W, H, "Mean bars on a cut axis against every seed with its range", desc)
    out.append(f'<rect x="0" y="0" width="{W}" height="{H}" rx="14" fill="{colors.panel}"/>')
    heads = (("× MISLEADING", colors.alert, "mean bars, cut axis"), ("AS THE RULES ASK", colors.ink, "seeds, mean, range"))
    for index, left in enumerate(PANELS):
        head, tone, sub = heads[index]
        out.append(text(left + 12, 34, head, 24, tone, weight=600, family=MONO))
        out.append(text(left + 12, 66, sub, 24, colors.sub))
        tick = AXIS_LOW
        while tick <= AXIS_HIGH + 1e-9:
            y = y_of(tick)
            out.append(f'<path d="M{left + 66} {y:.1f}H{left + 252}" stroke="{colors.line}" stroke-width="1.5"/>')
            out.append(text(left + 58, y + 8, num(tick, 2), 24, colors.dim, anchor="end"))
            tick = round(tick + STEP, 2)
        for slot, name in enumerate(GROUPS):
            centre = left + 104 + slot * 110
            out.append(text(centre, PLOT_BOTTOM + 34, name, 24, colors.sub, anchor="middle"))
            if index == 0:
                top = y_of(mean[name])
                out.append(f'<rect x="{centre - 28}" y="{top:.1f}" width="56" height="{PLOT_BOTTOM - top:.1f}" '
                           f'fill="{series[name]}" fill-opacity=".85"/>')
                continue
            vals = groups[name]
            low, high = y_of(min(vals)), y_of(max(vals))
            whisker = centre + 38
            out.append(f'<path d="M{whisker} {high:.1f}V{low:.1f}M{whisker - 5} {high:.1f}H{whisker + 5}'
                       f'M{whisker - 5} {low:.1f}H{whisker + 5}" stroke="{colors.sub}" stroke-width="2.5" fill="none"/>')
            m = y_of(mean[name])
            out.append(f'<path d="M{centre - 34} {m:.1f}H{centre + 34}" stroke="{colors.ink}" stroke-width="3"/>')
            for seed, value in enumerate(vals):
                x = centre - 26 + seed * 13
                out.append(f'<circle cx="{x}" cy="{y_of(value):.1f}" r="7" fill="{series[name]}" '
                           f'stroke="{colors.panel}" stroke-width="2"/>')
            out.append(text(centre, PLOT_BOTTOM + 64, f"{len(vals)} seeds", 24, colors.dim, anchor="middle"))
    out.append("</svg>")
    return standalone("\n".join(out))


def outputs():
    groups = read_values()
    check_claims(groups)
    files, manifest = {}, {}
    for theme in THEMES:
        target = variant_path(os.path.join(FIGDIR, NAME), theme)
        files[str(target)] = draw(palette(theme), groups)
        manifest[target.name] = {"script": SCRIPT, "inputs": [INPUT],
                                 "shows": "the result-figure example of Writing pages, invented values" if theme == "dark"
                                 else f"{NAME} in the light theme, for slides and print"}
    files[os.path.join(FIGDIR, "manifest.json")] = json.dumps(manifest, indent=2) + "\n"
    return files


def main():
    check = "--check" in sys.argv[1:]
    files = outputs()
    stale = []
    for path, content in files.items():
        current = open(path).read() if os.path.exists(path) else None
        if current != content:
            stale.append(os.path.relpath(path, REPO))
            if not check:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w") as fh:
                    fh.write(content)
    if check and stale:
        sys.exit("stale figures, rerun draw_figures.py: " + ", ".join(stale))
    print(("figures are current" if check else f"wrote {len(stale)} of {len(files)} files") + ".")


if __name__ == "__main__":
    main()
