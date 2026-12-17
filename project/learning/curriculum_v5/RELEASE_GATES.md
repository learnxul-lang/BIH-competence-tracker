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
