"""BDE101 curriculum preview; no enrollment, learner records or grading."""
import json
from functools import lru_cache
from pathlib import Path

from django.http import Http404
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .public_learning import enabled


@lru_cache(maxsize=1)
def curriculum():
    return json.loads(Path(__file__).with_name("bde101_curriculum.json").read_text(encoding="utf-8"))


@never_cache
@require_safe
def overview(request):
    from users.learning_library import is_learning_host

    if not enabled() or not is_learning_host(request):
        raise Http404
    data = curriculum()
    response = render(request, "bde101_overview.html", {
        "course": data,
        "lesson_count": sum(len(module["lessons"]) for module in data["modules"]),
        "learning_hours": sum(module["hours"] for module in data["modules"]),
        "project_count": len(data["modules"]),
    })
    # Curriculum preview is deliberately not advertised as published lessons.
    response["X-Robots-Tag"] = "noindex, follow"
    return response
