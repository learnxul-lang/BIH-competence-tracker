import json
from django.core.management.base import BaseCommand
from learning.public_learning import catalogue, published_lessons
from learning.ds101 import lessons
from learning.studio_pipeline import inventory, draft

class Command(BaseCommand):
    help = "Export local draft episode inventory from public teaching sources; no network."

    def add_arguments(self, parser):
        parser.add_argument("--all-drafts", action="store_true", help="Include pinned but unapproved public-teaching drafts for offline editorial review.")

    def handle(self, *args, **options):
        rows = catalogue()["lessons"] if options["all_drafts"] else published_lessons()
        sources = inventory(rows, [lessons(i) for i in range(1,7)])
        self.stdout.write(json.dumps([draft(s) for s in sources], ensure_ascii=False))
