"""DS201 public teaching release. No protected assessment or progression writes."""
import json
from pathlib import Path

from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .public_learning import enabled, flag
from .ds201_lab_access import FLAG, pilot_cohort_contains
from .reader import render_lesson

TEACHING_VERSION = "1.8"
SOURCE = Path(__file__).with_name("ds201_public.json")
MODULE_SOURCES = {0: SOURCE, 1: SOURCE.with_name("ds201_module01_public.json"),
                  2: SOURCE.with_name("ds201_module02_public.json"),
                  3: SOURCE.with_name("ds201_module03_public.json"),
                  4: SOURCE.with_name("ds201_module04_public.json"),
                  5: SOURCE.with_name("ds201_module05_public.json"),
                  6: SOURCE.with_name("ds201_module06_public.json"),
                  7: SOURCE.with_name("ds201_module07_public.json")}
DOCUMENTS = {0: "docs/ds201/DS201_V1.0_Module_00.md",
             1: "docs/ds201/DS201_V1.1_Module_01.md",
             2: "docs/ds201/DS201_V1.2_Module_02.md",
             3: "docs/ds201/DS201_V1.3_Module_03.md",
             4: "docs/ds201/DS201_V1.4_Module_04.md",
             5: "docs/ds201/DS201_V1.5_Module_05.md",
             6: "docs/ds201/DS201_V1.6_Module_06.md",
             7: "docs/ds201/DS201_V1.7_Module_07.md"}


def curriculum(module=0):
    return json.loads(MODULE_SOURCES[module].read_text(encoding="utf-8"))


def course_modules():
    modules = []
    for number in MODULE_SOURCES:
        data = curriculum(number)
        links = [{"key": row["key"], "title": row["number"] + " — " + row["title"],
                  "url": reverse("public_learning:ds201_lesson", args=[row["key"]])}
                 for row in data["lessons"]]
        modules.append({"number": number, "identifier": f"{number:02}",
                        "practice_id": "practice" if number == 0 else f"practice-{number:02}",
                        "data": data, "links": links})
    return modules


@never_cache
@require_safe
def classroom(request, key=None):
    from users.learning_library import is_learning_host
    if not enabled() or not is_learning_host(request):
        raise Http404
    modules = course_modules()
    rows = [(module, row) for module in modules for row in module["data"]["lessons"]]
    links = [link for module in modules for link in module["links"]]
    index = next((i for i, (_, r) in enumerate(rows) if r["key"] == key), None)
    if key is not None and index is None:
        raise Http404
    module, row = rows[index] if index is not None else (modules[0], None)
    data = module["data"]
    def teaching_html(markdown):
        return mark_safe(render_lesson(markdown,
            {"path": DOCUMENTS[module["number"]]}, "", {}, math_blocks=True)["html"])

    html = teaching_html(row["markdown"]) if row else ""
    practice = row["academic_practice"] if row else None
    response = render(request, "ds201_classroom.html", {
        "title": row["title"] if row else data["course"],
        "course_title": data["course"],
        "module_label": data["module"] if row else "Modules 00–07 — Public teaching release",
        "key": key, "links": links, "lesson_html": html, "curriculum": data, "modules": modules,
        "teaching_version": TEACHING_VERSION,
        "practice_html": teaching_html(practice["question"]) if practice else "",
        "practice_solution_html": teaching_html(practice["solution"]) if practice else "",
        "public_classroom_v13": True, "guest_course": True,
        "module00_labs_enabled": flag(FLAG) and pilot_cohort_contains(request.user),
        "previous": links[index-1] if index is not None and index > 0 else None,
        "following": links[index+1] if index is not None and index+1 < len(links) else
                     (links[0] if row is None else None),
        "population": [42,48,50,55,60,65,68,72,75,81,87,97],
        "outage_values": [("A",4),("B",6),("C",2),("D",8),("E",5)],
        "delivery_values": [2,4,4,5,5,6,8,14],
    })
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
    return response
