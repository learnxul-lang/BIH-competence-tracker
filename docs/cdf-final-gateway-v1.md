# CDF Final Competency Gateway V1.0 — integrated pilot

## Approved examination
A theory 20 marks / 45 minutes; B practical 35 / 120 minutes; C capstone
30 / 7 days; D technical defence and live modification 15 / 30 minutes.
Overall >=75 AND section minima 12,21,18,9. Require 34 mastered practice
sets (80%), 34 independently graded labs >=65, and six graded phases >=65.

## Implementation
- V1.0.1: private dashboard, prerequisite verification, personalised theory
  snapshot, server timing and immutable-through-application manual grades.
- V1.0.2: five core practical tasks (Python, NumPy, pandas, cleaning,
  visualization). Distinct deterministic issued and reviewer fixtures,
  browser Python/plot runtime, revision-checked draft saves, final locking,
  independent evidence and bounded per-task marks. SQL is not a separate
  mandatory task in this core pilot; assess curriculum-aligned Python skills.
- V1.0.3: seven-day community-data investigation; synthetic CSV and SHA-256
  pinned at issuance; owner-only exact download; commit URL + digest +
  reproducibility evidence; separate novel CSV and independently verified
  marking. No external repository fetched or executed by Django.
- V1.0.4: active superuser independently schedules and supervises a 30-minute
  combined defence/live modification after a verified Section C pass.
  Explicit start within scheduled UTC time plus 30 minutes; oral evidence
  recorded before coding release. Assigned supervisor alone accesses session;
  no self-review; same server deadline; independent rubric /7 and /8.
  Meeting arranged externally. No automatic proctoring or calendar invitation.
- V1.0.5: read-only aggregation of stored official marks, prerequisite checks,
  section floors and overall mark; separate credit flag can add a verified
  gateway pass to the existing specialist prerequisite. Existing V2/V3 passes
  are honored. This is an additive opt-in pathway, not mandatory replacement
  of the older capstone; future enrollment policy must explicitly assign
  new cohorts to the gateway before retiring old access rules.
- V1.0.6: additive migration, backend regression tests, documented staging
  and release gates. CI must be run against final head; no test is evidence
  of real learner examination integrity or academic equivalence.

## Pilot controls
BIH_CDF_GATEWAY_PILOT_ENABLED defaults false and requires
BIH_PUBLIC_LEARNING_ENABLED and canonical learning host. Entry:
 /learning/cdf-gateway/; reviewer: /learning/cdf-gateway/assessor/.
BIH_CDF_GATEWAY_CREDIT_ENABLED independently defaults false; leave false
until migration, academic review, security and progression testing completed.
No old records modified; no production flag changes. Apply additive migrations
0012 and 0013 only after backups and staging verification.
Run python project/manage.py test learning.test_cdf_gateway learning.test_cdf_gateway_sections
and the complete CI, makemigrations --check and browser suites.

## Review and activation gates
1. Review exact final commit, compare database migration and historical
   row counts, exercise restoration. All checks must pass.
2. Protected staging, synthetic accounts; verify learner/other/anonymous/
   suspended/staff/superuser roles, no self-review, CSRF, reload, late writes,
   mobile keyboard, screen reader, plot runtime, independent fixture isolation,
   download digest and supervised start/release boundaries. Browser output
   is advisory. Public source contains contracts; keyed variants alone do
   not make a secure exam bank or establish equivalent difficulty.
3. Academic assessor signs off rubrics, unseen variants and difficulty;
   supervised pilot measures completion, timing, integrity and moderation.
   Current pilot uses explicit saves, one attempt/version, superuser-only
   marking and self-assignment of a different candidate to a supervisor;
   delegated assessor administration, audited rescheduling, accommodations,
   appeals, retake policy, enforced new-cohort enrollment and archival of
   external GitHub evidence remain future release requirements.
4. Release owner approves pilot separately from specialist credit. Disable
   flags to rollback UI/credit, preserve all attempts; after granting credit
   in production establish an explicit grandfathering policy before rollback.
   Never reverse migrations containing learner evidence without approved
   recovery plan. No automatic certificate issuance.
