"""Bounded, version-verified content retrieval from fixed upstreams only."""
import hashlib
import json
import re
from functools import lru_cache
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler

from .catalog import REPOSITORY, valid_path

MAX_LESSON = 256_000


class SourceUnavailable(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _read(url, limit, timeout=5):
    request = Request(url, headers={"User-Agent": "BIH-Competence-Tracker", "Accept": "*/*"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            data = response.read(limit + 1)
    except (OSError, ValueError):
        raise SourceUnavailable("Source temporarily unavailable.") from None
    if len(data) > limit:
        raise SourceUnavailable("Source exceeds size limit.")
    return data


@lru_cache(maxsize=32)
def lesson_markdown(revision, path, sha, size):
    if not (re.fullmatch(r"[0-9a-f]{40}", revision) and re.fullmatch(r"[0-9a-f]{40}", sha)
            and valid_path(path) and 1 < size <= MAX_LESSON):
        raise SourceUnavailable("Invalid or oversized lesson metadata.")
    url = f"https://raw.githubusercontent.com/{REPOSITORY}/{revision}/{quote(path, safe='/')}"
    body = _read(url, MAX_LESSON)
    actual = hashlib.sha1(f"blob {len(body)}\0".encode("ascii") + body, usedforsecurity=False).hexdigest()
    if len(body) != size or actual != sha:
        raise SourceUnavailable("Lesson integrity check failed.")
    try:
        return body.decode("utf-8")
    except UnicodeError:
        raise SourceUnavailable("Unsupported lesson encoding.") from None


def video_metadata(video_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        return None
    url = "https://www.youtube.com/oembed?" + urlencode({
        "url": f"https://www.youtube.com/watch?v={video_id}", "format": "json"})
    try:
        data = json.loads(_read(url, 32_000, timeout=4))
        if data.get("type") != "video" or not isinstance(data.get("author_name"), str):
            return None
        return {"creator": data["author_name"][:200], "title": str(data.get("title", ""))[:300]}
    except (SourceUnavailable, ValueError, TypeError, AttributeError):
        return None
