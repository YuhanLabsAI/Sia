---
name: scientific-visualization
description: Honest, readable figures: scales, uncertainty, and accessible design.
---

# Scientific Visualization

Make figures that show the data's structure and uncertainty without distortion.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

figures must be honest and readable: scales, uncertainty, accessibility, no chartjunk distortion.

## When not to use

decorative graphics with no data claim — do not borrow scientific figure conventions for marketing.

## Assumptions

Every visual encoding (position, length, colour) will be read quantitatively by someone; truncated axes and dual axes will mislead.

## Method (adapt freely)

1. Choose chart type from the comparison being made.
2. Show uncertainty (intervals, distributions) wherever estimates appear.
3. Keep axes honest: label truncation, avoid dual-axis traps.
4. Use colorblind-safe palettes; encode redundantly (shape+color).
5. Caption states n, method, and what the figure cannot show.
6. Export vector (SVG) plus the data behind the figure.

## Instruments (Sia tools)

- `sia.visualization.svg_chart`
- `sia.meta.forest_plot`
- `sia.meta.funnel_plot`
- `sia.data.csv_profile`
- `sia.publishing.figure_embed`
- `sia.publishing.table_render`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Profile data first; choose chart type by variable types; include uncertainty (CI/prediction interval) wherever an estimate is plotted; label units and n.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
print(lab.invoke("sia.meta.forest_plot", {"effects": [0.32, 0.45, 0.18],
                 "standard_errors": [0.10, 0.12, 0.09], "labels": ["A", "B", "C"]}))
```

## Result interpretation

Forest plots show per-study effects + pooled diamond: read heterogeneity, not just whether the diamond crosses null. Funnel asymmetry has many causes besides publication bias.

## Verification

- [ ] Figure regenerable from exported data + code.
- [ ] Uncertainty visible for every estimate.
- [ ] Caption includes n and method.
- [ ] A reader can recover approximate values from axes; colour choices survive greyscale/colour-vision checks.

## Failure modes and failure handling

- Truncated axes exaggerating small effects.
- Mean bars hiding bimodal distributions.
- Rainbow palettes with no perceptual order.

Recovery: If a figure needs a paragraph of warnings to not mislead, redesign the encoding instead of adding warnings.

## Limitations

SVG chart tool is dependency-free and basic (no interactive/accessibility metadata beyond labels you supply); complex figures need an external plotting library recorded in provenance.

## Evidence requirements

Figure + underlying data table, scale/axis decisions, uncertainty definition, alt-text/caption stating the takeaway and caveat.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
