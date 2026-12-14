"""V4 alpha.1: isolated read-only public teaching surface, disabled by default."""
import hashlib
import json
import os
from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_safe

from .reader import render_lesson

ROOT = Path(__file__).with_name("public_content")
COURSE = "Common Python Data Foundations"


def enabled():
    return getattr(settings, "BIH_PUBLIC_LEARNING_ENABLED",
                   os.environ.get("BIH_PUBLIC_LEARNING_ENABLED") == "true") is True


def catalogue():
    data = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    return data


def published_lessons():
    # Pending material remains unavailable unless explicitly approved for protected staging.
    preview = getattr(settings, "BIH_PUBLIC_LEARNING_PREVIEW",
                      os.environ.get("BIH_PUBLIC_LEARNING_PREVIEW") == "true") is True
    # Preview mode itself is not an authentication control. It is only allowed in
    # development/test, never on a production-configured deployment.
    preview = preview and getattr(settings, "ENVIRONMENT", "production") in {"development", "test"}
    return [row for row in catalogue()["lessons"]
            if row["status"] == "approved" or (preview and row["status"] == "review_pending")]


def response(request, context, status=200):
    result = render(request, "public_learning/course.html",
                    {"course": COURSE, **context}, status=status)
    result["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self'; connect-src 'none'; object-src 'none'; "
        "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    )
    # Alpha.1 is never indexed, even when deliberately enabled for review.
    result["X-Robots-Tag"] = "noindex, nofollow"
    result["Cache-Control"] = "no-store"
    result["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return result


@require_safe
def course(request):
    if not enabled():
        raise Http404
    return response(request, {"title": COURSE, "lessons": published_lessons()})


@require_safe
def lesson(request, module, slug):
    if not enabled():
        raise Http404
    item = next((row for row in published_lessons()
                 if row["module"] == module and row["slug"] == slug), None)
    if item is None:
        raise Http404
    # The bundled file and manifest are build-time trusted assets, never user input.
    data = (ROOT / item["file"]).read_bytes()
    digest = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data,
                          usedforsecurity=False).hexdigest()
    if digest != item["blob_sha"]:
        return response(request, {"title": COURSE, "unavailable": True}, status=503)
    revision = catalogue()["source_revision"]
    # Do not attach private activity callbacks, personal state or assessor tests.
    rendered = render_lesson(data.decode("utf-8"),
                             {"path": item["source_path"], "source_revision": revision},
                             revision, {})
    return response(request, {"title": item["title"], "description": item["description"],
                              "lesson": item, "body": mark_safe(rendered["html"])})
