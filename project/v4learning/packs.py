"""Private pack ingestion, never expose the payload in public routes or static assets."""
import hashlib
import json
import re

from django.core.exceptions import ValidationError
from learning.python_assessment import validate_cases
from learning.public_learning import catalogue

ID = re.compile(r"[a-z0-9-]{1,100}")


def validate_pack(data):
    if not isinstance(data, dict) or set(data) != {"source","teaching_blob","questions","laboratories"}:
        raise ValidationError("Invalid practice pack schema.")
    if data["teaching_blob"] != catalogue()["blob_sha"]:
        raise ValidationError("Practice pack must match pinned teaching revision.")
    if not isinstance(data["source"], str) or not 1 <= len(data["source"]) <= 200:
        raise ValidationError("Invalid source.")
    known = {row["id"] for row in catalogue()["lessons"]}
    ids = set()
    def fields(row, required, optional=()):
        if not isinstance(row, dict) or not set(required) <= set(row) <= set(required)|set(optional):
            raise ValidationError("Invalid entry fields.")
        ident = row["id"]
        if not isinstance(ident,str) or not ID.fullmatch(ident) or ident in ids or row["lesson"] not in known:
            raise ValidationError("Invalid or duplicate entry ID or lesson.")
        ids.add(ident)
    def string(x, maxlen):
        if not isinstance(x,str) or not 1 <= len(x.strip()) <= maxlen:
            raise ValidationError("Missing or overlong text.")
    if not isinstance(data["questions"],list) or not 1 <= len(data["questions"]) <= 1000:
        raise ValidationError("Invalid question count.")
    for row in data["questions"]:
        fields(row, ["id","lesson","prompt","kind","explanation"], ["answer"])
        string(row["prompt"],2000);string(row["explanation"],4000)
        if row["kind"] not in {"exact","self-review"}:
            raise ValidationError("Unsupported question type.")
        if row["kind"] == "exact":
            string(row.get("answer"),2000)
        elif "answer" in row:
            raise ValidationError("Self-review is not automatic grading.")
    if not isinstance(data["laboratories"],list) or not 1 <= len(data["laboratories"]) <= 100:
        raise ValidationError("Invalid laboratory count.")
    for row in data["laboratories"]:
        fields(row, ["id","lesson","title","task","starter","tests"])
        string(row["title"],200);string(row["task"],4000);string(row["starter"],16000)
        validate_cases(json.dumps(row["tests"]))
    normalized=json.dumps(data,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
    if len(normalized)>1_500_000:
        raise ValidationError("Pack exceeds size limit.")
    return hashlib.sha256(normalized).hexdigest()
