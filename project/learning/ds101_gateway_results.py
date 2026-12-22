"""DS101 final result contract. All decisions use persisted independent grades."""
import hashlib
import json
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from users.access import is_administrator
from .public_learning import flag
from .ds101_gateway_supervised_views import qualified
from .ds101_gateway_theory import VERSION as A_VERSION
from .ds101_gateway_practical import VERSION as B_VERSION
from .ds101_gateway_project import VERSION as C_VERSION
from .ds101_gateway_supervised import VERSION as DE_VERSION
from .models import (GatewayTheoryGrade, GatewayPracticalGrade, GatewayProjectGrade,
                     GatewayDefenceGrade, GatewayLiveCodingGrade, GatewayFinalResult)

VERSION = "ds101-gateway-results-v2.0.6"
SECTIONS = (
    ("A", "Theory", 15, 9, "theory"),
    ("B", "Practical", 20, 12, "practical"),
    ("C", "Industry project", 40, 24, "project"),
    ("D", "Technical defence", 15, 9, "defence"),
    ("E", "Live coding", 10, 6, "coding"),
)


def evaluate(scores):
    """Missing marks are not zero; no final percentage until all five exist."""
    if set(scores) != {s[0] for s in SECTIONS}:
        raise ValueError("Exactly five section keys required.")
    rows = []
    for key, title, maximum, minimum, _ in SECTIONS:
        mark = scores[key]
        if mark is not None and (type(mark) is not int or not 0 <= mark <= maximum):
            raise ValueError("Invalid official section mark.")
        rows.append(dict(key=key, title=title, maximum=maximum, minimum=minimum,
                         mark=mark, status="Pending" if mark is None else
                         ("Pass" if mark >= minimum else "Fail")))
    complete = all(r["mark"] is not None for r in rows)
    total = sum(r["mark"] for r in rows) if complete else None
    competent = complete and total >= 75 and all(r["status"] == "Pass" for r in rows)
    return dict(rows=rows, verified=sum(r["mark"] is not None for r in rows),
                complete=complete, total=total, competent=competent,
                section_blocked=scores["C"] is not None and scores["C"] < 24 and
                                (scores["D"] is None or scores["E"] is None))


def source_grades(user, lock=False):
    # Filter by exact versions and finalised source states; never combine cohorts.
    def one(model, **filters):
        qs = model.objects.filter(**filters).exclude(reviewer=user)
        if lock:
            qs = qs.select_for_update()
        return qs.first()
    terminal = ["submitted", "expired"]
    a = one(GatewayTheoryGrade, attempt__user=user, attempt__version=A_VERSION,
            attempt__status__in=terminal)
    b = one(GatewayPracticalGrade, attempt__user=user, attempt__version=B_VERSION,
            attempt__status__in=terminal)
    c = one(GatewayProjectGrade, attempt__user=user, attempt__version=C_VERSION,
            attempt__status__in=terminal)
    d = e = None
    if c and c.repository_verified and c.total >= 24 and c.attempt.status == "submitted":
        common = dict(session__project_id=c.attempt_id, session__version=DE_VERSION,
                      session__phase__in=["defence_done", "coding", "coding_done"])
        d = one(GatewayDefenceGrade, **common)
        common["session__phase__in"] = ["coding_done"]
        e = one(GatewayLiveCodingGrade, **common)
        if d and d.reviewer_id != d.session.assessor_id:
            d = None
        if e and e.reviewer_id != e.session.assessor_id:
            e = None
    return dict(theory=a, practical=b, project=c, defence=d, coding=e)


def summary(grades):
    report = evaluate({key: grades[name].total if grades[name] else None
                       for key, _, _, _, name in SECTIONS})
    sources = {name: dict(id=g.pk, reviewer=g.reviewer_id, total=g.total,
                          graded_at=g.created_at.isoformat(),
                          evidence_sha256=hashlib.sha256(json.dumps(dict(
                              marks=g.marks, feedback=g.feedback,
                              verification=getattr(g,"verification",None),
                              repository_verified=getattr(g,"repository_verified",None)),
                              sort_keys=True,separators=(",",":")).encode()).hexdigest())
               for name, g in grades.items() if g is not None}
    report["source_grades"] = sources
    return report


def fingerprint(report):
    return hashlib.sha256(json.dumps(report, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def can_moderate(moderator, user, grades):
    return (is_administrator(moderator) and moderator.pk != user.pk and
            all(g is None or g.reviewer_id != moderator.pk for g in grades.values()))


@transaction.atomic
def finalise(user, moderator, expected, note):
    if not flag("BIH_DS101_GATEWAY_RESULTS_ENABLED"):
        raise PermissionDenied
    # Serialize all competing moderation requests for a single candidate.
    user = get_user_model().objects.select_for_update().get(pk=user.pk)
    if not qualified(user):
        raise PermissionDenied("Current academic prerequisites required.")
    grades = source_grades(user, lock=True)
    if not can_moderate(moderator, user, grades):
        raise PermissionDenied("Independent BIH administrator required.")
    if GatewayFinalResult.objects.filter(user=user, version=VERSION).exists():
        raise ValueError("Final result is already locked.")
    report = summary(grades)
    if not report["complete"]:
        raise ValueError("All five official grades required; blocked cases need separate policy.")
    if expected != fingerprint(report):
        raise ValueError("Source records changed; reload before moderating.")
    if not isinstance(note, str) or not note.strip() or len(note) > 4000:
        raise ValueError("Moderation rationale is required (maximum 4000 characters).")
    return GatewayFinalResult.objects.create(user=user, version=VERSION, **grades,
        snapshot=report, total=report["total"], competent=report["competent"],
        moderator=moderator, moderation_note=note.strip())


def progression_eligible(user):
    """Future DS201 admission code must call this fail-closed predicate."""
    if not (flag("BIH_DS101_GATEWAY_RESULTS_ENABLED") and
            flag("BIH_DS201_PROGRESSION_ENABLED") and qualified(user)):
        return False
    record = GatewayFinalResult.objects.filter(user=user, version=VERSION, competent=True).first()
    if not record:
        return False
    grades = source_grades(user)
    current = summary(grades)
    return current["complete"] and current["competent"] and current == record.snapshot
