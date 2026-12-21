"""Offline studio production primitives. Drafts are never public episodes."""
import hashlib
import json
import re
from dataclasses import dataclass
from typing import Protocol

@dataclass(frozen=True)
class Source:
    course: str
    key: str
    title: str
    markdown: str

    @property
    def digest(self):
        return hashlib.sha256(self.markdown.encode("utf-8")).hexdigest()

def inventory(cdf_rows, ds_modules):
    sources = []
    for row in cdf_rows:
        markdown = row.get("markdown") or row.get("content")
        if not isinstance(markdown, str) or not markdown.strip():
            raise ValueError("Missing CDF Markdown: " + row["id"])
        sources.append(Source("cdf", row["id"], row["title"], markdown))
    for rows in ds_modules:
        for row in rows:
            sources.append(Source("ds101", row["key"], row["title"],
                                  "\n\n".join(c["markdown"] for c in row["chunks"])))
    keys = [(s.course, s.key) for s in sources]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate lesson identity")
    return sources

def draft(source):
    """Preserve complete source for editorial review; do not narrate raw Markdown."""
    return {"schema": 1, "course": source.course, "key": source.key,
            "title": source.title, "source_sha256": source.digest,
            "status": "draft", "locale": "en", "source_markdown": source.markdown,
            "turns": [], "review": {"academic": False, "visual": False, "audio": False}}

SCENES = {"shop", "count", "measure", "compare", "practice", "answer", "text", "table", "chart", "code", "equation"}

def validate_episode(episode, source, *, publish=False):
    if (episode.get("schema") != 1 or episode.get("source_sha256") != source.digest
            or episode.get("course") != source.course or episode.get("key") != source.key):
        raise ValueError("Episode source mismatch")
    turns = episode.get("turns", [])
    if not isinstance(turns, list) or len(turns) > 200:
        raise ValueError("Invalid turns")
    for turn in turns:
        if (turn.get("speaker") not in {"Learner", "Facilitator"}
                or turn.get("scene") not in SCENES
                or not isinstance(turn.get("text"), str)
                or not 0 < len(turn["text"].strip()) <= 2000):
            raise ValueError("Invalid dialogue turn")
    if publish:
        review = episode.get("review", {})
        if (episode.get("status") != "approved" or not turns
                or not all(review.get(k) is True for k in ("academic", "visual", "audio"))):
            raise ValueError("Episode not approved")
    return True

class NarrationProvider(Protocol):
    def render(self, text: str, speaker: str, locale: str) -> dict: ...

class MockNarration:
    """Timing fixture only; no audio, network or billing."""
    def render(self, text, speaker, locale="en"):
        if speaker not in {"Learner", "Facilitator"} or not text.strip():
            raise ValueError("Invalid narration input")
        return {"provider": "mock", "speaker": speaker, "locale": locale,
                "estimated_ms": max(500, round(len(text.split()) * 60000 / 145)),
                "audio": None, "verified": False}

def mock_manifest(episode, provider=None):
    provider = provider or MockNarration()
    return [provider.render(t["text"], t["speaker"], episode.get("locale", "en"))
            for t in episode["turns"]]
