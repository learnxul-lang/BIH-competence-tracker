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

PUBLISHED_MODULES = ("00", "01", "02", "03", "04", "05", "06", "07", "08")


@lru_cache(maxsize=1)
def curriculum():
    return json.loads(Path(__file__).with_name("bde101_curriculum.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=len(PUBLISHED_MODULES))
def teaching(module="00"):
    if module not in PUBLISHED_MODULES:
        raise ValueError("Unpublished BDE101 module")
    data = json.loads(Path(__file__).with_name(f"bde101_module{module}.json").read_text(encoding="utf-8"))
    spec = next(item for item in curriculum()["modules"] if item["id"] == module)
    rows = data["lessons"]
    minutes = spec["hours"] * 60
    if (data["course"] != "BDE101" or data["module"] != module
            or [(r["id"], r["title"]) for r in rows] != [(r["id"], r["title"]) for r in spec["lessons"]]
            or len({r["slug"] for r in rows}) != len(rows)
            or data["minutes"] != minutes or sum(r["minutes"] for r in rows) != minutes):
        raise ValueError("BDE101 teaching release does not match curriculum")
    if any(len(r["questions"]) != 4 or len(r["simulation"]["scenarios"]) != 3
           or any(q["answer"] not in range(len(q["options"])) for q in r["questions"]) for r in rows):
        raise ValueError("Incomplete BDE101 teaching release")
    if module in ("02", "03", "04", "05", "06", "07", "08") and any(len(r.get("visuals", [])) != 3 for r in rows):
        raise ValueError("Incomplete BDE101 visual teaching material")
    return data


def published_rows():
    rows = [row for module in PUBLISHED_MODULES for row in teaching(module)["lessons"]]
    if len({r["slug"] for r in rows}) != len(rows):
        raise ValueError("Duplicate BDE101 slug")
    return rows


def project_anchor(module):
    return "bde-project" if module == "00" else f"bde-project-{module}"


def check_host(request):
    from users.learning_library import is_learning_host
    if not enabled() or not is_learning_host(request):
        raise Http404


def route(row):
    return reverse("public_learning:bde101_lesson", args=[row["slug"]])


def preview_response(request, template, context):
    response = render(request, template, context)
    response["X-Robots-Tag"] = "noindex, follow"
    return response


@never_cache
@require_safe
def overview(request):
    check_host(request)
    data = curriculum()
    releases = [teaching(module) for module in PUBLISHED_MODULES]
    available = {r["id"]: route(r) for r in published_rows()}
    modules = [{**module, "published": module["id"] in PUBLISHED_MODULES,
                "lessons": [{**r, "url": available.get(r["id"])}
                            for r in module["lessons"]]} for module in data["modules"]]
    projects = [{"module": pack["module"], "anchor": project_anchor(pack["module"]),
                 "project": pack["project"], "first_lesson": route(pack["lessons"][0])}
                for pack in releases]
    return preview_response(request, "bde101_overview.html", {
        "course": data, "modules": modules, "release": releases[-1], "projects": projects,
        "published_count": len(available),
        "lesson_count": sum(len(m["lessons"]) for m in data["modules"]),
        "learning_hours": sum(m["hours"] for m in data["modules"]),
        "project_count": len(data["modules"]),
    })


@never_cache
@require_safe
def lesson(request, key):
    check_host(request)
    if key not in {r["slug"] for r in published_rows()}:
        raise Http404
    for module in PUBLISHED_MODULES:
        release = teaching(module)
        rows = release["lessons"]
        index = next((i for i, r in enumerate(rows) if r["slug"] == key), None)
        if index is not None:
            break
    row = rows[index]
    questions = [{**q, "correct": q["options"][q["answer"]]} for q in row["questions"]]
    return preview_response(request, "bde101_lesson.html", {
        "course": curriculum(), "release": release, "row": row, "questions": questions,
        "level": next(m["level"] for m in curriculum()["modules"] if m["id"] == module),
        "outline": [{**item, "url": route(item)} for item in rows],
        "previous": route(rows[index - 1]) if index > 0 else "",
        "following": route(rows[index + 1]) if index + 1 < len(rows) else "",
        "project_url": reverse("public_learning:bde101_home") + "#" + project_anchor(module),
    })
