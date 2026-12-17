"""Versioned, optional professional laboratories using the existing isolated Python runtime."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from users.access import learning_access
from v4learning.models import PracticePack, LabDraft
from .foundation_views import scoped
from .python_views import studio_response
from .python_assessment import validate_cases
from .df_professional import KEYS, TITLES

SOURCE = "BIH professional formative laboratories"
FILE = Path(__file__).with_name("professional_content") / "formative_labs.json"


@lru_cache(maxsize=1)
def catalogue():
    raw = FILE.read_bytes()
    revision = hashlib.sha256(raw).hexdigest()
    labs = json.loads(raw)
    assert len(labs) == len({row["id"] for row in labs}) == 42
    for row in labs:
        assert row["competency"] in KEYS
        validate_cases(json.dumps(row["tests"]))
    return revision, labs


def lab_url(key, lab_id=None):
    if lab_id:
        return reverse("learning:df_laboratory", args=[key, lab_id])
    return reverse("learning:df_laboratories", args=[key])


@learning_access
@never_cache
@require_http_methods(["GET", "POST"])
def laboratories(request, key, lab_id=None):
    scoped(request)
    if key not in KEYS:
        raise Http404
    revision, all_labs = catalogue()
    labs = [row for row in all_labs if row["competency"] == key]
    selected = next((row for row in labs if row["id"] == lab_id), None)
    if lab_id and selected is None:
        raise Http404
    pack = PracticePack.objects.filter(revision=revision, source=SOURCE, approved=True).first()
    if request.method == "POST":
        if selected is None or request.POST.get("revision") != revision:
            return HttpResponseBadRequest("Unknown laboratory or obsolete revision. Reload.")
        action = request.POST.get("action")
        code = request.POST.get("code", "")
        reflection = request.POST.get("reflection", "")
        # Reflections are optional self-review, not independently assessed evidence.
        if action not in {"save", "complete"} or len(code) > 14000 or len(reflection) > 1500:
            return HttpResponseBadRequest("Invalid laboratory action or length.")
        if action == "complete" and (not code.strip() or not reflection.strip()):
            return HttpResponseBadRequest("Include your code and reflection to self-complete.")
        from django.db import transaction
        # Use the content-addressed pack only for this catalogue, never the active V4 pack.
        with transaction.atomic():
            pack, _ = PracticePack.objects.get_or_create(revision=revision, defaults={
                "source": SOURCE, "content": {"laboratories": all_labs}, "approved": True})
            if pack.source != SOURCE or not pack.approved:
                return HttpResponseBadRequest("Laboratory pack unavailable.")
            # Keep reflection separate from executable code by a versioned JSON envelope.
            # This pack is not consumed by the generic V4 practice reader.
            saved = json.dumps({"code": code, "reflection": reflection}, ensure_ascii=False)
            if len(saved) > 16000:
                return HttpResponseBadRequest("Saved work exceeds the storage limit.")
            LabDraft.objects.update_or_create(pack=pack, user=request.user, laboratory=lab_id,
                defaults={"code": saved, "completed": action == "complete"})
        return redirect(lab_url(key, lab_id))
    drafts = {row.laboratory: row for row in LabDraft.objects.filter(pack=pack, user=request.user)} if pack else {}
    draft = drafts.get(lab_id)
    saved = json.loads(draft.code) if draft else {}
    rows = [{**row, "url": lab_url(key, row["id"]),
             "status": ("Self-complete" if drafts[row["id"]].completed else "Draft saved")
             if row["id"] in drafts else "Not started"} for row in labs]
    from .sql_mastery import lab_links, LEGACY_PRACTICE
    sql_links = lab_links(request.user) if key == "df001" else []
    done = sum(row["status"] == "Self-complete" for row in rows) + sum(row["status"] == "Self-complete" for row in sql_links)
    from .curriculum_v5 import professional_lab_review, executable_professional_contracts
    response = studio_response(request, "df_laboratories.html", {
        "v5_proposed_lab": professional_lab_review(lab_id) if request.user.is_superuser and selected else None,
        "v5_executable_lab": executable_professional_contracts().get(lab_id) if request.user.is_superuser and selected and request.GET.get("v5_preview") == "1" else None,
        "title": TITLES[KEYS.index(key)], "key": key, "labs": rows, "lab": selected,
        "sql_lab_links": sql_links,
        "total_labs": len(rows) + len(sql_links),
        "additional_tasks": LEGACY_PRACTICE.get(lab_id, []),
        "revision": revision, "draft": draft, "code": saved.get("code", selected["starter"] if selected else ""),
        "reflection": saved.get("reflection", ""),
        "done": done,
        "cases": selected["tests"] if selected else [], "studio_id": "df-lab-studio",
        "studio_cases_id": "df-lab-cases", "python_target": "df-lab-code",
        "plot_enabled": True,
    })
    response["Content-Security-Policy"] = response["Content-Security-Policy"].replace(
        "img-src 'self';", "img-src 'self' blob:;")
    return response
