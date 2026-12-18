"""Approved, additive professional teaching notes; no grade or progress writes."""
from functools import lru_cache
from pathlib import Path
import re
from html import escape

from django.http import Http404
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from latex2mathml.converter import convert

from users.access import learning_access
from .foundation_views import scoped
from .python_views import studio_response
from .reader import render_lesson

ROOT = Path(__file__).with_name("professional_content")
TITLES = (
    "Relational databases and SQL", "Data governance",
    "Data security, privacy and POPIA", "Data quality management",
    "Inferential statistics", "ETL processes and data pipelines",
    "Business intelligence and dashboards", "Cloud data environments",
    "Business reporting and data storytelling", "Professional Data+ assessment preparation",
)
KEYS = tuple(f"df{i:03}" for i in range(1, 11))


@lru_cache(maxsize=2)
def sections(filename):
    source = (ROOT / filename).read_text(encoding="utf-8")
    headings = list(re.finditer(r"(?m)^# (DF\d{3}) — .+$", source))
    result = {
        m.group(1).lower(): source[m.start():headings[i+1].start() if i+1 < len(headings) else len(source)].strip()
        for i, m in enumerate(headings)
    }
    if tuple(result) != KEYS:
        raise ValueError("Incomplete professional teaching notes")
    return result


def links():
    return [{"key": key, "title": key.upper() + " — " + title,
             "url": reverse("learning:df_professional", args=[key]),
             "activities_url": reverse("learning:df_laboratories", args=[key]),
             "activity_count": 25 if key == "df001" else 15 if key == "df005" else 3}
            for key, title in zip(KEYS, TITLES)]


def render_notes(source):
    """Render trusted repository text, with explicit math and visual markers.
    The normal reader still escapes all raw source HTML. No user-supplied markup.
    """
    replacements = {}
    def slot(html):
        key = "BIHDFPLACEHOLDER" + str(len(replacements)) + "END"
        replacements[key] = html
        return key

    def math(match):
        display = match.group(1) is not None
        latex = (match.group(1) if display else match.group(2)).strip()
        try:
            value = convert(latex, display="block" if display else "inline")
        except Exception:
            value = "<code>" + escape(latex) + "</code>"
        if display:
            value = '<span class="df-math">' + value + '</span>'
        return slot(value)

    source = re.sub(r"\\\[([\s\S]*?)\\\]|\\\((.*?)\\\)", math, source)
    source = re.sub(r"(?m)^\[\[visual:([a-z0-9-]+)\]\]$",
                    lambda m: slot('<div data-df-visual="' + m.group(1) +
                                   '"><noscript>Enable JavaScript to explore this teaching visual.</noscript></div>'), source)
    html = render_lesson(source, {"path": "DF Professional Notes.md"}, "df-v23", {})["html"]
    for key, value in replacements.items():
        if value.startswith('<div data-df-visual=') or value.startswith('<span class="df-math">'):
            html = html.replace("<p>" + key + "</p>", value)
        html = html.replace(key, value)
    return mark_safe(html)


@learning_access
@never_cache
@require_safe
def professional(request, key):
    scoped(request)
    if key not in KEYS:
        raise Http404
    navigation = links()
    idx = KEYS.index(key)
    from .roadmap import foundation_modules
    from .foundation_expanded import module_zero_links
    from .course_contents import course_contents, adjacent_lessons
    modules = course_contents(foundation_modules(request.user, True), module_zero_links(), key)
    current_module = next(module for module in modules if any(row.get("key") == key for row in module["units"]))
    previous, following = adjacent_lessons(modules, key)
    from .sql_mastery import lesson_links
    from .curriculum_v5 import depth_note
    return studio_response(request, "df_professional.html", {
        "v5_depth": depth_note(key),
        "title": navigation[idx]["title"], "key": key, "navigation": navigation,
        "sql_navigation": lesson_links() if key == "df001" else [],
        "original": render_notes(sections("df_original.md")[key]),
        "extension": render_notes(sections("df_visual_extension.md")[key]),
        "unified_course_contents": modules, "current_module": current_module,
        "previous": previous if previous and previous.get("url") else None,
        "following": following if following and following.get("url") else None,
        "following_locked": following if following and not following.get("url") else None,
    })
