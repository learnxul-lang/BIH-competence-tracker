"""V4 public teaching, independently gated from private foundation assessment."""
import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
from xml.sax.saxutils import escape

from django.conf import settings
from django.http import Http404, HttpResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_safe

from .reader import render_lesson
from .public_demos import demos_for

ROOT = Path(__file__).with_name("public_content")
COURSE = "Common Data Foundations"
VERSION = "4.0.0-rc.1"
MODULE_LINKS = {
 "python-fundamentals": [("Python tutorial","https://docs.python.org/3/tutorial/"),("Data structures","https://docs.python.org/3/tutorial/datastructures.html"),("Control flow","https://docs.python.org/3/tutorial/controlflow.html")],
 "numpy": [("NumPy beginner guide","https://numpy.org/doc/stable/user/absolute_beginners.html"),("Tutorial","https://youtu.be/zI5ducyfyNc"),("API reference","https://numpy.org/doc/stable/reference/")],
 "pandas": [("Pandas tutorial","https://youtu.be/EXIgjIBu4EU"),("Getting started","https://pandas.pydata.org/docs/getting_started/index.html"),("GroupBy","https://pandas.pydata.org/docs/user_guide/groupby.html")],
 "data-cleaning": [("Pandas missing data","https://pandas.pydata.org/docs/user_guide/missing_data.html")],
 "data-integration": [("Pandas merging guide","https://pandas.pydata.org/docs/user_guide/merging.html")],
 "data-visualisation": [("Matplotlib tutorial","https://www.youtube.com/watch?v=OZOOLe2imFo"),("Quick start","https://matplotlib.org/stable/users/explain/quick_start.html"),("Plot types","https://matplotlib.org/stable/plot_types/")],
}


def flag(name):
    return getattr(settings, name, os.environ.get(name) == "true") is True


def value(name):
    return getattr(settings, name, os.environ.get(name, ""))


def enabled():
    return flag("BIH_PUBLIC_LEARNING_ENABLED")


def origin():
    raw = value("BIH_PUBLIC_LEARNING_ORIGIN")
    try:
        u = urlsplit(raw)
        if (u.scheme == "https" and u.hostname and not u.username and not u.password
                and not u.port and u.path in {"", "/"} and not u.query and not u.fragment
                and u.netloc == u.hostname):
            return "https://" + u.hostname
    except (ValueError, TypeError):
        pass
    return ""


@lru_cache(maxsize=1)
def catalogue():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    data = (ROOT / manifest["file"]).read_bytes()
    sha = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data,
                       usedforsecurity=False).hexdigest()
    if sha != manifest["blob_sha"]:
        raise ValueError("Pinned teaching content checksum mismatch")
    lessons = json.loads(data)["lessons"]
    if (len(lessons) != manifest["expected_lessons"] or
            len({(row["module"], row["slug"]) for row in lessons}) != len(lessons)):
        raise ValueError("Invalid pinned teaching catalogue")
    return {**manifest, "lessons": lessons}


def published_lessons():
    data = catalogue()
    preview = flag("BIH_PUBLIC_LEARNING_PREVIEW") and settings.ENVIRONMENT in {"development", "test"}
    approved = value("BIH_PUBLIC_LEARNING_APPROVED_REVISION") == data["blob_sha"]
    approved_ids = {x.strip() for x in value("BIH_PUBLIC_LEARNING_APPROVED_LESSONS").split(",") if x.strip()}
    return [row for row in data["lessons"]
            if (approved and row["id"] in approved_ids) or
            (preview and row["status"] == "review_pending")]


def production_host(request):
    # Vercel preview must never inherit indexability from production variables.
    return (settings.ENVIRONMENT == "production"
            and (os.environ.get("VERCEL") != "1" or os.environ.get("VERCEL_ENV") == "production")
            and bool(origin()) and request.get_host().lower() == urlsplit(origin()).netloc)


def indexable(request):
    return bool(enabled() and production_host(request)
                and flag("BIH_PUBLIC_LEARNING_INDEX") and published_lessons())


def breadcrumb_data(context):
    if not origin():
        return ""
    crumbs = [(COURSE, reverse("public_learning:course"))]
    if context.get("lesson"):
        item = context["lesson"]
        crumbs.append((item["module_title"], reverse("public_learning:module",args=[item["module"]])))
        crumbs.append((item["title"], context["path"]))
    elif context.get("module"):
        crumbs.append((context["title"], context["path"]))
    data={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
        {"@type":"ListItem","position":i,"name":name,"item":origin()+path}
        for i,(name,path) in enumerate(crumbs,1)]}
    return mark_safe(json.dumps(data,ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026"))


def lesson_url(row):
    return reverse("public_learning:lesson", args=[row["module"], row["slug"]])


def response(request, context, status=200):
    canonical = origin() + context["path"] if origin() else ""
    public_index = indexable(request) and status == 200
    from v4learning.analytics import tracking_context, track_view
    tracking = tracking_context(request)
    track_view(request, context.get("lesson", {}).get("id", "course"))
    result = render(request, "public_learning/course.html", {
        "course": COURSE, "canonical": canonical, "indexable": public_index,
        "analytics": tracking, "breadcrumb_json": breadcrumb_data(context) if public_index else "",
        "gsc_verification": value("BIH_GSC_VERIFICATION") if production_host(request) else "", **context}, status=status)
    result["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self'; connect-src 'self'; object-src 'none'; "
        "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    )
    if not public_index:
        result["X-Robots-Tag"] = "noindex, nofollow"
    # Consent form and session state must never enter shared caches.
    result["Cache-Control"] = "private, no-store"
    result["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return result


@require_safe
def course(request, module=None):
    if not enabled():
        raise Http404
    rows = published_lessons()
    groups = {}
    for row in rows:
        if module and row["module"] != module:
            continue
        groups.setdefault(row["module"], {"slug": row["module"], "title": row["module_title"], "lessons": []})["lessons"].append(row)
    if module and not groups:
        raise Http404
    title = next(iter(groups.values()))["title"] if module else COURSE
    path = reverse("public_learning:module", args=[module]) if module else reverse("public_learning:course")
    from .v22_source import source_section
    overview = source_section("source-overview") if not module and rows else ""
    return response(request, {"source_overview": overview, "title": title, "description": "A comprehensive, practice-driven programme designed to develop foundational and intermediate competencies in Python programming, data processing, data manipulation, visualisation and exploratory data analysis, preparing learners for specialised data career pathways." if not module else "Learn Python, NumPy, pandas, data cleaning and analysis with BIH's worked examples and public demonstrations.",
                              "path": path, "groups": list(groups.values()), "module": module, "references": MODULE_LINKS.get(module,[])})


@require_safe
def home(request):
    if not enabled():
        raise Http404
    return redirect("public_learning:course", permanent=True)


@require_safe
def lesson(request, module, slug):
    if not enabled():
        raise Http404
    rows = published_lessons()
    item = next((row for row in rows if row["module"] == module and row["slug"] == slug), None)
    if item is None and (module, slug) == ("understanding-data", "discrete-and-continuous-data"):
        target = next((row for row in rows if row["module"] == module and row["slug"] == "quantitative-and-qualitative-data"), None)
        if target:
            return redirect(lesson_url(target), permanent=True)
    if item is None:
        raise Http404
    data = catalogue()
    revision = data["source_revision"]
    rendered = render_lesson(item["markdown"],
                             {"path": "DATA SCIENCE/Python For Data.md", "source_revision": revision},
                             revision, {})
    from .v22_source import source_section
    from .data_format_addendum import insert_addendum
    source_body = source_section(item["id"])
    if source_body:
        source_body = insert_addendum(item["id"], source_body)
    else:
        rendered["html"] = insert_addendum(item["id"], rendered["html"])
    pos = rows.index(item)
    return response(request, {
        "source_body": source_body,
        "title": item["title"], "description": item["description"], "path": lesson_url(item),
        "lesson": item, "body": mark_safe(rendered["html"]), "demos": [] if source_body else demos_for(item["demos"]),
        "previous": rows[pos-1] if pos else None, "following": rows[pos+1] if pos+1 < len(rows) else None,
        "related": [r for r in rows if r["module"] == module and r != item][:8], "references": MODULE_LINKS.get(module,[])})


@require_safe
def sitemap(request):
    if not indexable(request):
        raise Http404
    paths = [reverse("public_learning:course")]
    rows = published_lessons()
    paths.extend(reverse("public_learning:module", args=[m]) for m in dict.fromkeys(r["module"] for r in rows))
    paths.extend(lesson_url(row) for row in rows)
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    xml += "".join("<url><loc>"+escape(origin()+p)+"</loc></url>" for p in paths)
    return HttpResponse(xml+"</urlset>", content_type="application/xml")


@require_safe
def robots(request):
    if not production_host(request):
        if settings.ENVIRONMENT == "production" and not origin() and (os.environ.get("VERCEL") != "1" or os.environ.get("VERCEL_ENV") == "production"):
            return HttpResponse("User-agent: *\nDisallow: /learn/\nDisallow: /learning/\nDisallow: /admin/\nDisallow: /workspace/\n", content_type="text/plain")
        return HttpResponse("User-agent: *\nDisallow: /\n", content_type="text/plain")
    if not indexable(request):
        return HttpResponse("User-agent: *\nDisallow: /learn/\nDisallow: /learning/\nDisallow: /admin/\nDisallow: /workspace/\n", content_type="text/plain")
    return HttpResponse("User-agent: *\nDisallow: /learning/\nDisallow: /admin/\nDisallow: /workspace/\nDisallow: /login/\nDisallow: /register/\nDisallow: /password-reset/\nSitemap: "+origin()+"/sitemap.xml\n", content_type="text/plain")
