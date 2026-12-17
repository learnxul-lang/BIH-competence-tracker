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

@lru_cache(maxsize=1)
def executable_core_contracts():
    """Content-addressed review suite, deliberately separate from official V3."""
    import hashlib
    from .python_assessment import validate_cases
    result = {}
    for suffix in ("a", "b"):
        raw = (ROOT / f"core_contracts_{suffix}.json").read_bytes()
        pack = json.loads(raw)
        if pack["version"] != "cdf-v5-core-review-1" or pack["status"] != "advisory-review":
            raise ValueError("Invalid executable review pack")
        for row in pack["contracts"]:
            key = row["unit"]
            if key in result:
                raise ValueError("Duplicate review contract")
            cases = validate_cases(json.dumps(row["cases"]))
            review = validate_cases(json.dumps(row["review_cases"]))
            if len(cases) != 3 or len(review) != 1 or any(c["function"] != row["function"] for c in cases+review):
                raise ValueError("Invalid executable review fixtures")
            revision = hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=True).encode()).hexdigest()
            result[key] = {**row, "revision": revision, "version": pack["version"]}
    if set(result) != set(core_review()):
        raise ValueError("Missing core review contracts")
    return result

def executable_core_preview(key):
    row = executable_core_contracts().get(key)
    if not row:
        return None
    return {k: v for k,v in row.items() if k != "review_cases"}

@lru_cache(maxsize=1)
def mastery_transfer_bank():
    pack = json.loads((ROOT / "mastery_transfer.json").read_text(encoding="utf-8"))
    if pack["status"] != "formative-review" or len(pack["items"]) != 34:
        raise ValueError("Invalid supplementary transfer pack")
    return {item["unit"]: item for item in pack["items"]}

def mastery_transfer_preview(key):
    item = mastery_transfer_bank().get(key)
    if not item:
        return None
    # Keep optional transfer questions out of the persisted original mastery bank.
    import random
    choices = list(item["choices"])
    random.SystemRandom().shuffle(choices)
    return {**item, "choices": choices}

@lru_cache(maxsize=1)
def executable_professional_contracts():
    import hashlib
    from .python_assessment import validate_cases
    result = {}
    for suffix in ("a", "b"):
        pack = json.loads((ROOT / f"professional_contracts_{suffix}.json").read_text(encoding="utf-8"))
        if pack["version"] != "cdf-v5-professional-review-1" or pack["status"] != "advisory-review":
            raise ValueError("Invalid professional executable pack")
        for row in pack["contracts"]:
            key = row["unit"]
            cases = validate_cases(json.dumps(row["cases"]))
            if key in result or len(cases) < 2 or any(c["function"] != row["function"] for c in cases):
                raise ValueError("Invalid professional fixtures")
            revision = hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=True).encode()).hexdigest()
            result[key] = {**row, "revision": revision, "version": pack["version"]}
    if set(result) != {r["id"] for r in professional_review()["labs"]}:
        raise ValueError("Missing professional executable contracts")
    return result

@lru_cache(maxsize=1)
def executable_sql_contracts():
    import hashlib
    from .python_assessment import validate_cases, validate_sql_cases
    pack = json.loads((ROOT / "sql_contracts.json").read_text(encoding="utf-8"))
    if pack["version"] != "cdf-v5-sql-review-1" or pack["status"] != "advisory-review":
        raise ValueError("Invalid SQL executable pack")
    rows = {}
    for row in pack["contracts"]:
        key = row["unit"]
        if row["language"] not in {"sql","python"} or key in rows:
            raise ValueError("Invalid SQL review contract")
        validator = validate_sql_cases if row["language"] == "sql" else validate_cases
        cases = validator(json.dumps(row["cases"]))
        if len(cases) != 2:
            raise ValueError("Invalid SQL review case count")
        revision = hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=True).encode()).hexdigest()
        rows[key] = {**row, "version":pack["version"], "revision":revision}
    if set(rows) != {r["id"] for r in professional_review()["sql_labs"]}:
        raise ValueError("Incomplete SQL review")
    return rows
