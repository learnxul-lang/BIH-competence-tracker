"""Simple-English public teaching and visual examples, not assessment material."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).with_name("fed101_content")
ROLES = {"wide", "full", "tile", "half", "side", "action", "error", "success", "focus", "muted"}
KINDS = {"flow", "tree", "wireframe", "bars", "table"}


def _words(*values):
    return all(isinstance(value, str) and value.strip() for value in values)


def _validate_state(kind, state):
    if not _words(state["label"], state["explanation"]) or not state["items"]:
        raise ValueError("Empty FED101 visual state")
    for item in state["items"]:
        if kind == "flow":
            valid = len(item) == 2 and _words(*item)
        elif kind == "tree":
            valid = len(item) == 3 and type(item[0]) is int and 0 <= item[0] <= 3 and _words(*item[1:])
        elif kind == "wireframe":
            valid = (state.get("layout") in {"one", "two", "three"}
                     and len(item) == 3 and item[0] in ROLES and _words(*item[1:]))
        elif kind == "bars":
            maximum = state["maximum"]
            valid = (len(item) == 2 and _words(item[0]) and type(maximum) is int
                     and maximum > 0 and type(item[1]) is int and 0 <= item[1] <= maximum)
        elif kind == "table":
            columns = state["columns"]
            valid = 2 <= len(columns) <= 4 and len(item) == len(columns) and _words(*columns, *item)
        else:
            valid = False
        if not valid:
            raise ValueError("Invalid FED101 visual item")


@lru_cache(maxsize=1)
def clarity_catalogue():
    raw = (ROOT / "clarity_v22.json").read_bytes()
    manifest = json.loads((ROOT / "clarity_v22_manifest.json").read_text(encoding="utf-8"))
    base = (ROOT / "curriculum.json").read_bytes()
    data = json.loads(raw)
    curriculum = json.loads(base)
    units = data["units"]
    if (hashlib.sha256(raw).hexdigest() != manifest["sha256"]
            or hashlib.sha256(base).hexdigest() != manifest["curriculum_sha256"]
            or data["version"] != manifest["version"]
            or data["assessment_contract"] != curriculum["version"]
            or data["assessment_contract"] != manifest["assessment_contract"]
            or len(units) != manifest["units"]
            or set(units) != {row["code"] for row in curriculum["units"]}):
        raise ValueError("Invalid FED101 clarity overlay")
    visual_count = 0
    for unit in units.values():
        if (not _words(unit["summary"], unit["example"], unit["check"]["question"], unit["check"]["answer"])
                or len(unit["sections"]) < 2 or len(unit["terms"]) < 3 or len(unit["visuals"]) != 2):
            raise ValueError("Incomplete FED101 clarity lesson")
        for section in unit["sections"]:
            if not section["paragraphs"] or not _words(section["title"], *section["paragraphs"]):
                raise ValueError("Empty FED101 clarity section")
        for term in unit["terms"]:
            if not _words(term["term"], term["definition"]):
                raise ValueError("Empty FED101 key term")
        for index, visual in enumerate(unit["visuals"]):
            count = len(visual["states"])
            if (visual["kind"] not in KINDS or not _words(visual["title"], visual["prompt"])
                    or (index == 0 and count != 1) or (index == 1 and not 2 <= count <= 4)):
                raise ValueError("Invalid FED101 clarity visual")
            for state in visual["states"]:
                _validate_state(visual["kind"], state)
            visual_count += 1
    if visual_count != manifest["visuals"]:
        raise ValueError("Invalid FED101 visual count")
    return data
