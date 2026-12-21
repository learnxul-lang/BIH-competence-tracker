"""Credential-free episode catalogue and fail-closed release selection."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from django.conf import settings
from django.urls import reverse
from .public_learning import catalogue, published_lessons, enabled, flag
from .ds101 import lessons
from .studio_pipeline import inventory, draft, validate_episode, mock_manifest
from .studio_cdf_cards import CARDS as CDF
from .studio_ds101_cards import CARDS as DS101
from users.learning_library import is_learning_host

CARDS = {"cdf": CDF, "ds101": DS101}
REVIEW_FILE = Path(__file__).with_name("studio_reviews.json")

@lru_cache(maxsize=1)
def source_map():
    sources = inventory(catalogue()["lessons"], [lessons(i) for i in range(1, 7)])
    return {(s.course, s.key): s for s in sources}

def fingerprint(episode):
    payload = {k: episode[k] for k in ("course", "key", "locale", "source_sha256", "turns", "visual", "checkpoint")}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def build_episode(source, locale="en"):
    if locale != "en":
        return None
    card = CARDS.get(source.course, {}).get(source.key)
    if card is None:
        return None
    question, explanation, visual, prediction, feedback = card
    episode = draft(source)
    episode.pop("source_markdown")
    episode["turns"] = [
        {"speaker": "Learner", "scene": "text", "text": question},
        {"speaker": "Facilitator", "scene": "table", "text": explanation},
        {"speaker": "Learner", "scene": "practice", "text": prediction},
        {"speaker": "Facilitator", "scene": "answer", "text": feedback},
    ]
    episode["visual"] = list(visual)
    episode["checkpoint"] = {"question": prediction, "feedback": feedback}
    validate_episode(episode, source)
    episode["fingerprint"] = fingerprint(episode)
    episode["timing"] = mock_manifest(episode)
    return episode

@lru_cache(maxsize=1)
def review_manifest():
    # Only repository-reviewed entries, never request input or a mutable database.
    try:
        result = json.loads(REVIEW_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return result if isinstance(result, dict) else {}

def reviewed(episode, reviews=None):
    reviews = review_manifest() if reviews is None else reviews
    review = reviews.get(f'{episode["course"]}/{episode["key"]}/{episode["locale"]}', {})
    return (isinstance(review, dict) and review.get("fingerprint") == fingerprint(episode)
            and review.get("academic") is True and review.get("visual") is True
            and review.get("accessibility") is True)

def studio_enabled(request):
    return flag("BIH_LEARNING_STUDIO_ENABLED") and enabled() and is_learning_host(request)

def editorial_access(request):
    user = getattr(request, "user", None)
    return bool(studio_enabled(request) and flag("BIH_LEARNING_STUDIO_EDITORIAL")
                and user and user.is_authenticated and user.is_staff)

def visible_episodes(request, course=None, locale="en"):
    if not studio_enabled(request):
        return []
    preview = editorial_access(request)
    approved = {r["id"] for r in published_lessons()}
    result = []
    for (kind, key), source in source_map().items():
        if course and kind != course:
            continue
        # Staff may review pinned CDF drafts but public visitors see approved teaching only.
        if kind == "cdf" and key not in approved and not preview:
            continue
        episode = build_episode(source, locale)
        if not episode:
            continue
        is_reviewed = reviewed(episode)
        if not is_reviewed and not preview:
            continue
        episode["status"] = "reviewed" if is_reviewed else "draft"
        episode["source_url"] = (reverse("public_learning:ds101_lesson", args=[key]) if kind == "ds101"
                                 else reverse("public_learning:guest_published_lesson", args=[key]) if key in approved else "")
        result.append(episode)
    return result

def episode_link(request, course, key=None):
    if not studio_enabled(request):
        return ""
    rows = visible_episodes(request, course)
    if key and any(e["key"] == key for e in rows):
        return reverse("public_learning:studio_episode", args=[course, key])
    if key is None and rows:
        return reverse("public_learning:studio_library", args=[course])
    return ""
