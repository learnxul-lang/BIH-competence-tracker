"""Fail-closed DS201 practice admission; never awards or modifies qualifications."""
import re

from django.core.exceptions import PermissionDenied
from django.http import Http404

from users.access import is_participant, learning_study_path
from users.learning_library import is_learning_host

from .public_learning import enabled, flag, value
from .prerequisites import participant_foundation
from .ds101_competency import module_verified
from .ds101_gateway_theory import VERSION as THEORY_VERSION
from .ds101_gateway_practical import VERSION as PRACTICAL_VERSION
from .ds101_gateway_project import VERSION as PROJECT_VERSION
from .ds101_gateway_supervised import VERSION as SUPERVISED_VERSION
from .models import GatewayTheoryGrade, GatewayPracticalGrade, GatewayProjectGrade

FLAG = "BIH_DS201_MODULE00_LABS_ENABLED"
COHORT = "BIH_DS201_MODULE00_PILOT_USER_IDS"
FINAL = ("submitted", "expired")
MINIMUMS = (9, 12, 24, 9, 6)
MAXIMUMS = (15, 20, 40, 15, 10)


def gateway_passed(user):
    """Use only pinned official A–E reviews, never client or practice marks."""
    common = dict(attempt__user=user, attempt__status__in=FINAL,
                  attempt__submitted_at__isnull=False)
    theory = GatewayTheoryGrade.objects.filter(
        **common, attempt__version=THEORY_VERSION).exclude(reviewer=user).first()
    practical = GatewayPracticalGrade.objects.filter(
        **common, attempt__version=PRACTICAL_VERSION).exclude(reviewer=user).first()
    project = GatewayProjectGrade.objects.filter(
        **common, attempt__version=PROJECT_VERSION,
        repository_verified=True).exclude(reviewer=user).select_related(
        "attempt__supervised_session__defence_grade",
        "attempt__supervised_session__coding_grade").first()
    if not (theory and practical and project):
        return False
    session = getattr(project.attempt, "supervised_session", None)
    if (not session or session.version != SUPERVISED_VERSION or
            session.phase != "coding_done" or not session.coding_submitted_at or
            session.assessor_id == user.pk):
        return False
    defence = getattr(session, "defence_grade", None)
    coding = getattr(session, "coding_grade", None)
    if not (defence and coding and
            defence.reviewer_id == session.assessor_id and
            coding.reviewer_id == session.assessor_id):
        return False
    marks = (theory.total, practical.total, project.total, defence.total, coding.total)
    return sum(marks) >= 75 and all(low <= mark <= high for low, mark, high
                                    in zip(MINIMUMS, marks, MAXIMUMS))


def pilot_cohort_contains(user):
    """Explicit bounded server-side cohort; empty or malformed configuration denies."""
    raw = value(COHORT)
    if not isinstance(raw, str) or not raw.strip() or len(raw) > 10000:
        return False
    members = [member.strip() for member in raw.split(",")]
    if len(members) > 500 or any(not re.fullmatch(r"[1-9][0-9]{0,18}", member)
                                 for member in members):
        return False
    return bool(user.is_authenticated and str(user.pk) in members)


def require_learner(request):
    if not enabled() or not flag(FLAG) or not is_learning_host(request):
        raise Http404
    user = request.user
    if (not is_participant(user) or learning_study_path(user) != "DS" or
            not pilot_cohort_contains(user)):
        raise PermissionDenied
    foundation = participant_foundation(user)
    if (not foundation or not foundation["passed"] or
            not all(module_verified(user, m) for m in range(1, 7)) or
            not gateway_passed(user)):
        raise PermissionDenied("Verified CDF, DS101 modules and official DS101 gateway qualification are required.")
