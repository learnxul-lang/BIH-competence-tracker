# BIH Competence Tracker

Standalone Django application for Beacon Innovation Hub participant development. This repository does not connect to other BIH repositories or organization APIs.

## Current scope
Registration, approval status, login/logout, protected dashboard and Django administration form the foundation. Learning, grading, competence progression and custom administration remain future phases. Incomplete endpoints return HTTP 501 instead of silently failing.

## Local setup
Requirements: Python 3.13 recommended (Django 6 supports 3.12–3.14), Git.

```bash
git clone https://github.com/learnxul-lang/BIH-competence-tracker.git
cd BIH-competence-tracker
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python project/manage.py migrate
python project/manage.py createsuperuser
python project/manage.py runserver
```

On Windows PowerShell activate with ` .\.venv\Scripts\Activate.ps1 `. Visit http://127.0.0.1:8000/ and /admin/ for administration. Sign in through /login/ with the created superuser username, then use the BIH workspace to approve participants and grant administrator/assessor roles. Django staff status alone confers no BIH authority. Never share administrator credentials.

## Configuration
See .env.example for environment variable names; export values into the shell (the file is not loaded automatically). Development uses SQLite and a process-local generated secret unless BIH_SECRET_KEY is set (sessions may reset on restart). Production requires a strong persistent secret, explicit hosts, DEBUG=false, HTTPS and PostgreSQL. Configure a trusted HTTPS reverse proxy or terminate TLS at the application; only configure Django's proxy SSL header if the proxy strips untrusted forwarded headers. Serve collected static assets at /static/ and do not serve uploads or databases publicly.

For a production deployment, run migrations, collectstatic and check --deploy with the real environment; use a dedicated non-superuser database role, verify backups, and validate TLS and access controls. Production hosting is not provisioned by this change. PostgreSQL CI uses a disposable local service.

## Quality checks
```bash
python project/manage.py check --fail-level WARNING
python project/manage.py makemigrations --check --dry-run
python project/manage.py test users dashboard learning grading
```
GitHub Actions runs checks and tests against SQLite and PostgreSQL on pull requests and main pushes. Dependencies have bounded version ranges, not a hash-pinned lockfile.

## Architecture
- project/project: Django configuration, URL routing, WSGI/ASGI.
- project/users: registration, approval status, authentication and access guards.
- project/dashboard: participant and staff entry points.
- project/learning: future pathways and tasks.
- project/grading: future competence assessments.

## Data and security
The previously tracked SQLite database and hardcoded development secret are removed from the current tree, not Git history. Treat that secret as compromised; rotate it anywhere it was used. Determine privately whether historical database commits contain personal data; if so, restrict exposure and coordinate history remediation and incident response. Back up any local database outside Git before switching branches; existing deployments must migrate their own database and are not automatically transferred to PostgreSQL. The status migration normalizes known historical labels and does not restore old labels on rollback. Do not commit secrets, participant data or database dumps.

See docs/engineering.md for development conventions and limitations.

## Phase 2 — identity and access
See docs/authentication.md for role boundaries, account approval, recovery, rate limits and operational setup.

## Hosted account creation
See [dedicated account hosting](docs/account-hosting.md) for persistent PostgreSQL, migration, administrator bootstrap and verification. The separate read-only inspection project is not an account host.
