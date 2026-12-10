"""Teaching-only material. Assessment contracts and immutable activity keys stay unchanged."""
import json
from functools import lru_cache
from pathlib import Path

@lru_cache(maxsize=1)
def teaching_notes():
    return json.loads(Path(__file__).with_name("foundation_teaching.json").read_text(encoding="utf-8"))

def for_unit(unit):
    if unit["kind"] != "lab":
        return None
    return teaching_notes()[unit["id"]]
