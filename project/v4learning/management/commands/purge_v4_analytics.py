from django.core.management.base import BaseCommand
from django.utils import timezone
from v4learning.models import AcquisitionFlow

class Command(BaseCommand):
    help = "Delete expired opt-in V4 attribution flows and their events (not participant records)."
    def handle(self,*args,**kwargs):
        count,_=AcquisitionFlow.objects.filter(expires_at__lte=timezone.now()).delete()
        self.stdout.write(f"Deleted {count} expired analytics rows.")
