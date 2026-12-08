# CT011–CT020 — Authentication and role management

## Roles and trust boundaries
- Participant: profile exists and is approved; suspension blocks participant routes immediately.
- Administrator: explicit administrator grant (or active infrastructure superuser); can review and transition participant profiles and view the audit trail. Cannot assign roles, disable accounts or approve themselves.
- Assessor: explicit assessor grant; separate protected workspace. Grading and scoped assignment are later phases.
- Superuser: provision using Django createsuperuser; can grant/revoke administrator and assessor independently, and disable/enable non-superuser accounts. Django generic admin is reserved for superusers and BIH records are read-only there.
- Multiple roles are independent; participant approval/suspension does not implicitly grant/revoke staff roles. Use global account disable to block every role. Existing Django staff flags are NOT automatically migrated into BIH administrator grants: a superuser must review and grant access explicitly. Legacy case-insensitive username collisions are denied until resolved by an operator.

## Lifecycle
New registration is pending. Administrators may transition pending→approved/rejected, approved→suspended, rejected→pending, suspended→approved/rejected. POST + CSRF required; approval and audit write in one transaction. Role changes and global account changes are also transactional. The workspace exposes only current roles, and server checks re-evaluate each protected request.

## Recovery and operations
Enable BIH_RESET_EMAIL_ENABLED only when TLS SMTP is configured. Django expiring single-use reset tokens, 30-minute timeout, generic recovery response; no plaintext passwords or reset tokens in audit records. Configure BIH_RESET_DOMAIN as the canonical hostname from BIH_ALLOWED_HOSTS for production and ensure proxy headers are properly configured. Email delivery is not provisioned here. Legacy duplicate recovery email addresses require operator resolution. Generic Django admin login redirects to the audited BIH login; direct infrastructure CLI operations remain outside application audit. Schedule python project/manage.py prune_auth_throttles regularly. Rate limits use HMAC keys and shared database counters (8 per identifier, 300 global, 15-minute fixed window per action). They are a baseline, not a substitute for edge rate limiting, MFA or bot protection; global limits can be exhausted and should be tuned. Login and recovery do not query external repositories.

Audit events cover registrations, login success/failure/denial, logout, reset requests/completion, role changes, account state and approval transitions. No submitted password, email or token is stored in audit detail. Privileged database/CLI operations can bypass the application audit; restrict those credentials and define retention and backup policies before launch. Lists currently show the first/latest 100 records; pagination and filtering are follow-ups. Recovery requires a working SMTP service; production hosting/database and live account testing remain separate.
