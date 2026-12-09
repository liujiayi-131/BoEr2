# bio-pathway-diagram

A Skill for generating and editing biological mechanism / pathway diagrams from research material, with editable layered sources and compliant exports.

Focused on three directions:

1. **Biological entity & naming** — gene vs protein, species prefix, synonyms/old names, complexes & family members, entity IDs and source annotation; catches 同名异义 (same name, different entity) and 异名同义 (overlapping aliases).
2. **Interaction & regulation semantics** — maps 促进/抑制/磷酸化/泛素化/结合/募集/转运 etc. to distinguishable arrow/endpoint styles, with evidence strength (solid / dashed / dotted) separating supported from speculative connections.
3. **Editable source & export** — layered, clearly-named SVG with replaceable fonts, plus PDF/PNG/TIFF/EPS at target resolution with font-embedding checks.

## Usage

```bash
python3 scripts/run_pipeline.py --spec assets/example-pathway.json --outdir out/
# -> figure.svg (layered editable) + figure.pdf/png/eps/tiff + pipeline_report.json
```

`assets/example-pathway.json` is illustrative (placeholder entities/relations), not a real case answer.

## Structure

- `SKILL.md` — purpose, workflow, minimal example, self-check.
- `references/` — naming-norms, interaction-semantics, pathway-topology, editable-export, exception-handling.
- `scripts/` — validate_pathway, render_pathway, export_figure, run_pipeline.
- `assets/` — pathway-schema, result-template, example-pathway.

## Dependencies

Python 3 + `matplotlib` + `Pillow` + `pdftocairo`/`pdffonts` (poppler). No cairosvg/Inkscape.
