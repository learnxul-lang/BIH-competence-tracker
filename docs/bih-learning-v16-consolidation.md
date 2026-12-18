# BIH Learning V1.6 — Interface consolidation

The V1.5 classroom and public field library remain authoritative. The homepage presents fields; the searchable library presents courses. Each course card opens the existing classroom directly.

Compatibility GET/HEAD redirects:
- /learn/ → /
- /courses/common-data-foundations/ → /learn/common-data-foundations/
- /learn/python-for-data/ → classroom overview
- Old module URLs → first approved lesson in that module
- Old lesson URLs → the matching approved topic or primary teaching unit
- /learning/foundation-v3/... → /learning/foundation/...

All 43 legacy lesson IDs use existing curriculum mappings; incomplete approval of a whole unit falls back to a read-only single approved lesson in the same updated template, not an unlocked unit. Unknown or unpublished lessons still return 404. Old member write requests retain the original protected handlers. The public index flag and canonical production origin remain required; the sitemap lists approved canonical classroom paths, not redirects. Professional and SQL pages retain their existing noindex policy pending separate explicit indexing approval. Existing consent and attribution remain opt-in.

No migrations, grading contracts, learner records, source packs, simulation code, or assessment logic are modified. Run the complete Django and Playwright suites before merging; verify old URLs, canonical sitemap, access boundaries, all original simulation coverage and actual deployment after merge.
