"""Public learning catalogue. No member records, grading or assessment data."""
from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe
from django.utils.cache import add_never_cache_headers

from learning.public_learning import enabled
from learning.fed101 import enabled as fed101_enabled
from learning.bde101 import curriculum as bde101_curriculum, published_rows as bde101_published_rows

LEARNING_HOST = "learn.beaconinnovationhub.co.za"
FIELDS = (
    {"slug":"data-analytics","kind":"data","icon":"M3 3v18h18M7 16v-5m5 5V7m5 9V4","name":"Data Analytics","description":"Analyse and visualise data.","foundation": True},
    {"slug":"data-science","kind":"data","icon":"M9 3h6m-5 0v7l-6 9q-1 2 1 2h14q2 0 1-2l-6-9V3M7 15h10","name":"Data Science","description":"Statistics, modelling and Python.","foundation": True},
    {"slug":"data-engineering","kind":"data","icon":"M4 5c0-4 16-4 16 0s-16 4-16 0Zm0 0v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0","name":"Data Engineering","description":"Databases and data pipelines.","foundation": True},
    {"slug":"cybersecurity","kind":"security","icon":"M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Zm-3-10 2 2 4-4","name":"Cybersecurity","description":"Security and digital trust.","foundation": False},
    {"slug":"front-end","kind":"code","icon":"M3 4h18v16H3zM3 9h18M9 9v11","name":"Front-End Development","description":"Responsive user interfaces.","foundation": False},
    {"slug":"back-end","kind":"server","icon":"M3 3h18v8H3zM3 13h18v8H3zM7 7h1m-1 10h1m4-10h5m-5 10h5","name":"Back-End Development","description":"APIs and application systems.","foundation": False},
    {"slug":"full-stack","kind":"code","icon":"m12 3 10 5-10 5L2 8l10-5ZM2 12l10 5 10-5M2 16l10 5 10-5","name":"Full-Stack Development","description":"End-to-end web applications.","foundation": False},
    {"slug":"cloud-devops","kind":"cloud","icon":"M7 18a5 5 0 1 1 .7-10A6 6 0 0 1 19 10a4 4 0 0 1-1 8H7Z","name":"Cloud & DevOps","description":"Infrastructure and automation.","foundation": False},
    {"slug":"networking","kind":"network","icon":"M9 2h6v6H9zM2 16h6v6H2zM16 16h6v6h-6zM12 8v4H5v4m7-4h7v4","name":"Networking","description":"Connectivity and protocols.","foundation": False},
    {"slug":"research","kind":"research","icon":"M16 10a6 6 0 1 1-12 0 6 6 0 0 1 12 0Zm-2 5 7 7","name":"Research","description":"Experimentation and innovation.","foundation": False},
)
BDE101 = bde101_curriculum()

COURSES = (
    {
        "slug": "fed101",
        "title": "FED101 — Front-End Development Foundations",
        "category": "foundation",
        "category_label": "Foundation",
        "level": "Beginner to Intermediate",
        "summary": "Build responsive, accessible interfaces with HTML, CSS, JavaScript, browser APIs and Git.",
        "modules": 6,
        "labs": 22,
        "skills": ("HTML", "CSS", "JavaScript", "Web APIs", "Git", "Accessibility"),
        "fields": ("front-end", "full-stack"),
        "route": "public_learning:fed101_home",
        "classroom_route": "public_learning:fed101_home",
        "available": fed101_enabled,
    },
    {
        "slug": "common-data-foundations",
        "title": "Common Data Foundations",
        "category": "foundation",
        "category_label": "Foundation",
        "level": "Beginner to Intermediate",
        "summary": "Build practical data and Python competencies before specialising.",
        "modules": 12,
        "labs": 34,
        "skills": ("Python", "NumPy", "Pandas", "SQL", "Statistics", "Data visualisation", "EDA"),
        "fields": ("data-analytics", "data-science", "data-engineering"),
        "route": "public_learning:guest_home",
        "classroom_route": "public_learning:guest_home",
        "available": enabled,
    },
    {
        "slug": "ds101",
        "title": "DS101 — Data Science Foundations",
        "category": "specialisation",
        "category_label": "Specialisation",
        "level": "Intermediate",
        "summary": "Scientific problem framing, sampling, decision intelligence and responsible data science. All six teaching modules available; final gateway planned.",
        "modules": 6,
        "labs": 36,
        "skills": ("Python", "Statistics", "Data Science", "Research", "SQL", "Algorithms"),
        "fields": ("data-science",),
        "route": "public_learning:ds101_home",
        "classroom_route": "public_learning:ds101_home",
        "available": enabled,
    },
    {
        "slug": "ds201",
        "title": "DS201 — Statistics & Exploratory Data Analysis",
        "category": "specialisation",
        "category_label": "Specialisation",
        "level": "Intermediate",
        "summary": "Develop statistical reasoning, inference, hypothesis testing, experimental design, econometrics, exploratory data analysis and statistical communication. All eight teaching modules are free; assessed work and protected laboratories require a separate approved release.",
        "modules": 8,
        "lessons": 62,
        "released_lessons": 62,
        "skills": ("Statistics", "Python", "EDA", "Hypothesis testing", "A/B testing", "Regression", "Data visualisation"),
        "fields": ("data-science",),
        "route": "public_learning:ds201_home",
        "classroom_route": "public_learning:ds201_home",
        "available": enabled,
        "teaching_release": True,
        "release_label": "Modules 00–07 available",
    },
    {
        "slug": "bde101",
        "title": BDE101["code"] + " — " + BDE101["title"],
        "category": "foundation",
        "category_label": "Foundation",
        "level": "Beginner to Intermediate",
        "summary": "Modules 00–08 available: explore backend fundamentals, Python programming, database management, Django, REST API development, backend security, software testing, architecture, performance, deployment and operations through interactive examples and guided self-study. Later modules and formal labs are in development.",
        "modules": len(BDE101["modules"]),
        "lessons": sum(len(module["lessons"]) for module in BDE101["modules"]),
        "hours": sum(module["hours"] for module in BDE101["modules"]),
        "skills": ("Python", "Django", "PostgreSQL", "REST API", "Testing", "Docker"),
        "fields": ("back-end",),
        "route": "public_learning:bde101_home",
        "classroom_route": "public_learning:bde101_home",
        "available": enabled,
        "teaching_release": True,
        "released_lessons": len(bde101_published_rows()),
        "release_label": "Modules 00–08 available",
    },
)
CATEGORIES = (("all", "All courses"), ("foundation", "Foundations"), ("specialisation", "Specialisation"))

def is_learning_host(request):
    return request.get_host().split(":", 1)[0].lower().rstrip(".") == LEARNING_HOST

def field_cards():
    cards = []
    for field in FIELDS:
        courses = [course for course in COURSES
                   if field["slug"] in course["fields"] and course["available"]()]
        cards.append({**field, "available": bool(courses),
                      "preview_only": bool(courses) and all(course.get("curriculum_only") for course in courses)})
    return cards

@require_safe
def library(request, field_slug=None):
    if not is_learning_host(request):
        raise Http404
    fields = field_cards()
    selected = next((f for f in fields if f["slug"] == field_slug), None)
    if field_slug and not selected:
        raise Http404
    category = request.GET.get("choose_category", request.GET.get("category", "all"))
    if category not in dict(CATEGORIES):
        category = "all"
    query = request.GET.get("q", "").strip()[:160]
    available = [
        c for c in COURSES
        if c["available"]() and (not selected or selected["slug"] in c["fields"])
    ]
    def matches(course):
        haystack = " ".join((course["title"], course["summary"], course["level"],
                              course["category_label"], *course["skills"],
                              *(f["name"] for f in fields if f["slug"] in course["fields"]))).casefold()
        return (category == "all" or category == course["category"]) and all(
            token in haystack for token in query.casefold().split()
        )
    courses = [{**c, "url": reverse(c["route"]), "classroom_url": reverse(c["classroom_route"])}
               for c in available if matches(c)]
    response = render(request, "learning_library.html", {
        "fields": fields, "selected": selected,
        "heading": selected["name"] if selected else "Course library",
        "courses": courses, "has_published_courses": bool(available),
        "categories": CATEGORIES, "category": category, "query": query,
        "filtered": bool(query or category != "all"),
        "catalogue_url": reverse("users:learning_field", args=[field_slug]) if selected
                         else reverse("users:learning_library"),
    })
    add_never_cache_headers(response)
    return response
