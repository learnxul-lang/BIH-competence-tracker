"""Public guided experiments and formative predictions; no assessment identity."""
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).with_name("fed101_content")


@lru_cache(maxsize=1)
def interactive_catalogue():
    raw = (ROOT / "studio_v23.json").read_bytes()
    manifest = json.loads((ROOT / "studio_v23_manifest.json").read_text())
    curriculum_raw = (ROOT / "curriculum.json").read_bytes()
    curriculum = json.loads(curriculum_raw)
    data = json.loads(raw)
    units = data["units"]
    if (hashlib.sha256(raw).hexdigest() != manifest["sha256"]
            or hashlib.sha256(curriculum_raw).hexdigest() != manifest["curriculum_sha256"]
            or data["version"] != manifest["version"]
            or data["assessment_contract"] != curriculum["version"]
            or manifest["assessment_contract"] != curriculum["version"]
            or set(units) != {row["code"] for row in curriculum["units"]}
            or len(units) != 22):
        raise ValueError("Invalid FED101 interactive edition")
    count = 0
    for code, unit in units.items():
        prediction = unit["prediction"]
        if (not unit["idea"] or not prediction["question"] or not prediction["explanation"]
                or len(prediction["options"]) != 3 or prediction["correct"] not in range(3)):
            raise ValueError("Invalid FED101 prediction")
        mode = "css" if code.startswith("C") else "js" if code.startswith("J") else None
        studio = unit.get("studio")
        if mode:
            if not studio or studio["mode"] != mode or len(studio["experiments"]) != 2:
                raise ValueError("Missing dedicated FED101 studio")
            for exp in studio["experiments"]:
                if (not all(exp[key] for key in ("title", "task", "expected", "html", "css"))
                        or len(exp["html"]) > 6000 or len(exp["css"]) > 4000 or len(exp["js"]) > 6000
                        or (mode == "css" and (exp["js"] or not exp["controls"]))
                        or (mode == "js" and (not exp["js"] or exp["controls"]))):
                    raise ValueError("Invalid FED101 studio experiment")
                for control in exp["controls"]:
                    var = control["var"]
                    kind = control["kind"]
                    if not re.fullmatch(r"--[a-z][a-z0-9-]*", var) or not re.search(
                            re.escape(var) + r"\s*:", exp["css"]):
                        raise ValueError("Invalid CSS variable")
                    if kind == "range":
                        valid = control["min"] <= control["value"] <= control["max"] and control["step"] > 0 and control["unit"] in {"px", "vw", "ms"}
                    elif kind == "color":
                        valid = bool(re.fullmatch(r"#[0-9a-fA-F]{6}", control["value"]))
                    elif kind == "choice":
                        valid = control["value"] in control["options"] and all(re.fullmatch(r"[a-z-]+", value) for value in control["options"])
                    else:
                        valid = False
                    if not valid:
                        raise ValueError("Invalid CSS control")
                count += 1
        elif studio:
            raise ValueError("Unexpected FED101 studio")
        if unit.get("activity") != {"W00": "web", "G01": "git", "P01": "capstone"}.get(code):
            raise ValueError("Invalid special activity")
    if count != manifest["experiments"] or count != 26:
        raise ValueError("Incomplete FED101 experiments")
    return data
