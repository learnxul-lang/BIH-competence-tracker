import json
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError
from v4learning.models import PracticePack
from v4learning.packs import validate_pack


class Command(BaseCommand):
    help = "Validate and import a private versioned V4 practice pack. Review first; never commit it to public Git."

    def add_arguments(self, parser):
        parser.add_argument("file")
        parser.add_argument("--approve",action="store_true",help="Explicit operator attestation of content/rights review")
        parser.add_argument("--validate-only",action="store_true")

    def handle(self,*args,**options):
        try:
            path=Path(options["file"])
            if path.stat().st_size>1_500_000:
                raise ValueError("Pack exceeds size limit.")
            data=json.loads(path.read_text(encoding="utf-8"))
            rev=validate_pack(data)
        except (ValueError,ValidationError,OSError,TypeError,KeyError) as exc:
            raise CommandError("Invalid private practice pack.") from exc
        if not options["validate_only"]:
            pack,_=PracticePack.objects.get_or_create(revision=rev,defaults={"source":data["source"],"content":data})
            if options["approve"] and not pack.approved:
                pack.approved=True
                pack.save(update_fields=["approved"])
        self.stdout.write(f"Revision {rev}; {len(data['questions'])} questions; {len(data['laboratories'])} laboratories.")
        self.stdout.write("Set BIH_V4_PRACTICE_REVISION to this revision after approval; no existing grades are changed.")
