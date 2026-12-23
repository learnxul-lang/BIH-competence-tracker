"""Read-only preflight. No student data, migrations or configuration changes."""
from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


class Command(BaseCommand):
    help = "Verify learning migrations and gateway tables before activating a pilot."

    def handle(self, *args, **options):
        executor = MigrationExecutor(connection)
        targets = executor.loader.graph.leaf_nodes("learning")
        if not targets or executor.migration_plan(targets):
            raise CommandError("Learning migrations incomplete. Keep the gateways disabled.")
        models = [model for model in apps.get_app_config("learning").get_models()
                  if model.__name__.startswith(("CDFGateway", "Gateway"))]
        if not models:
            raise CommandError("No gateway models found.")
        problems = []
        with connection.cursor() as cursor:
            tables = set(connection.introspection.table_names(cursor))
            for model in models:
                table = model._meta.db_table
                if table not in tables:
                    problems.append(table)
                    continue
                actual = {c.name for c in connection.introspection.get_table_description(cursor, table)}
                problems.extend(f"{table}.{f.column}" for f in model._meta.local_concrete_fields
                                if f.column not in actual)
        if problems:
            raise CommandError("Missing gateway schema: " + ", ".join(problems))
        self.stdout.write(f"Learning migrations current. Verified {len(models)} gateway tables and columns.")
