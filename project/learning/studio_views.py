"""Standalone learning studio with no account writes or external API calls."""
from django.http import Http404
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from .studio_library import visible_episodes, studio_enabled, editorial_access, language_options

COURSES = {"cdf": "Common Data Foundations", "ds101": "DS101 — Data Science Foundations"}

def response(request, template, context):
    result = render(request, template, context)
    result["X-Robots-Tag"] = "noindex, nofollow"
    result["Content-Security-Policy"] = ("default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self'; media-src 'self'; connect-src 'none'; object-src 'none'; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
    result["Referrer-Policy"] = "no-referrer"
    return result

@never_cache
@require_safe
def library(request, course):
    if course not in COURSES or not studio_enabled(request):
        raise Http404
    rows = visible_episodes(request, course)
    if not rows:
        raise Http404
    return response(request, "studio_library.html", {"course": course, "course_title": COURSES[course],
        "episodes": rows, "editorial": editorial_access(request)})

@never_cache
@require_safe
def episode(request, course, key):
    if course not in COURSES or not studio_enabled(request):
        raise Http404
    locale = request.GET.get("lang", "en")
    item = next((e for e in visible_episodes(request, course, locale) if e["key"] == key), None)
    if not item:
        raise Http404
    return response(request, "studio_episode.html", {"episode": item, "course": course,
        "course_title": COURSES[course], "languages": language_options(request,course,key)})
