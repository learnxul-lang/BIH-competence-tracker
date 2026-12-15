# Module 00 data formats refinement
Owner-approved teaching refinement. Addendum on the already published lesson IDs, not a replacement of the pinned V2.2 source or V4 practice pack.

- Module 00: definitions, nine examples, CSV record explorer, nested JSON tree, CSV/JSON/XML representation converter with copy and character count, JSON key/value SVG, XML element SVG, XML tree SVG and retail integration SVG.
- Module 01: standard library CSV, JSON and XML readers (functions/modules/classes).
- Module 02: NumPy numerical CSV columns.
- Module 03: Pandas read_csv, read_json, read_xml with etree for the trusted example, and json_normalize.
- Module 06: Matplotlib visualises prepared data, with an illustrative bar chart.
- Module 07: EDA compares equivalent sources and avoids triple-counting.
- Five downloadable synthetic files, no participant data. Local Python examples do not claim to upload files to the browser studio.
- All existing source content, 43 stable lesson IDs, pinned hashes, approved lesson list, V3 assessment rules and the imported V4 pack remain untouched. Existing private practice is preserved. The five proposed knowledge-check questions require a separate reviewed private-pack update; they are not published with answers or included in this PR.
- External JavaScript scoped to each teaching component; native expandable tree, static SVGs, readable examples without JS. No arbitrary code, external requests or runtime downloads.
- Test via Django CI, browser smoke (mobile, interactions, fallback), and synthetic sample equivalence. Do not merge until current-head tests and review pass.
