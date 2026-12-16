"""Read-only V5 review material. Never imported by the official marking engine."""
from functools import lru_cache
import json
from pathlib import Path

ROOT = Path(__file__).with_name("curriculum_v5")

@lru_cache(maxsize=1)
def core_review():
    data = json.loads((ROOT / "core_review.json").read_text(encoding="utf-8"))
    if data["status"] != "proposed-not-graded":
        raise ValueError("V5 material must remain ungraded")
    rows = data["units"]
    if {r["unit"] for r in rows} != {f"lab-{i:02}" for i in range(1, 35)} or len(rows) != 34:
        raise ValueError("Incomplete V5 review catalogue")
    return {r["unit"]: r for r in rows}

def practice_review(unit_key):
    row = core_review().get(unit_key)
    return row["practice"] if row else []

def proposed_lab(unit_key):
    return core_review().get(unit_key)

@lru_cache(maxsize=1)
def teaching_depth():
    rows = json.loads((ROOT / "teaching_depth.json").read_text(encoding="utf-8"))
    return {row["key"]: row for row in rows}

def depth_note(key):
    from django.template.loader import render_to_string
    from django.utils.safestring import mark_safe
    row = teaching_depth().get(key)
    if not row:
        return None
    return {"id": "depth-" + key, "title": row["title"],
            "body": mark_safe(render_to_string("foundation_depth_note.html", {"depth": row}))}

@lru_cache(maxsize=1)
def professional_review():
    data = json.loads((ROOT / "professional_review.json").read_text(encoding="utf-8"))
    if data["status"] != "proposed-not-graded":
        raise ValueError("V5 material must remain ungraded")
    return data

def professional_lab_review(key):
    data = professional_review()
    return next((r for r in data["labs"] + data["sql_labs"] if r["id"] == key), None)
