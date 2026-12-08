"""Explicit maintainer refresh of the public source index, not a runtime dependency."""
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen
from django.core.management.base import BaseCommand, CommandError
from learning.catalog import REPOSITORY, valid_path

API = "https://api.github.com/repos/" + REPOSITORY
MAX_RESPONSE = 2_000_000


def get_json(path):
    request = Request(API + path, headers={"Accept": "application/vnd.github+json", "User-Agent": "BIH-Competence-Tracker"})
    with urlopen(request, timeout=15) as response:
        payload = response.read(MAX_RESPONSE + 1)
    if len(payload) > MAX_RESPONSE:
        raise ValueError("Catalog response too large")
    return json.loads(payload)


class Command(BaseCommand):
    help = "Refresh the versioned BIH resource catalog; review the diff before committing."

    def handle(self, *args, **options):
        try:
            revision = get_json("/git/ref/heads/main")["object"]["sha"]
            if not re.fullmatch(r"[0-9a-f]{40}", revision):
                raise ValueError("Invalid source revision")
            tree = get_json(f"/git/trees/{revision}?recursive=1")
            if tree.get("truncated"):
                raise ValueError("Incomplete source tree")
            entries = [{"path": row["path"], "size": row["size"], "sha": row["sha"]} for row in tree["tree"]
                       if row["type"] == "blob" and valid_path(row["path"])]
            if not entries or len({row["path"] for row in entries}) != len(entries):
                raise ValueError("Empty or duplicate catalog")
            if any(not isinstance(row["size"], int) or row["size"] < 0 or not re.fullmatch(r"[0-9a-f]{40}", row["sha"]) for row in entries):
                raise ValueError("Invalid file metadata")
            target = Path(__file__).resolve().parents[2] / "catalog.json"
            temporary = target.with_suffix(".tmp")
            temporary.write_text(json.dumps({"repository": REPOSITORY, "revision": revision, "entries": entries},
                                            ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            temporary.replace(target)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise CommandError("Unable to refresh source catalog; existing index preserved.") from None
        self.stdout.write(self.style.SUCCESS(f"Indexed {len(entries)} Markdown documents at {revision[:12]}. Review and commit the catalog diff."))
