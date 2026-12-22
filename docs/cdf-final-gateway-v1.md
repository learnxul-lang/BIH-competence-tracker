# CDF Final Competency Gateway V1.0 — phase 1 pilot

Approved design: A theory 20 marks/45 min; B practical 35/120 min;
C capstone 30/7 days; D technical defence and live modification 15/30 min.
Overall >=75/100 AND section minima 12,21,18,9. Require all 34 mastered
practice sets (existing 80% gate), 34 independently graded labs at >=65
and six independently graded phases at >=65. New capstone replaces the old
capstone only in the new version; historical qualifications and all existing
specialization access remain unchanged. No retroactive grading.

Phase 1 implements independent policy/eligibility, a private dashboard and
Section A using the DS101 timed-attempt pattern with distinct models and
additive migration 0012. Explicit start, one attempt per version, server
deadline, revision checks, owner-only responses, bounded marks, independently
confirmed grade and no server execution. The initial reviewer role is
restricted to active superusers other than the candidate. Public repository
contains prompt templates, so this is a pilot, not a secret bank; keyed
numeric variants alone do not establish equivalence or examination integrity.

Pilot feature flag BIH_CDF_GATEWAY_PILOT_ENABLED defaults off (also requires
BIH_PUBLIC_LEARNING_ENABLED and canonical learning host). Pilot URL
/learning/cdf-gateway/. No existing prerequisite, course record or grade
modified; no automatic credential or specialist progression. No real learner
activation until academic and technical signoff.

Remaining work:
- B: independently issued synthetic data, isolated Python/SQL editors,
  timed drafts, separate reviewer fixtures and manual rubric.
- C: pinned dataset/archive checksum, reproducible repository evidence,
  independent review, seven-day deadline.
- D: assigned assessor, scheduled defence/live modification, novel inputs,
  rubric and locked grades.
- Aggregate verified stored marks; versioned opt-in routing, assessor scoping,
  appeals, resits, accommodations, equivalence pilot and historical-credit policy.
- Verify migration and restore in staging; full SQLite/PostgreSQL Django CI,
  browser/CSRF/mobile/accessibility tests, security and academic review.
  Run python project/manage.py test learning.test_cdf_gateway.
  Do not activate the pilot or replace the current qualification path until approved.
