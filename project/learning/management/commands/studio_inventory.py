import json
from django.core.management.base import BaseCommand
from learning.public_learning import catalogue, published_lessons
from learning.ds101 import lessons
from learning.studio_pipeline import inventory, draft
from learning.studio_library import build_episode

class Command(BaseCommand):
    help = "Export local draft episode inventory from public teaching sources; no network."

    def add_arguments(self, parser):
        parser.add_argument("--all-drafts", action="store_true", help="Include pinned but unapproved public-teaching drafts for offline editorial review.")

        parser.add_argument("--episodes", action="store_true", help="Export authored episode drafts and mock timing, without audio.")

    def handle(self, *args, **options):
        rows = catalogue()["lessons"] if options["all_drafts"] else published_lessons()
        sources = inventory(rows, [lessons(i) for i in range(1,7)])
        episodes = [build_episode(s) if options["episodes"] else draft(s) for s in sources]
        if any(e is None for e in episodes):
            from django.core.management.base import CommandError
            raise CommandError("Missing episode content for a curriculum source.")
        self.stdout.write(json.dumps(episodes, ensure_ascii=False))
