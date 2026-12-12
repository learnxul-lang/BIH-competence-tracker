"""Version-pinned catalog of the canonical BIH learning repository."""
import json
import hashlib
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path, PurePosixPath
from urllib.parse import quote

REPOSITORY = "Beacon-Innovation-Hub/LEARNING-RESOURCES"
ROOT = f"https://github.com/{REPOSITORY}"
DEPARTMENTS = {
    "DS": "Data Science", "DE": "Data Engineering", "NET": "Networking",
    "FRT_DEV": "Front-End Development", "BCK_DEV": "Back-End Development",
    "FS_DEV": "Full-Stack Development", "CYBER": "Cybersecurity",
    "CLOUD": "Cloud & DevOps", "RESEARCH": "Research",
}
# Supplemental immutable lesson version: a distinct key protects V1 records.
FOUNDATION_V2 = {
    "path": "DATA SCIENCE/Python For Data V2.md",
    "source_path": "DATA SCIENCE/Python For Data.md",
    "source_revision": "a38e075d8778f73842f261d4cfce0877743b5b22",
    "sha": "042f090b76909dc3c1e757b38c2edee2ed440f90",
    "size": 17010,
}
SHARED = ("0-Fields in Computer Sciences/", "CAREER DEVELOPMENT/", "GitHub & Collaboration/")
PATHS = {
    "DS": ("DATA SCIENCE/",),
    "DE": ("DATA SCIENCE/Data Engineer/", "DATA SCIENCE/Python For Data.md", "DATA SCIENCE/Python For Data V2.md", "DATA SCIENCE/SQL/"),
    "NET": ("NETWORKS/",),
    "FRT_DEV": ("SOFTWARE DEVELOPMENT/FRONTEND/",),
    "BCK_DEV": ("SOFTWARE DEVELOPMENT/BACKEND/",),
    "FS_DEV": ("SOFTWARE DEVELOPMENT/FRONTEND/", "SOFTWARE DEVELOPMENT/BACKEND/"),
    "CYBER": ("CYBERSECURITY/",),
    "CLOUD": ("CLOUD & DEVOPS/",),
    "RESEARCH": ("RESEARCH/",),
}


def natural_key(value):
    return tuple((0, int(part)) if part.isdigit() else (1, part.casefold())
                 for part in re.split(r"(\d+)", value))


def valid_path(value):
    if not isinstance(value, str) or not value or len(value) > 1024:
        return False
    parts = value.split("/")
    return (all(part not in {"", ".", ".."} for part in parts)
            and not any(ord(c) < 32 or c == "\\" for c in value)
            and value.lower().endswith(".md"))


@lru_cache(maxsize=1)
def load_catalog():
    raw = json.loads(Path(__file__).with_name("catalog.json").read_text(encoding="utf-8"))
    if raw["repository"] != REPOSITORY or not re.fullmatch(r"[0-9a-f]{40}", raw["revision"]):
        raise ValueError("Invalid resource catalog source")
    items = []
    seen = set()
    for entry in [*raw["entries"], FOUNDATION_V2]:
        path, size, sha = entry["path"], entry["size"], entry["sha"]
        if not valid_path(path) or path in seen or not isinstance(size, int) or size < 0 or not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise ValueError("Invalid resource catalog entry")
        seen.add(path)
        p = PurePosixPath(path)
        if len(p.parts) < 2:  # Repository root README is not a lesson.
            continue
        title = p.stem if p.stem.casefold() != "readme" else p.parent.name + " — Overview"
        group = " / ".join(p.parts[:-1])
        source_path = entry.get("source_path", path)
        source_revision = entry.get("source_revision", raw["revision"])
        if not valid_path(source_path) or not re.fullmatch(r"[0-9a-f]{40}", source_revision):
            raise ValueError("Invalid supplemental source")
        items.append({
            "path": path, "source_path": source_path, "source_revision": source_revision, "title": title, "group": group, "sha": sha, "size": size,
            "key": hashlib.sha256(path.encode("utf-8")).hexdigest(),
            "available": size > 1,
            "url": f"{ROOT}/blob/{source_revision}/{quote(source_path, safe='/')}",
            "shared": path.startswith(SHARED),
        })
    return raw["revision"], tuple(sorted(items, key=lambda item: natural_key(item["path"])))


def resource_catalog(study_path, query="", scope="department", *, all_departments=False):
    revision, items = load_catalog()
    prefixes = PATHS.get(study_path, ())
    department = [item for item in items if not item["shared"] and (all_departments or item["path"].startswith(prefixes))]
    shared = [item for item in items if item["shared"]]
    selected = shared if scope == "shared" else department
    query = query.strip()[:120].casefold()
    filtered = [item for item in selected if not query or all(word in item["path"].casefold() for word in query.split())]
    grouped = defaultdict(list)
    for item in filtered:
        grouped[item["group"]].append(item)
    return {
        "revision": revision, "source_url": f"{ROOT}/tree/{revision}",
        "department_name": "All departments" if all_departments else DEPARTMENTS.get(study_path, "Unassigned study path"),
        "department_available": sum(item["available"] for item in department),
        "department_drafts": sum(not item["available"] for item in department),
        "shared_available": sum(item["available"] for item in shared),
        "groups": [{"name": group, "items": resources} for group, resources in grouped.items()],
        "query": query, "scope": scope,
        "available_count": sum(item["available"] for item in filtered),
        "draft_count": sum(not item["available"] for item in filtered),
    }


def dashboard_resources(study_path):
    return [item for group in resource_catalog(study_path)["groups"]
            for item in group["items"] if item["available"]][:5]


def available_items(study_path=None, *, administrator=False):
    revision, items = load_catalog()
    return revision, [item for item in items if item["available"] and
                      (administrator or item["shared"] or item["path"].startswith(PATHS.get(study_path, ())))]


def find_lesson(key, study_path=None, *, administrator=False):
    revision, items = available_items(study_path, administrator=administrator)
    return revision, next((item for item in items if item["key"] == key), None)
