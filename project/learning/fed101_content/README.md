# FED101 1.0.0 release candidate

The public teaching source is the byte-identical `curriculum.json` in
Beacon-Innovation-Hub/LEARNING-RESOURCES under SOFTWARE DEVELOPMENT/FRONTEND/FED101.
Compare SHA-256 against manifest.json before approving a synchronised revision.
The practice contract is versioned together with teaching content; its answers
are server-side in the UI, but this public source repository is not an exam vault.
Treat practice as formative, never as proof of official competence.

## Release controls

- Independently set BIH_PUBLIC_LEARNING_ENABLED and BIH_FED101_ENABLED in preview.
- FED101 is disabled by default; BIH_FED101_INDEX is a separate production opt-in.
- The course library lists it in Front-End and Full-Stack only.
- Approved participants may submit; no public or unapproved-user grades.
- Use normal BIH grading inbox for independently reviewed code, README and defence;
  practical /60, defence /30, documentation /10, minimum total 70 and dimension
  minimums 36/18/6. Do not award marks from the learner's browser preview.
- Existing submissions are immutable; reviewed failures may be reassessed as a
  fresh attempt with earlier evidence and grades retained. Pending or passed
  attempts cannot be overwritten. Formal certification remains separate.
- Data exercises and historic records are untouched. Models are reused with
  FED101-specific revision and lesson keys; no schema migration is required.
- Browser preview: sandboxed opaque iframe, no same-origin permission, CSP
  restricts network and forms, no server execution. Arbitrary JavaScript can
  still exhaust browser resources or navigate its own frame; use only trusted
  learner code, do not enter credentials, and verify real projects independently
  in a managed environment. It is not a high-stakes code execution sandbox.
- Before release: run Django CI, mobile/keyboard checks, all 22 demos in a real
  browser, end-to-end registration and assessor workflow, sitemap/noindex check,
  and verify the canonical GitHub course has merged.

## Phase 2 teaching edition (2.0.0 RC1)

Public classroom pages now load the separately checksummed `teaching_v2.json`
overlay; the source repository publishes matching module Markdown notes and a
byte-identical JSON file. The V1 curriculum, practice bank, assessment revision
and competence gates are unchanged. The overlay adds 22 model-based teaching
illustrations (17 selectable scenarios and five input-driven models), worked
traces and self-checks. Public models are local-only, with text equivalents; they
never award marks or run learner-supplied code. Existing runnable previews
retain their separate sandbox. No feature flags or SEO settings are changed.
