"""Anonymous, read-only Common Data Foundations teaching.

Never calls the learner snapshot, private V2.2 pack, assessment bank or studio.
The existing public publication approval remains authoritative for core notes.
"""
from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from . import public_learning
from .course_contents import MODULES
from .df_professional import KEYS, TITLES, render_notes, sections
from .sql_mastery import lessons
from .curriculum_v5 import depth_note


def page(request, **context):
    response = render(request, "guest_foundations.html", context)
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self'; object-src 'none'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none'"
    )
    return response


@never_cache
@require_safe
def home(request):
    groups = {}
    if public_learning.enabled():
        for item in public_learning.published_lessons():
            groups.setdefault(item["module_title"], []).append({
                "title": item["title"], "url": public_learning.lesson_url(item)
            })
    professional = []
    for number, (title, keys) in enumerate(MODULES):
        if keys:
            professional.append({"title": f"Module {number:02} — {title}", "items": [
                {"title": TITLES[KEYS.index(key)], "url": reverse("public_learning:guest_professional", args=[key])}
                for key in keys]})
    return page(request, title="Common Data Foundations", groups=[
        {"title": title, "items": items} for title, items in groups.items()
    ], professional=professional)


@never_cache
@require_safe
def professional(request, key):
    if key not in KEYS:
        raise Http404
    # The original member-only assessment and laboratory URLs are unchanged.
    # Exclude the embedded formative assessment widget in guest teaching.
    def teaching(filename):
        source = sections(filename)[key].replace("[[visual:quiz]]", "")
        return render_notes(source)
    return page(request, title=TITLES[KEYS.index(key)], key=key,
                original=teaching("df_original.md"),
                extension=teaching("df_visual_extension.md"),
                depth=depth_note(key),
                sql_links=[{"title": row["number"] + " — " + row["title"],
                            "url": reverse("public_learning:guest_sql", args=[row["id"]])}
                           for row in lessons()] if key == "df001" else [])


@never_cache
@require_safe
def sql(request, key):
    item = next((row for row in lessons() if row["id"] == key), None)
    if item is None:
        raise Http404
    # Explicit teaching-only fields; never pass the question bank or answers.
    return page(request, title=item["number"] + " — " + item["title"],
                sql_notes=render_notes(item["notes"]), depth=depth_note(key),
                visuals=item["visuals"], sql_page=True)
