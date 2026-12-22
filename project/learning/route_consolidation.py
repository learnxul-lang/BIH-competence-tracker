"""Canonical learning routes. Reuse approved teaching and preserve all member gates."""
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.http import require_safe
from urllib.parse import urlsplit


def lesson_target(item, approved):
    from .foundation_expanded import PREPARATORY_KEYS, PROJECT_KEY, PRIMARY_TOPIC_OWNER
    from .guest_foundations import guest_lab_allowed
    key = item["id"]
    if key in (*PREPARATORY_KEYS, PROJECT_KEY):
        return reverse("public_learning:guest_topic", args=[key])
    owner = PRIMARY_TOPIC_OWNER.get(key)
    if owner and guest_lab_allowed(owner, approved):
        return reverse("public_learning:guest_unit", args=[owner]) + "#" + key
    # A published lesson must remain readable even if its assessed unit is
    # not fully approved. The fallback uses the updated guest classroom.
    return reverse("public_learning:guest_published_lesson", args=[key])


def canonical_paths(rows):
    approved = {row["id"] for row in rows}
    from .guest_foundations import guest_lab_allowed
    from .foundation_expanded import UNIT_LESSONS
    from .df_professional import KEYS
    from .sql_mastery import lessons
    return {reverse("public_learning:guest_home"),
        *(reverse("public_learning:guest_professional", args=[key]) for key in KEYS),
        *(reverse("public_learning:guest_sql", args=[row["id"]]) for row in lessons()),
        *(
        urlsplit(lesson_target(row, approved)).path for row in rows
    ), *(reverse("public_learning:guest_unit", args=[key])
         for key in UNIT_LESSONS if guest_lab_allowed(key, approved))}


def legacy_redirect(request, target):
    # Preserve encoded query parameters without allowing an external target.
    path, sep, fragment = target.partition("#")
    query = request.GET.urlencode()
    return redirect(path + ("?" + query if query else "") +
                    (sep + fragment if sep else ""), permanent=True)


def legacy_foundation_home(request):
    if request.method in ("GET", "HEAD"):
        return legacy_redirect(request, reverse("learning:foundation_v3_home"))
    from .foundation_views import foundation_entry
    return foundation_entry(request)


def legacy_foundation_unit(request, key):
    if request.method in ("GET", "HEAD"):
        return legacy_redirect(request, reverse("learning:foundation_v3", args=[key]))
    # Existing clients may still submit to an old URL. Retain the original
    # authenticated, CSRF-protected write handler and assessment contracts.
    from .foundation_views import foundation_workspace
    return foundation_workspace(request, key)
