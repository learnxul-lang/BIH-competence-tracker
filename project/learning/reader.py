"""Safe CommonMark rendering, original links and explicitly detected video IDs."""
import posixpath
import re
from html import escape
from urllib.parse import urlsplit, unquote, quote, parse_qs

from django.urls import reverse
from markdown_it import MarkdownIt
from markdown_it.token import Token
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

from .catalog import ROOT
from .activities import discover_activities
from .bilm import render_bilm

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


def format_display_math(formula):
    """Preserve native MathML and mark square matrices for font-independent fences."""
    from latex2mathml.converter import convert
    from xml.dom import Node, minidom
    from xml.parsers.expat import ExpatError

    markup = convert(formula, display="block")
    try:
        document = minidom.parseString(markup)
    except ExpatError:
        # Keep existing converter output if a formula cannot be parsed as XML.
        return markup

    changed = False
    for table in document.getElementsByTagName("mtable"):
        siblings = [child for child in table.parentNode.childNodes
                    if child.nodeType == Node.ELEMENT_NODE]
        index = siblings.index(table)
        if index == 0 or index == len(siblings) - 1:
            continue
        left, right = siblings[index - 1], siblings[index + 1]

        def is_fence(element, symbol):
            return (element.localName == "mo"
                    and "".join(child.data for child in element.childNodes
                                if child.nodeType == Node.TEXT_NODE).strip() == symbol)

        if not (is_fence(left, "[") and is_fence(right, "]")):
            continue
        table.setAttribute("class", "bih-square-matrix")
        for fence, form in ((left, "prefix"), (right, "postfix")):
            fence.setAttribute("class", "bih-square-fence")
            fence.setAttribute("stretchy", "true")
            fence.setAttribute("fence", "true")
            fence.setAttribute("form", form)
        changed = True
    return document.documentElement.toxml() if changed else markup


def render_lesson(markdown, item, revision, eligible, video_card=None, activity_card=None, data_foundation_locked=False, math_blocks=False):
    # Raw HTML is never interpreted; the parser also rejects unsafe link schemes.
    md = MarkdownIt("commonmark", {"html": False, "linkify": False, "maxNesting": 24,
                                    "highlight": code_highlight}).enable("table")
    # Hide source-only HTML comments (common in the learning resources) while
    # retaining raw HTML escaping and preserving fenced/inline code verbatim.
    env = {}
    tokens = md.parse(markdown, env)
    videos, headings, heading_ids = {}, [], set()
    # Markdown comments are escaped by design. Suppress only complete comment-only
    # paragraph tokens, never code blocks or inline prose containing markup.
    hidden = set()
    for index in range(1, len(tokens) - 1):
        token = tokens[index]
        if (token.type == "inline" and tokens[index-1].type == "paragraph_open"
                and tokens[index+1].type == "paragraph_close"
                and re.fullmatch(r"\s*<!--(?:(?!-->)[\s\S])*-->\s*", token.content)):
            hidden.update((index-1, index, index+1))
    tokens = [token for index, token in enumerate(tokens) if index not in hidden]
    if math_blocks:
        # Explicit standalone Markdown display equations, only on opted-in
        # trusted curriculum pages. Fenced and inline code remain untouched.
        expanded_math = []
        index = 0
        while index < len(tokens):
            if (index + 2 < len(tokens)
                    and tokens[index].type == "paragraph_open"
                    and tokens[index + 1].type == "inline"
                    and tokens[index + 2].type == "paragraph_close"):
                source = tokens[index + 1].content.strip()
                match = re.fullmatch(r"\$\$\s*([\s\S]+?)\s*\$\$", source)
                if match and len(match.group(1)) <= 2000:
                    formula = match.group(1)
                    math_token = Token("html_block", "", 0)
                    math_token.content = '<div class="bih-display-math">' + format_display_math(formula) + '</div>\n'
                    expanded_math.append(math_token)
                    index += 3
                    continue
            expanded_math.append(tokens[index])
            index += 1
        tokens = expanded_math
    activities = discover_activities(tokens, activity_card)
    inline_cards = {}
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
        children = token.children or []
        for child_index, child in enumerate(children):
            if child.type == "link_open":
                original = child.attrGet("href") or ""
                video = youtube_id(original)
                if video and video not in videos and len(videos) < 40:
                    labels = []
                    for label_token in children[child_index + 1:]:
                        if label_token.type == "link_close":
                            break
                        if label_token.type in {"text", "image", "code_inline"}:
                            labels.append(label_token.content)
                    title = " ".join(" ".join(labels).split())[:200] or "YouTube video"
                    videos[video] = {"id": video, "url": f"https://www.youtube.com/watch?v={video}",
                                     "title": title, "thumbnail": f"https://i.ytimg.com/vi/{video}/hqdefault.jpg"}
                    # Insert generated cards only after a complete top-level paragraph.
                    # Nested lists/tables/quotes retain their source links and use the fallback section.
                    if (video_card is not None and i + 1 < len(tokens) and
                            tokens[i + 1].type == "paragraph_close" and tokens[i + 1].level == 0):
                        inline_cards.setdefault(i + 1, []).append(video)
                href = safe_href(original, item, item.get("source_revision", revision), eligible)
                if href and data_foundation_locked and item["path"].startswith("DATA SCIENCE/"):
                    from .prerequisites import FOUNDATION_PATH, ORIENTATION
                    from .catalog import load_catalog
                    parsed = urlsplit(original)
                    if not parsed.scheme and not parsed.netloc and parsed.path and not original.startswith("/"):
                        target = posixpath.normpath(posixpath.join(posixpath.dirname(item["path"]), unquote(parsed.path)))
                        if target.startswith("DATA SCIENCE/") and target not in ORIENTATION:
                            _, catalogue = load_catalog()
                            foundation = next(r for r in catalogue if r["path"] == FOUNDATION_PATH)
                            href = reverse("learning:foundation_v3_home")
                child.attrs = {"href": href or "#", "rel": "noopener noreferrer"}
            elif child.type == "image":
                # Never fetch third-party images automatically, including tracking pixels.
                # Thumbnail links remain navigable through the surrounding original anchor.
                child.attrs = {}
    def image_rule(tokens, index, options, env):
        return '<span class="lesson-image-label">' + escape(tokens[index].content or "Source image") + "</span>"
    md.renderer.rules["image"] = image_rule
    original_fence = md.renderer.rules["fence"]
    def fence_rule(tokens, index, options, env):
        token = tokens[index]
        if token.info.strip() == "bilm":
            visual = render_bilm(token.content.strip())
            if visual is not None:
                return visual
        return original_fence(tokens, index, options, env)
    md.renderer.rules["fence"] = fence_rule
    # Links and image attributes were replaced; only parser-generated structural HTML and escaped code remain.
    placed = set()
    if video_card is not None or activity_card is not None:
        expanded = []
        for index, token in enumerate(tokens):
            expanded.append(token)
            for video_id in inline_cards.get(index, []):
                card_token = Token("html_block", "", 0)
                # Only trusted caller-generated Django template markup, not source HTML.
                card_token.content = video_card(videos[video_id])
                expanded.append(card_token)
                placed.add(video_id)
            if activity_card is not None:
                for activity in activities['insert_after'].get(index, []):
                    activity_token = Token('html_block', '', 0)
                    activity_token.content = activity_card(activity)
                    expanded.append(activity_token)
        if not tokens and activity_card is not None:
            for activity in activities['insert_after'].get(-1, []):
                activity_token = Token('html_block', '', 0)
                activity_token.content = activity_card(activity)
                expanded.append(activity_token)
        tokens = expanded
    # Compact the exact V2 transition paragraph without changing source or activity keys.
    if (item.get("path") == "DATA SCIENCE/Python For Data V2.md"
            and item.get("source_revision") == "a38e075d8778f73842f261d4cfce0877743b5b22"):
        transition = "After the common foundation and its competence assessment, proceed to the chosen specialist foundation:"
        for token in tokens:
            if token.type == "inline" and " ".join(token.content.split()) == transition:
                token.content = "Next pathways"
                label = Token("text", "", 0)
                label.content = "Next pathways"
                token.children = [label]
    rendered = md.renderer.render(tokens, md.options, env)
    return {"html": rendered, "videos": list(videos.values()),
            "remaining_videos": [video for key, video in videos.items() if key not in placed],
            "headings": headings, "checks": activities["checks"], "tasks": activities["tasks"]}
