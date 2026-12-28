"""Public teaching overlay; deliberately independent of assessment identity."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).with_name("fed101_content")
KINDS = {"scenario", "form", "box", "layout", "logic", "search"}


@lru_cache(maxsize=1)
def teaching_catalogue():
    raw = (ROOT / "teaching_v2.json").read_bytes()
    manifest = json.loads((ROOT / "teaching_v2_manifest.json").read_text(encoding="utf-8"))
    base = (ROOT / "curriculum.json").read_bytes()
    data = json.loads(raw)
    units = data["units"]
    if (hashlib.sha256(raw).hexdigest() != manifest["sha256"]
            or hashlib.sha256(base).hexdigest() != manifest["curriculum_sha256"]
            or data["teaching_version"] != manifest["version"]
            or data["assessment_contract"] != manifest["assessment_contract"]
            or len(units) != manifest["units"]
            or set(units) != {row["code"] for row in json.loads(base)["units"]}):
        raise ValueError("Invalid FED101 teaching overlay")
    for unit in units.values():
        visual = unit["visual"]
        if (not unit["sections"] or not unit["terms"] or not unit["worked"]["steps"]
                or visual["kind"] not in KINDS):
            raise ValueError("Incomplete FED101 teaching unit")
        if visual["kind"] == "scenario":
            if len(visual["states"]) < 3 or any(not state["nodes"] for state in visual["states"]):
                raise ValueError("Incomplete FED101 scenario")
        elif not visual["fallback"]:
            raise ValueError("Missing accessible FED101 model explanation")
    return data
