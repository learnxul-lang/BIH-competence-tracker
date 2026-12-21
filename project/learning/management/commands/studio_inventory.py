import json
from django.core.management.base import BaseCommand
from learning.public_learning import published_lessons
from learning.ds101 import lessons
from learning.studio_pipeline import inventory, draft

class Command(BaseCommand):
    help = "Export local draft episode inventory from public teaching sources; no network."

    def handle(self, *args, **options):
        sources = inventory(published_lessons(), [lessons(i) for i in range(1,7)])
        self.stdout.write(json.dumps([draft(s) for s in sources], ensure_ascii=False))
