"""Discover activities from the already-parsed, version-pinned Markdown tokens.

No raw source HTML, fenced code, or ordinary prose is interpreted as an activity.
Activity keys are deterministic within the immutable lesson revision.
"""
import hashlib
import re

from markdown_it.token import Token

CHECK = re.compile(r"^\[([ xX])\][ \t]+")
TASK = re.compile(r"\b(?:practice|exercises?|challenges?|labs?|tasks?|problems?|assignments?|deliverables?|competence assessment|final investigation|hands-on)\b", re.I)
EXCLUDE = re.compile(r"\b(?:dataset|brief|overview|resources?|references?|roadmap|checklist|criteria|rubric|objectives?|outcomes?|workflow|examples?)\b", re.I)


def key_for(kind, index, text):
    return hashlib.sha256(f"{kind}:{index}:{text}".encode("utf-8")).hexdigest()


def discover_activities(tokens, render_activity=None):
    checks, tasks, section_headers, insert_after = [], [], [], {}
    for i, token in enumerate(tokens):
        if token.type == "heading_open" and token.level == 0 and i + 1 < len(tokens):
            title = " ".join(tokens[i+1].content.split())
            level = int(token.tag[1:])
            if title:
                section_headers.append((i, level, title))
        if (token.type != "inline" or i < 2 or tokens[i-1].type != "paragraph_open"
                or tokens[i-2].type != "list_item_open" or not token.children):
            continue
        match = CHECK.match(token.content)
        first = token.children[0]
        if not match or first.type != "text" or not CHECK.match(first.content) or len(checks) >= 400:
            continue
        title = " ".join(token.content[match.end():].split())[:240]
        if not title:
            continue
        activity = {"key": key_for("check", i, token.content), "title": title, "kind": "check"}
        checks.append(activity)
        if render_activity is not None:
            tokens[i-2].attrSet("class", "lesson-check-item")
            first.content = CHECK.sub("", first.content, count=1)
            control = Token("html_inline", "", 0)
            control.content = render_activity(activity)
            token.children.insert(0, control)
    # Insert response panels after leaf practical sections, not inside paragraphs,
    # lists or tables. Parent headings with child practical tasks do not duplicate.
    candidates = []
    for n, (index, level, title) in enumerate(section_headers):
        if not TASK.search(title) or EXCLUDE.search(title):
            continue
        if level == 1 and not re.search(r"\bdeliverables?\b", title, re.I):
            continue
        boundary = next((start for start, rank, _ in section_headers[n+1:] if rank <= level), len(tokens))
        candidates.append((index, boundary, title))
    for index, boundary, title in candidates:
        if any(index < other < boundary for other, _, _ in candidates):
            continue
        if len(tasks) >= 60:
            break
        task = {"key": key_for("task", index, title), "title": title[:200], "kind": "task"}
        tasks.append(task)
        insert_after.setdefault(boundary-1, []).append(task)
    # Always reserve one place for work if a document has no detected task heading.
    if not tasks:
        task = {"key": key_for("task", -1, "Lesson submission"), "title": "Lesson submission", "kind": "task"}
        tasks.append(task)
        insert_after.setdefault(len(tokens)-1, []).append(task)
    return {"checks": checks, "tasks": tasks, "insert_after": insert_after}
