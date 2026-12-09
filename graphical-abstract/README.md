# graphical-abstract

A Skill for generating and editing single-page graphical abstracts from research material, with editable layered sources and compliant exports.

Focused on three directions:

1. **Question/mechanism extraction** — panel-keypoint mapping (question/method/result/conclusion), with explicit on-figure vs caption-only division.
2. **Data encoding & legend** — map core results to color/brightness/length/area channels, with a colorbar/size legend, units and min/max tied to the original data; viridis (colorblind/grayscale-safe) and Okabe-Ito palettes.
3. **Editable source & export** — layered SVG with replaceable fonts, plus PDF/PNG/TIFF/EPS with font-embedding and resolution checks.

## Usage

```bash
python3 scripts/run_pipeline.py --spec assets/example-abstract.json --outdir out/
# -> figure.svg (layered editable) + figure.pdf/png/eps/tiff + pipeline_report.json
```

`assets/example-abstract.json` is illustrative (placeholder panels/entities/values), not a real case answer.

## Structure

- `SKILL.md` — purpose, workflow, minimal example, self-check.
- `references/` — panel-keypoint, data-encoding, editable-export, exception-handling.
- `scripts/` — validate_abstract, render_abstract, export_figure, make_result, run_pipeline.
- `assets/` — abstract-schema, result-template, example-abstract.

## Dependencies

Python 3 + `matplotlib` + `Pillow` + `pdftocairo`/`pdffonts` (poppler). No cairosvg/Inkscape.
