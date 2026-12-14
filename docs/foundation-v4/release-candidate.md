# V4.0.0 release candidate — Open Learning & Interactive Mastery
Target stable version 4.0.0; status RC pending acceptance. Alpha.1 was merged in PR #45. This branch integrates alpha.2–alpha.7 and beta/RC code without activating production. Companion curriculum PR: https://github.com/Beacon-Innovation-Hub/LEARNING-RESOURCES/pull/6.

## Implemented
- 43 server-rendered teaching pages from all ten V2.2 modules, pinned to source commit 3d902bca2a95d4701f86ee6e6f7ef3b04695d732 and Git blob b59f69ab1a44b1fd201a3302acbeb77f1490c4bc. The teaching projection strips predictions, answer reveals, independent practice and official lab/capstone instructions; public Module 09 describes the integrated workflow only. Original guide links remain in course/module pages. Existing official V3 path and legacy credits are unchanged.
- 46 public interactive teaching variants in an allowlisted registry (plus existing BILM visuals where referenced). Two V2.2 quiz markers are intentionally not exposed as public practice.
- Public course, module and lesson routes; metadata, canonical URL, breadcrumbs and JSON-LD, sitemap, robots, optional URL-prefix GSC verification meta, internal links, responsive layout, lazy runtime, staging noindex.
- Dedicated V4 Django app with additive migration: approved private practice packs, append-only formative attempts, per-user laboratory drafts, spaced review, opt-in conversion events. Protected Python Studio reuse, CSV sandbox, bounded PNG plot preview; client reports and self-reported completion never confer competence.
- Private practice pack prepared separately (not in public Git): 373 questions (42 V2.2 predictions, 126 reinforcement tasks, 105 module tasks, 100 new exact-check questions); 15 supplementary labs with 52 tested reference cases. SHA256 revision c55f7ee62defbed7f8a70f6d627ba1b137205e7f1e9a496239c799d694f3364a. Remaining 55 supplementary labs are long-term scope, not a new gate.
- Opt-in first-party attribution with 30-day retention, consent withdrawal, server deduplication, registration and approval hooks, admin-only aggregate report. No external marketing services or participant code/grades transmitted. Direct/unknown traffic remains unknown; referrer-based attribution is approximate.

## Local/staging procedure
Protect staging with deployment access protection. Use synthetic accounts and isolated PostgreSQL; do not copy production data. Install requirements and run the existing SQLite/PostgreSQL CI, Node tests, browser smoke and migrations. V4 migration only creates new tables. Use a verified private copy of BIH_V4_PRIVATE_PRACTICE_PACK.json supplied to the authorised operator, never commit the pack or its answers to a public repository.

```sh
python project/manage.py check --fail-level WARNING
python project/manage.py makemigrations --check --dry-run
python project/manage.py migrate --noinput
python project/manage.py test users dashboard learning grading v4learning users.hosting_tests
python project/manage.py import_v4_practice /secure/path/BIH_V4_PRIVATE_PRACTICE_PACK.json --validate-only
# After instructor/rights review only:
python project/manage.py import_v4_practice /secure/path/BIH_V4_PRIVATE_PRACTICE_PACK.json --approve
```

For synthetic local/test preview set BIH_PUBLIC_LEARNING_ENABLED=true, BIH_PUBLIC_LEARNING_PREVIEW=true, BIH_ENV=test (or development), BIH_V4_PRACTICE_REVISION=c55f7ee62defbed7f8a70f6d627ba1b137205e7f1e9a496239c799d694f3364a. Default all feature/analytics/index flags false. Never configure a real production deployment as development to bypass reviews. Course /learn/python-for-data/; member practice /learning/v4/practice/; data sandbox /learning/v4/datasets/; admin analytics /learning/v4/analytics/.

## Production release gates
1. Review both PRs and obtain full current-head CI evidence. Confirm all 43 individual teaching IDs reviewed, rights and pedagogical correctness, source checksums, private pack validation and instructor approval. Production publication uses BIH_PUBLIC_LEARNING_APPROVED_REVISION and comma-separated BIH_PUBLIC_LEARNING_APPROVED_LESSONS; no approval is inferred from Git commits.
2. Verify backups/restoration, migration plan and before/after counts/identities for existing records. Deploy reviewed commit to protected staging; test anonymous, pending, suspended, approved DS/DE, other department, administrators/assessors; verify cross-user isolation, CSRF, cache behavior and V3 prerequisites/grades.
3. Pilot 5–10 approved participants in modules 00–02. Collect baseline, equivalent post-learning and delayed recall evidence; check runtime startup >=95% on supported devices, mobile/low-bandwidth initial payload <250 KB (compressed, excluding requested media), accessibility and no critical/high security issues. Browser tests are not a substitute for real-user pilot or full security review.
4. Configure canonical HTTPS origin (exact production hostname), approved blob and reviewed lesson IDs; only then enable BIH_PUBLIC_LEARNING_INDEX on production. For Search Console verify actual property ownership (DNS TXT for domain property; optional BIH_GSC_VERIFICATION meta for URL-prefix), inspect canonical lesson URLs and submit /sitemap.xml. No live domain/property or indexing claim in this PR. Preview and noncanonical hosts are noindex. Review analytics privacy/retention first; enable only if approved. Run purge_v4_analytics daily through an authorised scheduler/operations job; it is not provisioned automatically.
5. Verify deployment and public search routes, private pack and runtime, backups and regression. Stable tag/release 4.0.0 only after all gates and production approval. No paid resources or production mutation authorised by this code PR.

## Evidence and limitations
The original alpha.1 workflows passed. This candidate has new automated Django permission, curriculum, SEO, isolation and analytics tests, 50 JS demonstration checks, and browser smoke covering responsive independent controls and protected scientific runtime/plot preview. Current-head CI must be checked after PR creation; local environment has no Django and cannot clone GitHub. Local reference solutions passed 52/52 cases across 15 labs; exact questions and self-review tasks are not official marks. Source teaching-only projection has 43 pages and no prediction/reveal markers; pack remains external and cannot be used until securely imported. Real-user pilot, actual SEO performance, Search Console verification, production deployment, complete WCAG audit and restoration drill remain release gates. The remaining 55 labs are planned follow-on work.

## Rollback
Disable BIH_PUBLIC_LEARNING_ENABLED, BIH_PUBLIC_LEARNING_INDEX and BIH_V4_ANALYTICS_ENABLED. Revert to previous reviewed application commit if required; do not reverse the additive migration if V4 data exists. Preserve new records for authorised export/retention, and never alter old assessment records. In a failed deployment restore only under the approved backup/incident procedure. Existing V3 remains accessible throughout.
