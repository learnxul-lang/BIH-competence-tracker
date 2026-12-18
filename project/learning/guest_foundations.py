"""Public read-only projection of the same CDF classroom and lesson templates.

Never call snapshot, private_pack, protected runtime, grading or submission views.
Only allowlisted teaching context enters the shared templates.
"""
from django.http import Http404
from django.shortcuts import render, redirect
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from . import public_learning
from .course_contents import course_contents, adjacent_lessons
from .df_professional import KEYS, TITLES, render_notes, sections
from .sql_mastery import lessons
from .curriculum_v5 import depth_note
from .foundation_expanded import (UNIT_LESSONS, INTRO_KEYS, PREPARATORY_KEYS,
    PROJECT_KEY, SETUP_KEY, preparatory_links, topic_owner, expanded_notes, assessed_notes)
from .foundation_v3 import curriculum
from .foundation_teaching import companion_videos


def page(request, template, **context):
    from users.learning_library import is_learning_host
    response = render(request, template, {"guest_course": True,
        "public_classroom_v13": is_learning_host(request), **context})
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' https://i.ytimg.com; frame-src https://www.youtube-nocookie.com; "
        "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    )
    response["Referrer-Policy"] = "strict-origin"
    return response


def approved_ids():
    return {row["id"] for row in public_learning.published_lessons()} if public_learning.enabled() else set()


def guest_lab_allowed(key, approved):
    ids = UNIT_LESSONS.get(key, ())
    return bool(ids and all(topic in approved for topic in ids))


def navigation(current=None):
    approved = approved_ids()
    data = curriculum()
    modules = []
    for phase, title in enumerate(data["phases"], 1):
        rows = [{"key": "lab-" + lab["id"], "title": lab["title"], "teaching": True,
                 "status": "Learning notes", "url": reverse("public_learning:guest_unit", args=["lab-" + lab["id"]])
                 if guest_lab_allowed("lab-" + lab["id"], approved) else None}
                for lab in data["labs"] if lab["phase"] == phase]
        rows.append({"key": "phase-" + str(phase), "title": data["phase_assessments"][phase-1]["title"],
                     "status": "Sign in required", "url": None})
        modules.append({"number": phase, "title": title, "units": rows, "done": 0, "total": 0})
    modules.append({"number": 7, "units": [{"key": "capstone", "title": data["capstone"]["title"],
                     "status": "Sign in required", "url": None}], "done": 0, "total": 0})
    introductory = [{**row, "url": reverse("public_learning:guest_topic", args=[row["key"]])}
                    for row in preparatory_links(("source-overview", *INTRO_KEYS), member=False)]
    return course_contents(modules, introductory, current, guest=True)


def navigation_context(key):
    modules = navigation(key)
    previous, following = adjacent_lessons(modules, key)
    return {"unified_course_contents": modules,
            "current_module": next(m for m in modules if any(r["key"] == key for r in m["units"])),
            "previous": previous if previous and previous.get("url") else None,
            "following": following if following and following.get("url") else None,
            "following_locked": following if following and not following.get("url") else None}


def teaching_topic(key):
    return next((n for n in expanded_notes(topic_owner(key), member=False) if n["id"] == key), None)


@never_cache
@require_safe
def home(request):
    # The old individual published URLs remain available as a secondary index.
    rows = public_learning.published_lessons() if public_learning.enabled() else []
    groups = {}
    for row in rows:
        groups.setdefault(row["module_title"], []).append({"title": row["title"], "url": public_learning.lesson_url(row)})
    note = teaching_topic("source-overview")
    modules = navigation("source-overview")
    first = next((r for m in modules for r in m["units"] if r.get("url") and r["key"] != "source-overview"), None)
    return page(request, "foundation_topic.html", title="Common Data Foundations", key="source-overview",
                module_label="Course overview", standalone_topic=True, guest_home=True,
                expanded_notes=[note] if note else [], v22_source_active=bool(note and note.get("source")),
                unified_course_contents=modules, following=first,
                guest_groups=[{"title": title, "items": items} for title, items in groups.items()])


@never_cache
@require_safe
def topic(request, key):
    if key not in (*PREPARATORY_KEYS, PROJECT_KEY) or not preparatory_links((key,), member=False):
        raise Http404
    note = teaching_topic(key)
    if note is None:
        raise Http404
    depth = depth_note(key)
    return page(request, "foundation_topic.html", key=key, title=note["title"], standalone_topic=True,
                module_label=("Module 11 — Professional Data+ Preparation" if key == PROJECT_KEY else
                              "Module 01 — Python Programming" if key == SETUP_KEY else "Module 00 — Introduction to Data"),
                expanded_notes=[note] + ([depth] if depth else []),
                v22_source_active=bool(note.get("source")), **navigation_context(key))


@never_cache
@require_safe
def unit(request, key):
    if not guest_lab_allowed(key, approved_ids()):
        raise Http404
    # Only title and identifiers, never the raw curriculum lab/assessment contract.
    row = next((r for r in curriculum()["labs"] if "lab-" + r["id"] == key), None)
    if row is None:
        raise Http404
    stage = request.GET.get("stage", "learn")
    if stage != "learn":
        if stage not in {"demo", "practice", "lab", "results"}:
            raise Http404
        from urllib.parse import urlencode
        return redirect(reverse("users:login") + "?" + urlencode({
            "next": reverse("learning:foundation_v3", args=[key]) + "?stage=" + stage}))
    notes = assessed_notes(key, member=False)
    dictionary_depth = next((n for n in notes if n["id"] == "depth-lab-06"), None) if key == "lab-06" else None
    if dictionary_depth:
        notes = [n for n in notes if n["id"] != "depth-lab-06"]
    if not notes and key != "lab-06":
        raise Http404
    return page(request, "foundation_v3_workspace.html", stage="learn",
                unit={"key": key, "id": row["id"], "title": row["title"], "phase": row["phase"], "kind": "lab"},
                expanded_notes=notes, dictionary_depth=dictionary_depth,
                videos=companion_videos({**row, "kind": "lab"}),
                v22_source_active=any(n.get("source") for n in notes),
                tabs=[{"name": name, "allowed": name == "learn"} for name in ("learn", "demo", "practice", "lab", "results")],
                **navigation_context(key))


def sql_links():
    return [{"key": row["id"], "title": row["number"] + " — " + row["title"],
             "url": reverse("public_learning:guest_sql", args=[row["id"]])} for row in lessons()]


@never_cache
@require_safe
def professional(request, key):
    if key not in KEYS:
        raise Http404
    def teaching(filename):
        source = sections(filename)[key]
        for visual in ("quiz", "stats-assessment"):
            source = source.replace("[[visual:" + visual + "]]", "")
        return render_notes(source)
    return page(request, "df_professional.html", title=key.upper() + " — " + TITLES[KEYS.index(key)], key=key,
                original=teaching("df_original.md"), extension=teaching("df_visual_extension.md"),
                v5_depth=depth_note(key), sql_navigation=sql_links() if key == "df001" else [],
                **navigation_context(key))


@never_cache
@require_safe
def sql(request, key):
    item = next((row for row in lessons() if row["id"] == key), None)
    if item is None:
        raise Http404
    links = sql_links()
    index = next(i for i, row in enumerate(links) if row["key"] == key)
    return page(request, "sql_mastery.html", title=item["title"],
                lesson={name: item[name] for name in ("id", "number", "title", "visuals")},
                notes=render_notes(item["notes"]), v5_depth=depth_note(key), sql_navigation=links,
                unified_course_contents=navigation("df001"), key="df001",
                previous=links[index-1] if index else None,
                following=links[index+1] if index+1 < len(links) else None)
