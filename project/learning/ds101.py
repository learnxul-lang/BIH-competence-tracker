"""DS101 public teaching only. No learner records or assessment answers."""
import json
from pathlib import Path
from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from .public_learning import enabled, indexable, origin
from .reader import render_lesson

SOURCE = Path(__file__).with_name("ds101_public.json")
TITLE = "DS101 — Data Science Foundations"

def lessons(module=1):
    source = SOURCE if module == 1 else SOURCE.with_name(f"ds101_module{module:02}_public.json")
    return json.loads(source.read_text(encoding="utf-8"))

def public_rows():
    return [row for module in range(1, 7) for row in lessons(module)]


@never_cache
@require_safe
def classroom(request, key=None):
    from users.learning_library import is_learning_host
    if not enabled() or not is_learning_host(request):
        raise Http404
    rows = public_rows()
    links = [{"key": r["key"], "title": r["number"] + " — " + r["title"],
              "url": reverse("public_learning:ds101_lesson", args=[r["key"]])} for r in rows]
    index = next((i for i, r in enumerate(rows) if r["key"] == key), None)
    if key is not None and index is None:
        raise Http404
    row = rows[index] if index is not None else None
    module = int(row["number"].split(".")[0]) if row else 1
    sections = []
    if row:
        for chunk in row["chunks"]:
            rendered = render_lesson(chunk["markdown"], {"path": "docs/ds101/DS101_V1.1_Module_01.md" if module == 1 else f"docs/ds101/DS101_V1.{module}_Module_{module:02}.md"}, "", {}, math_blocks=True)
            sections.append({"html": mark_safe(rendered["html"]), "simulation": chunk["simulation"], "demo": chunk.get("demo"), "algorithm": chunk.get("algorithm"), "application": chunk.get("application"), "linear": chunk.get("linear"), "calculus": chunk.get("calculus"), "probability": chunk.get("probability")})
    from .studio_library import episode_link
    public_index = indexable(request)
    from .discovery import metadata
    from .public_learning import published_lessons
    from .route_consolidation import canonical_paths
    from v4learning.analytics import tracking_context, track_view
    lesson_id = "ds101:" + (key or "overview")
    track_view(request, lesson_id)
    from .public_learning import flag
    from users.access import is_administrator, is_participant, learning_study_path
    response = render(request, "ds101_classroom.html", {
        **metadata(request.path, canonical_paths(published_lessons())),
        "guest_analytics": tracking_context(request), "guest_analytics_path": request.path,
        "guest_analytics_lesson": lesson_id,
        "guest_canonical": origin() + request.path if public_index else "",
        "studio_link": episode_link(request, "ds101", key),
        "gateway_results_link": flag("BIH_DS101_GATEWAY_RESULTS_ENABLED") and is_participant(request.user) and learning_study_path(request.user) == "DS",
        "gateway_moderation_link": flag("BIH_DS101_GATEWAY_RESULTS_ENABLED") and is_administrator(request.user),
        "title": row["title"] if row else TITLE,
        "course_title": TITLE, "key": key, "links": links, "sections": sections,
        "public_classroom_v13": True, "guest_course": True,
        "module_label": {1:"Module 01 — Scientific Problem Framing",2:"Module 02 — SQL for Data Science",3:"Module 03 — Data Structures & Algorithms",4:"Module 04 — Applied Linear Algebra",5:"Module 05 — Applied Calculus & Optimisation",6:"Module 06 — Applied Probability"}[module],
        "module": module, "module1_links": links[:5], "module2_links": links[5:11], "module3_links":links[11:17], "module4_links":links[17:24], "module5_links":links[24:31], "module6_links":links[31:],
        "previous": links[index-1] if index is not None and index > 0 else None,
        "following": links[index+1] if index is not None and index+1 < len(links) else (links[0] if row is None else None),
    })
    if not public_index:
        response["X-Robots-Tag"] = "noindex, nofollow"
    response["Content-Security-Policy"] = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
    return response
