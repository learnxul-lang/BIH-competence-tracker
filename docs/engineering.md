# Engineering foundation (CT001–CT010)

- CT001: ignore local databases, caches, environments and secrets; remove previously tracked generated files from the active tree.
- CT002: document setup, scope, operations and limitations.
- CT003: explicit environment settings, fail-closed production configuration, external secrets.
- CT004: bounded Django and psycopg dependencies; resolve and review upgrades in CI. Exact lockfiles and supply-chain audit automation are follow-up work.
- CT005: SQLite development and PostgreSQL support; migrate approval statuses; preserve the existing User/profile relationship.
- CT006: least-privilege CI with pinned action commits, SQLite and PostgreSQL jobs, and production settings checks.
- CT007: regression tests for access control, status, login, logout, CSRF, and placeholder endpoints.
- CT008: console logging without request payloads, explicit error responses and atomic registration.
- CT009: Django password validators, CSRF-protected POST logout, approval checks on each participant request, staff authorization and production transport/cookie settings.
- CT010: retain four Django apps, canonical namespaced URL routes and shared access decorators.

## Workflow
Create a focused branch, write tests, run CI, review migrations and security implications, then open a pull request. Keep application behavior in its owning app; use Django migrations for database changes. Do not access other BIH repositories from this application. Use the Django admin to manage existing approval fields until a dedicated role/approval workflow is implemented.

## Outstanding security work
Production deployment, secret/history remediation, database backup/restore drills, login throttling, granular staff permission design, external monitoring, privacy review and dependency vulnerability scanning are not implemented by this baseline. The public historical database must be evaluated by its owner; avoid downloading or publishing any records. Do not deploy until production-specific checks have been completed.
