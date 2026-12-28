"""BDE101 public teaching and curriculum; no enrolment, learner records or grading."""
import json
from functools import lru_cache
from pathlib import Path

from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .public_learning import enabled


@lru_cache(maxsize=1)
def curriculum():
    return json.loads(Path(__file__).with_name("bde101_curriculum.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def teaching():
    data = json.loads(Path(__file__).with_name("bde101_module00.json").read_text(encoding="utf-8"))
    published = curriculum()["modules"][0]["lessons"]
    rows = data["lessons"]
    if (data["course"] != "BDE101" or data["module"] != "00"
            or [(row["id"], row["title"]) for row in rows] != [(row["id"], row["title"]) for row in published]
            or len({row["slug"] for row in rows}) != len(rows)
            or data["minutes"] != 720 or sum(row["minutes"] for row in rows) != 720):
        raise ValueError("BDE101 teaching release does not match the curriculum")
    if any(len(row["questions"]) != 4 or not row["simulation"]["scenarios"]
           or any(q["answer"] not in range(len(q["options"])) for q in row["questions"])
           for row in rows):
        raise ValueError("Incomplete BDE101 teaching release")
    return data


def check_host(request):
    from users.learning_library import is_learning_host
    if not enabled() or not is_learning_host(request):
        raise Http404


def route(row):
    return reverse("public_learning:bde101_lesson", args=[row["slug"]])


def preview_response(request, template, context):
    response = render(request, template, context)
    # Keep the existing BDE101 indexing policy until a separate indexing decision.
    response["X-Robots-Tag"] = "noindex, follow"
    return response


@never_cache
@require_safe
def overview(request):
    check_host(request)
    data = curriculum()
    release = teaching()
    available = {row["id"]: route(row) for row in release["lessons"]}
    modules = [{**module, "lessons": [{**row, "url": available.get(row["id"])}
                                     for row in module["lessons"]]} for module in data["modules"]]
    return preview_response(request, "bde101_overview.html", {
        "course": data, "modules": modules, "release": release,
        "published_count": len(available),
        "first_lesson": route(release["lessons"][0]),
        "lesson_count": sum(len(module["lessons"]) for module in data["modules"]),
        "learning_hours": sum(module["hours"] for module in data["modules"]),
        "project_count": len(data["modules"]),
    })


@never_cache
@require_safe
def lesson(request, key):
    check_host(request)
    release = teaching()
    rows = release["lessons"]
    index = next((i for i, row in enumerate(rows) if row["slug"] == key), None)
    if index is None:
        raise Http404
    row = rows[index]
    questions = [{**q, "correct": q["options"][q["answer"]]} for q in row["questions"]]
    return preview_response(request, "bde101_lesson.html", {
        "course": curriculum(), "release": release, "row": row, "questions": questions,
        "outline": [{**item, "url": route(item)} for item in rows],
        "previous": route(rows[index - 1]) if index > 0 else "",
        "following": route(rows[index + 1]) if index + 1 < len(rows) else "",
    })
