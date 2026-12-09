# experimental-setup-diagram

A Skill for generating and editing experimental-setup / process-flowchart / technical-route diagrams from research material, with editable layered sources and compliant exports.

Focused on three directions:

1. **Step sequence** — numbered flowcharts (main sequence, parallel branches, loops/feedback, termination), with step numbers mapped 1:1 to the source text.
2. **Technical route** — phases as swimlanes (goal/methods), milestones, and dependency edges, showing progression rather than a flat listing.
3. **Editable source & export** — layered SVG with replaceable fonts, plus PDF/PNG/TIFF/EPS with font-embedding and resolution checks.

## Usage

```bash
python3 scripts/run_pipeline.py --spec assets/example-route.json --outdir out/
# -> figure.svg (layered editable) + figure.pdf/png/eps/tiff + pipeline_report.json
```

`assets/example-route.json` is illustrative (placeholder phases/steps/milestones), not a real case answer.

## Structure

- `SKILL.md` — purpose, workflow, minimal example, self-check.
- `references/` — step-sequence, technical-route, editable-export, exception-handling.
- `scripts/` — validate_route, render_route, export_figure, make_result, run_pipeline.
- `assets/` — route-schema, result-template, example-route.

## Dependencies

Python 3 + `matplotlib` + `Pillow` + `pdftocairo`/`pdffonts` (poppler). No cairosvg/Inkscape.
