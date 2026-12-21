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
from .studio_cdf_extensions import EXTENSIONS as CDF_EXT
from .studio_ds101_extensions import EXTENSIONS as DS101_EXT
from .studio_models import model_for

EXTENSIONS = {"cdf": CDF_EXT, "ds101": DS101_EXT}
from users.learning_library import is_learning_host

CARDS = {"cdf": CDF, "ds101": DS101}
REVIEW_FILE = Path(__file__).with_name("studio_reviews.json")
TRANSLATION_FILE = Path(__file__).with_name("studio_translations.json")
LOCALES = {"en": "English", "zu": "isiZulu", "xh": "isiXhosa", "af": "Afrikaans", "st": "Sesotho"}

@lru_cache(maxsize=1)
def translations():
    try:
        data = json.loads(TRANSLATION_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}

def valid_card(card):
    return (isinstance(card, (list, tuple)) and len(card) == 5
            and all(isinstance(card[i], str) and 0 < len(card[i].strip()) <= 2000 for i in (0,1,3,4))
            and isinstance(card[2], (list, tuple)) and 1 <= len(card[2]) <= 12
            and all(isinstance(v, str) and 0 < len(v.strip()) <= 300 for v in card[2]))

@lru_cache(maxsize=1)
def source_map():
    sources = inventory(catalogue()["lessons"], [lessons(i) for i in range(1, 7)])
    return {(s.course, s.key): s for s in sources}

def fingerprint(episode):
    payload = {k: episode[k] for k in ("course", "key", "title", "locale", "source_sha256", "turns", "visual", "checkpoint")}
    if "simulation" in episode:
        payload["simulation"] = episode["simulation"]
        payload["edition"] = episode["edition"]
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def build_episode(source, locale="en"):
    if locale not in LOCALES:
        return None
    if locale == "en":
        card = CARDS.get(source.course, {}).get(source.key)
        title = source.title
    else:
        entry = translations().get(f"{source.course}/{source.key}/{locale}", {})
        if not isinstance(entry, dict) or entry.get("source_sha256") != source.digest:
            return None
        card, title = entry.get("card"), entry.get("title")
        if not isinstance(title, str) or not 0 < len(title.strip()) <= 200:
            return None
    if not valid_card(card):
        return None
    question, explanation, visual, prediction, feedback = card
    episode = draft(source)
    episode["locale"] = locale
    episode["title"] = title
    episode.pop("source_markdown")
    episode["turns"] = [
        {"speaker": "Learner", "scene": "text", "text": question},
        {"speaker": "Facilitator", "scene": "table", "text": explanation},
        {"speaker": "Learner", "scene": "practice", "text": prediction},
        {"speaker": "Facilitator", "scene": "answer", "text": feedback},
    ]
    if locale == "en":
        extra = EXTENSIONS.get(source.course, {}).get(source.key)
        if extra is None:
            return None
        q1, a1, q2, a2 = extra
        episode["simulation"] = model_for(source)
        episode["edition"] = "1.2"
        episode["turns"][2:2] = [
            {"speaker": "Learner", "scene": "text", "text": q1},
            {"speaker": "Facilitator", "scene": "text", "text": a1},
            {"speaker": "Learner", "scene": "text", "text": q2},
            {"speaker": "Facilitator", "scene": "chart", "text": a2},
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

def language_options(request, course, key):
    return [{"code": code, "label": label} for code, label in LOCALES.items()
            if any(e["key"] == key for e in visible_episodes(request, course, code))]

def episode_link(request, course, key=None):
    if not studio_enabled(request):
        return ""
    rows = visible_episodes(request, course)
    if key and any(e["key"] == key for e in rows):
        return reverse("public_learning:studio_episode", args=[course, key])
    if key is None and rows:
        return reverse("public_learning:studio_library", args=[course])
    return ""
