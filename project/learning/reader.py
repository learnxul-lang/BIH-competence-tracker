"""Safe CommonMark rendering, original links and explicitly detected video IDs."""
import posixpath
import re
from html import escape
from urllib.parse import urlsplit, unquote, quote, parse_qs

from django.urls import reverse
from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

from .catalog import ROOT

VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
# Limit lexers to known curriculum languages; never load custom lexers or guess.
LEXERS = {"python", "py", "javascript", "js", "typescript", "ts", "html", "css", "sql",
          "bash", "sh", "shell", "json", "yaml", "yml", "csharp", "c#", "cpp", "c", "java", "text"}


def youtube_id(url):
    try:
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.username or parsed.password or parsed.port:
            return None
        host = parsed.hostname or ""
        path = parsed.path.strip("/").split("/")
        if host == "youtu.be" and len(path) == 1:
            video = path[0]
        elif host in {"youtube.com", "www.youtube.com", "m.youtube.com", "www.youtube-nocookie.com", "youtube-nocookie.com"}:
            if parsed.path == "/watch":
                video = parse_qs(parsed.query).get("v", [""])[0]
            elif len(path) == 2 and path[0] in {"embed", "shorts", "live"}:
                video = path[1]
            else:
                return None
        else:
            return None
        return video if VIDEO_ID.fullmatch(video) else None
    except (ValueError, TypeError):
        return None


def safe_href(raw, item, revision, eligible):
    if not raw or any(ord(c) < 32 or c == "\\" for c in raw):
        return None
    try:
        url = urlsplit(raw)
        if url.scheme:
            if url.scheme.lower() in {"http", "https"} and url.hostname and not url.username and not url.password:
                return raw
            return None
        if url.netloc or raw.startswith("/"):
            return None
        if not url.path:
            return "#" + quote(unquote(url.fragment), safe="-_") if url.fragment else None
        relative = posixpath.normpath(posixpath.join(posixpath.dirname(item["path"]), unquote(url.path)))
        if relative.startswith("../") or relative == ".." or relative.startswith("/"):
            return None
        fragment = "#" + quote(unquote(url.fragment), safe="-_") if url.fragment else ""
        if relative in eligible:
            return reverse("learning:lesson", args=[eligible[relative]]) + fragment
        return f"{ROOT}/blob/{revision}/{quote(relative, safe='/')}" + fragment
    except (ValueError, TypeError):
        return None


def code_highlight(code, lang, attrs):
    lang = lang.strip().lower()
    if lang not in LEXERS or len(code) > 16_000:
        return escape(code)
    try:
        return highlight(code, get_lexer_by_name(lang), HtmlFormatter(nowrap=True))
    except ClassNotFound:
        return escape(code)


def render_lesson(markdown, item, revision, eligible):
    # Raw HTML is never interpreted; the parser also rejects unsafe link schemes.
    md = MarkdownIt("commonmark", {"html": False, "linkify": False, "maxNesting": 24,
                                    "highlight": code_highlight}).enable("table")
    env = {}
    tokens = md.parse(markdown, env)
    videos, headings, heading_ids = {}, [], set()
    for i, token in enumerate(tokens):
        if token.type == "heading_open" and i + 1 < len(tokens):
            content = tokens[i + 1].content.strip()
            slug = re.sub(r"[^\w\- ]", "", content.lower()).replace(" ", "-").strip("-") or "section"
            base, n = slug, 2
            while slug in heading_ids:
                slug = f"{base}-{n}"
                n += 1
            heading_ids.add(slug)
            token.attrSet("id", slug)
            if token.tag in {"h2", "h3"}:
                headings.append({"title": content[:200], "id": slug,
                                 "kind": "practice" if re.search(r"practice|challenge|exercise|lab|project", content, re.I) else
                                         "objective" if re.search(r"objective|learn|focus|completion", content, re.I) else "section"})
        for child in token.children or []:
            if child.type == "link_open":
                original = child.attrGet("href") or ""
                video = youtube_id(original)
                if video and len(videos) < 40:
                    videos.setdefault(video, {"id": video, "url": f"https://www.youtube.com/watch?v={video}"})
                href = safe_href(original, item, revision, eligible)
                child.attrs = {"href": href or "#", "rel": "noopener noreferrer"}
            elif child.type == "image":
                # Never fetch third-party images automatically, including tracking pixels.
                # Thumbnail links remain navigable through the surrounding original anchor.
                child.attrs = {}
    def image_rule(tokens, index, options, env):
        return '<span class="lesson-image-label">' + escape(tokens[index].content or "Source image") + "</span>"
    md.renderer.rules["image"] = image_rule
    # Links and image attributes were replaced; only parser-generated structural HTML and escaped code remain.
    rendered = md.renderer.render(tokens, md.options, env)
    return {"html": rendered, "videos": list(videos.values()), "headings": headings}
