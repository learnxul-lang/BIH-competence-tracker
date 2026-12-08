from django.core.management.base import BaseCommand
from django.utils import timezone
from users.models import AuthThrottle


class Command(BaseCommand):
    help = "Delete expired authentication rate-limit counters."

    def handle(self, *args, **options):
        count, _ = AuthThrottle.objects.filter(expires_at__lte=timezone.now()).delete()
        self.stdout.write(f"Deleted {count} expired counters.")
