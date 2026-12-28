"""Separately versioned HTML Studio starter catalogue; never used for grades."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).with_name("fed101_content")
CODES = {f"H{i:02d}" for i in range(1, 7)}
FOCUS = {"tree", "structure", "forms", "accessibility", "metadata", "readiness"}


@lru_cache(maxsize=1)
def studio_catalogue():
    raw = (ROOT / "html_studio.json").read_bytes()
    manifest = json.loads((ROOT / "html_studio_manifest.json").read_text(encoding="utf-8"))
    data = json.loads(raw)
    units = data["units"]
    if (hashlib.sha256(raw).hexdigest() != manifest["sha256"]
            or data["studio_version"] != manifest["version"]
            or set(units) != CODES or len(units) != manifest["units"]
            or sum(len(u["experiments"]) for u in units.values()) != manifest["experiments"]):
        raise ValueError("Invalid FED101 HTML Studio catalogue")
    for unit in units.values():
        if unit["focus"] not in FOCUS or len(unit["experiments"]) != 3 or not unit["snippets"]:
            raise ValueError("Incomplete HTML Studio unit")
        if any(not e["source"].startswith("<!DOCTYPE html>") or len(e["source"]) > 12000
               for e in unit["experiments"]):
            raise ValueError("Invalid HTML Studio starter")
    return data
