"""Read-only check for the reviewed migration and schema; safe to run on production."""
import json
from django.core.management.base import BaseCommand, CommandError
from learning.cdf_pilot_health import database_readiness

class Command(BaseCommand):
    help = "Report CDF gateway migration and table readiness without printing credentials or learner data."

    def handle(self, *args, **options):
        result=database_readiness()
        self.stdout.write(json.dumps(result, sort_keys=True))
        if not result["ready"]:
            raise CommandError("CDF migration or schema verification failed.")
