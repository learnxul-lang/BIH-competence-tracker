# Functional account hosting

The application uses Django authentication and database-backed sessions. Do not point it at another application's database or use ephemeral SQLite on Vercel. The inspection deployment remains read-only. Use a separate Vercel project with Django framework and root directory project.

## Provision and configure
1. Create a dedicated PostgreSQL resource (for example via Vercel Storage / Neon). Review the provider's plan and billing before accepting. Connect it only to the functional tracker project and only the environment you intend to use. Use a dedicated database role and least privilege; for Supabase, keep Django data in an unexposed schema with no Data API access.
2. Configure server-only environment variables on the functional project: BIH_ENV=production, BIH_DEBUG=false, BIH_DB_ENGINE=postgresql, BIH_SECRET_KEY (a new random persistent secret of at least 50 characters), BIH_ALLOWED_HOSTS (the exact tracker hostname), DJANGO_SETTINGS_MODULE=project.settings. Do not reuse the old committed key.
3. Set DATABASE_URL (pooled TLS connection) and DATABASE_URL_UNPOOLED (direct TLS connection for migrations), or use the existing separate BIH_DB_* variables. Vercel injects the managed provider variables if connected. Do not place connection strings in Git or client code. Enable SMTP recovery only when configured. Keep Vercel protection until smoke tests are complete.
4. From a trusted environment with the production variables securely supplied, run python project/manage.py check --deploy --fail-level WARNING, then BIH_DB_USE_DIRECT=true python project/manage.py migrate --noinput (use the normal migration command for a non-pooled BIH_DB_* connection). Never run migrations inside incoming HTTP requests. Run migrations once on a reviewed release with database access. Inspect migration status before subsequent deploys.
5. Create the first administrator with python project/manage.py createsuperuser from the trusted environment. Enter the password interactively. Do not put admin passwords in scripts or source. Login and review pending registrations in the administrator workspace. Assign assessor roles only when needed.
6. Deploy the exact reviewed commit to the functional project. Verify home, registration and login, then create a synthetic test participant, approve it with the admin, verify login and participant dashboard, verify logout and account suspension, and check persistence across deployments. Remove test data through an authorized administrative procedure. Do not open to real participants until the review is complete.

## Operational notes
- Vercel HTTPS termination is trusted only when its runtime marker VERCEL=1 is present. Exact Vercel deployment hostnames are added from system variables.
- Database connections are short-lived on Vercel; server-side cursors are disabled to support transaction poolers. Migrations use a direct connection when provided.
- Existing database migrations and authentication tests remain the source of truth. No production database or credentials are created by this repository change.
- Do not expose Django signing keys, database passwords, user records, or reset links in logs, PRs, or chat.

The connected Neon integration uses ENVS_DATABASE_URL and ENVS_DATABASE_URL_UNPOOLED; the application accepts either these names or their unprefixed equivalents. For the initial controlled deployment only, the operator may use the bootstrap_hosted_accounts management command in a one-time build override. The command checks the target schema, applies migrations, and runs a rollback-only synthetic registration/approval/login test. Reset the build override immediately afterward. It never creates a permanent administrator; provision that account separately in a trusted environment.
