"""DS201 V1.0 public teaching preview. No protected assessment or progression writes."""
import json
from pathlib import Path

from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .public_learning import enabled
from .reader import render_lesson

SOURCE = Path(__file__).with_name("ds201_public.json")


def curriculum():
    return json.loads(SOURCE.read_text(encoding="utf-8"))


@never_cache
@require_safe
def classroom(request, key=None):
    from users.learning_library import is_learning_host
    if not enabled() or not is_learning_host(request):
        raise Http404
    data = curriculum()
    rows = data["lessons"]
    links = [{"key": row["key"], "title": row["number"] + " — " + row["title"],
              "url": reverse("public_learning:ds201_lesson", args=[row["key"]])}
             for row in rows]
    index = next((i for i, row in enumerate(rows) if row["key"] == key), None)
    if key is not None and index is None:
        raise Http404
    row = rows[index] if index is not None else None
    html = (mark_safe(render_lesson(row["markdown"],
            {"path": "docs/ds201/DS201_V1.0_Module_00.md"}, "", {}, math_blocks=True)["html"])
            if row else "")
    response = render(request, "ds201_classroom.html", {
        "title": row["title"] if row else data["course"],
        "course_title": data["course"], "module_label": data["module"],
        "key": key, "links": links, "lesson_html": html, "curriculum": data,
        "public_classroom_v13": True, "guest_course": True,
        "previous": links[index-1] if index is not None and index > 0 else None,
        "following": links[index+1] if index is not None and index+1 < len(links) else
                     (links[0] if row is None else None),
        "population": [42,48,50,55,60,65,68,72,75,81,87,97],
        "outage_values": [("A",4),("B",6),("C",2),("D",8),("E",5)],
    })
    # No indexing or official access claims before review/release.
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
    return response
