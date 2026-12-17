# CDF V5 release review and activation gates

This branch is a review candidate, not a deployed or accredited curriculum. The official V3 assessment version, gates, rubric, submission history and existing professional/SQL saved-work revisions remain authoritative. PR #71 is the prerequisite presentation change.

## V5 scope

- 64 focused teaching additions: 34 core activities, four preparatory topics, 10 professional topics and 16 SQL lessons. Preserve pinned sources and present original lesson material at one primary owner.
- 102 optional independent core questions, 34 optional mastery-transfer items and a separate 400-item professional review bank (200 retained conceptual + 150 scenario + 50 performance prompts). Keep these outside original scored practice.
- 98 executable review components: 34 core (136 fixtures, of which 34 are retained for reviewer use), 42 professional (87 fixtures), 22 SQL (44 fixtures). Reviewer-only fixtures are absent from the browser context; they are not a secure exam bank. Version each contract with its content SHA256.
- Six phase evidence proposals and final capstone evidence proposal. Review components are not a substitute for actual project artifacts, explanation, chart quality, statistical assumptions, database design or manual assessment.
- Administrator opt-in preview (?stage=lab&v5_preview=1 for core; ?v5_preview=1 for other labs). Existing runner, isolated in-memory SQL or browser Python; no write to official grades, unlocks, submissions or progress. Preview code is not saved.
- Public original, professional and SQL interactive-control sweep; targeted correctness and visual regression cases. Private runtime material depends on an independently supplied protected pack.

## Release gate sequence

1. Verify and merge PR #71. Rebase/re-target this stacked PR to main, and rerun all checks.
2. Review every teaching addition for clarity, accurate examples, primary lesson placement, and nonduplication. Obtain a protected-pack reviewer to inspect unavailable private visual definitions and their permitted runtime.
3. For each simulation check numerical calculations independently, boundary values, labels/units, accessibility, reset, mobile layout, and no unexpected network access. The browser sweep demonstrates interaction/rendering only; it does not certify every mathematical model. Record per-visual reviewer signoff.
4. Review all independent fixtures, starter contracts, professional question model answers, mastery distractors, rubrics, and manual evidence requirements. Preserve project tasks that cannot be evaluated solely with a function.
5. Require a clean Django and Chromium run on the final commit, including database matrix, access checks, original grading invariants, old saved-work recovery, and isolated executable previews. Test representative previews end-to-end with correct and incorrect solutions. Do not infer final results from an earlier commit.
6. For any future activation, approve a separate versioned-assessment implementation PR. Existing submissions and attempts must remain bound to their original assessment/version and rubric; old records must not be regraded or rewritten. Introduce a new opt-in version for new attempts only after the routing and migration plan has been tested with anonymized historical data in staging. Do not use in-place edits to old JSON packs or historical grades.
7. Before deployment, back up the database, verify restore in staging, compare learner/submission/grade counts and sample historical results before/after, and confirm production routing. Rollback must disable the new version without erasing any attempts. Require administrator approval for activation, separate from teaching-only review.
8. Do not claim formal certification or equivalence on the basis of self-review questions or automated fixture passes.

No production database operation or learner migration is included in this branch. Release remains blocked until the remaining academic review, protected-pack verification and latest CI results are complete.

## Review evidence and signoff (17 December 2026)

- PR #71: prerequisite fixes verified by Django SQLite/PostgreSQL and browser CI at `8b397e5`. Integrated into the V5 branch without merging main.
- Individual public-source and professional checks: `tests/cdf-v5-source-audit.test.cjs` and `tests/cdf-v5-professional-audit.test.cjs`. Identity coverage plus representative mathematical and conceptual expectations. The combined V4/V5 demo suite passed 171 checks after correction of the density units.
- SQL audit: `project/learning/v5_sql_visual_audit.py` checks all 59 public SQL visual IDs and compares 11 table-model visual families against independently executed SQLite queries. Browser and Django workflows passed at `e66a739`. This is representative coverage, not proof over all inputs.
- Added historical-record snapshot regression across all 98 executable review GET routes and four representative browser execution paths with correct/incorrect inputs. Django passed at `bf80b6a`; final-head browser and Django results must be checked separately.
- Reviewed the new 150 scenario and 50 performance model answers and 102 core practice answers for substantive correctness; clarified Celsius, SQL HAVING, causality and p-value wording. Formal assessor acceptance is still required.
- Six protected visual definitions cannot be inspected in the public repository/CI environment. A reviewer with authorized access must supply independent correctness, interaction, accessibility and reset results before accepting the entire simulation set.

### Proposed manual assessment evidence (review only)

For each independent lab, record: contract revision; submitted artifact; expected/actual outputs including a boundary case; explanation of method; limitations; reviewer decision and feedback. Require artifact inspection even where automated fixtures pass.

| Area | Required manual evidence |
|---|---|
| Python/data preparation | Reproducible code, data types, handling of missing/invalid values, and a justified validation strategy |
| NumPy/pandas | Correct axes, shape, indexing and transformations; trace intermediate results and explain assumptions |
| Statistics | Appropriate method, explicit population/sample assumptions, units and interpretation; distinguish association from causation |
| Visualization | Accurate axes, scale, legend, units, accessible encoding and interpretation; verify the data behind the plot |
| SQL | Schema/keys and constraints, query semantics, NULL behavior, deterministic ordering where needed, and independently verified result sets |
| Professional projects | Complete deliverable, documented method, reproducibility, limitations and communication to intended audience |

For each of the six phase reviews and the capstone, the assessor must inspect the full artifact, trace evidence to the stated competencies, independently reproduce a representative result, and document any missing or incorrect evidence. Record each criterion as met / not yet met / not applicable with rationale. This is a proposed review checklist, not a replacement scoring rubric, pass threshold or official assessment record.

### Approval record (not yet signed)

- Technical reviewer: name/date, exact final commit, workflow results, outstanding defects.
- Academic reviewer: name/date, accepted teaching and assessment evidence, any amendments.
- Protected-pack reviewer: name/date, six visual IDs and test evidence.
- Release owner: name/date, authorization to merge the prerequisite and review branch in order; final checks after retargeting.
- Activation owner (separate future approval): verified staging restore, historical record comparison, versioned routing, rollback and release authorization.

Do not approve or deploy on the strength of an earlier green commit alone. No historical learner records are to be migrated, rewritten or regraded as part of this review.
