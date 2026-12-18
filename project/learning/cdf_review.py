"""Protected formative review. No server-side learner execution, grades or progress writes."""
import json
from functools import lru_cache
from pathlib import Path
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from django.http import Http404
from users.access import learning_access
from .foundation_views import scoped
from .python_views import studio_response

TYPES = ("Conceptual", "Scenario-based", "Performance-based")
DOMAINS = ("Data concepts and environments", "Data acquisition and preparation", "Data analysis",
           "Visualisation and reporting", "Data governance")
FILE = Path(__file__).with_name("professional_content") / "cdf_review_bank.json"

@lru_cache(maxsize=1)
def bank():
    rows = json.loads(FILE.read_text(encoding="utf-8"))
    if len(rows) != 400 or len({q["id"] for q in rows}) != 400 or len({q["prompt"] for q in rows}) != 400:
        raise ValueError("Invalid review bank")
    for domain in DOMAINS:
        for kind, expected in zip(TYPES, (40, 30, 10)):
            if sum(q["domain"] == domain and q["type"] == kind for q in rows) != expected:
                raise ValueError("Invalid review distribution")
    return rows

@lru_cache(maxsize=1)
def v5_bank():
    from .curriculum_v5 import ROOT
    rows = [q for q in bank() if q["type"] == "Conceptual"]
    for filename in ("scenario_bank.json", "performance_bank.json"):
        data = json.loads((ROOT / filename).read_text(encoding="utf-8"))
        if data["status"] != "proposed-not-graded":
            raise ValueError("Invalid V5 review status")
        rows.extend(data["questions"])
    if len(rows) != 400 or len({q["id"] for q in rows}) != 400 or len({q["prompt"] for q in rows}) != 400:
        raise ValueError("Invalid V5 review bank")
    for domain in DOMAINS:
        for kind, expected in zip(TYPES, (40, 30, 10)):
            if sum(q["domain"] == domain and q["type"] == kind for q in rows) != expected:
                raise ValueError("Invalid V5 review distribution")
    return rows

def mock(number, edition="original"):
    if not 1 <= number <= 5:
        raise ValueError("Invalid mock")
    rows = v5_bank() if edition == "v5" else bank()
    selected = []
    for kind, size in zip(TYPES, (8, 6, 2)):
        for domain in DOMAINS:
            pool = [q for q in rows if q["domain"] == domain and q["type"] == kind]
            selected.extend(pool[(number-1)*size:number*size])
    return selected

@learning_access
@never_cache
@require_safe
def review(request):
    scoped(request)
    edition = request.GET.get("edition", "original")
    if edition not in {"original", "v5"}:
        raise Http404
    # The alternative edition is formative only. It has no official assessment writes.
    rows = v5_bank() if edition == "v5" else bank()
    mode = request.GET.get("mock", "")
    if mode:
        if mode not in {"1","2","3","4","5"}:
            raise Http404
        questions = mock(int(mode), edition)
    else:
        domain = request.GET.get("domain", DOMAINS[0])
        if domain not in DOMAINS:
            raise Http404
        kind = request.GET.get("kind", "")
        if kind and kind not in TYPES:
            raise Http404
        questions = [q for q in rows if q["domain"] == domain and (not kind or q["type"] == kind)]
    return studio_response(request, "cdf_review.html", {
        "questions": questions, "domains": DOMAINS, "types": TYPES,
        "edition": edition, "mock_number": mode, "domain": request.GET.get("domain", DOMAINS[0]),
        "kind": request.GET.get("kind", ""), "mock_numbers": range(1,6),
    })
