"""Read-only course introduction, separate from the existing guest classroom."""
from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from learning.guest_foundations import navigation
from learning.public_learning import enabled
from .learning_library import COURSES, is_learning_host

# Presentation summaries only: module identities and links come from the shared
# course outline, never from this explanatory copy.
OUTCOMES = (
    "Recognise data types, sources, structures and observations.",
    "Write Python programs and work with collections and control flow.",
    "Use arrays and numerical operations to solve data problems.",
    "Manipulate, select, group and summarise tabular data.",
    "Clean, validate and combine datasets.",
    "Choose visualisations and interpret patterns in data.",
    "Build reliable, reproducible data workflows.",
    "Query relational databases using SQL.",
    "Apply statistical reasoning and interpret results.",
    "Explore pipelines, infrastructure and reliable data systems.",
    "Communicate analytical findings through business intelligence.",
    "Consolidate professional data competencies and project preparation.",
)

@never_cache
@require_safe
def overview(request):
    if not is_learning_host(request) or not enabled():
        raise Http404
    course = COURSES[0]
    modules = []
    capstone = None
    first = None
    for module in navigation():
        # Only expose the already-public teaching routes in the canonical
        # navigation projection. No private assessment URLs or grade state.
        items = [
            {"title": row["title"], "url": row.get("url"),
             "status": "Free teaching" if row.get("url") else
                       ("Not currently available" if row.get("teaching") else "Member assessment")}
            for row in module["units"] if row.get("key") != "source-overview"
        ]
        if module["capstone"]:
            capstone = module["title"]
            continue
        entry = next((row["url"] for row in items if row["url"]), None)
        if not first and entry:
            first = entry
        modules.append({"number": module["number"], "title": module["display_title"],
                        "outcome": OUTCOMES[int(module["number"])], "items": items,
                        "entry": entry, "available_count": sum(bool(row["url"]) for row in items)})
    response = render(request, "course_pathway.html", {
        "course": course, "modules": modules, "capstone": capstone,
        "first": first, "module_count": len(modules),
        "classroom_url": reverse("public_learning:guest_home"),
    })
    response["X-Robots-Tag"] = "noindex, follow"
    return response
