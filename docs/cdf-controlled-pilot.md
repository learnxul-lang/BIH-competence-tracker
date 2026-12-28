# CDF V1.0.7 — controlled activation safeguards

The deployed application uses the Vercel Marketplace Neon integration. Standalone
Neon account access does not establish ownership of that database. Never use a
different database or copy real learner records to a preview.

## New controls
- Production candidate access always requires an explicit allowlist of at most
  50 approved DS/DE participant user IDs: BIH_CDF_GATEWAY_COHORT_IDS. Empty or
  malformed values deny all candidates. Other existing prerequisites remain.
- BIH_CDF_GATEWAY_PILOT_ENABLED and BIH_CDF_GATEWAY_CREDIT_ENABLED remain
  independent and default off; keep credit off during pilot. Set the cohort
  before enabling pilot. Do not use development settings to bypass production.
- Read-only superuser endpoint on the canonical learning host:
  /learning/cdf-gateway/readiness/. It reports only migration/schema status
  and cohort size, no credentials or learner identifiers.
- Trusted management command: BIH_DB_USE_DIRECT=true python project/manage.py
  check_cdf_gateway. It verifies migrations 0012/0013 and expected table columns.
- New CI uses ephemeral PostgreSQL, real synthetic prerequisites, existing
  end-to-end section tests and a synthetic backup/restore rehearsal. No real
  database access or production secret is required. This is a technical pilot
  harness, not an academic or live learner pilot.

## Production operator steps
1. Verify current production backup and retention in Vercel Storage > Neon;
   obtain provider-side restore evidence on an approved isolated target.
2. Run the read-only readiness command using production direct connection
   in a trusted environment. If migrations are pending, review the migration
   plan and take a verified backup before running:
   BIH_DB_USE_DIRECT=true python project/manage.py migrate --noinput
   Repeat the readiness check; compare pre/post record counts in the trusted
   environment without exporting participant records. Never migrate on HTTP.
3. Confirm CI on exact reviewed commit, perform academic/security signoff,
   choose consenting eligible pilot participants, record their internal IDs
   securely in Vercel production env, enable pilot, leave credit off, redeploy
   exact reviewed code. Check learner, outsider, supervisor and expiry behavior.
4. Conduct supervised A–D pilot; record observed results and issues before any
   broader rollout. Keep the previous qualification pathway intact. Restore
   plan and real pilot are distinct from CI; do not claim them completed.
5. If problems arise, disable pilot and redeploy; preserve all attempts.
