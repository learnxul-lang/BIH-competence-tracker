"""Teaching-only material. Assessment contracts and immutable activity keys stay unchanged."""
import json
import re
from functools import lru_cache
from pathlib import Path

@lru_cache(maxsize=1)
def teaching_notes():
    return json.loads(Path(__file__).with_name("foundation_teaching.json").read_text(encoding="utf-8"))

def for_unit(unit):
    if unit["kind"] != "lab":
        return None
    return teaching_notes()[unit["id"]]


@lru_cache(maxsize=1)
def guided_examples():
    return json.loads(Path(__file__).with_name("foundation_guided.json").read_text(encoding="utf-8"))

@lru_cache(maxsize=1)
def video_resources():
    return json.loads(Path(__file__).with_name("foundation_videos.json").read_text(encoding="utf-8"))

def companion_videos(unit):
    if unit["kind"] != "lab":
        return []
    groups=video_resources()
    phase=unit["phase"]
    # Source labels and exact video IDs from the earlier approved learning resource.
    # These are suggested topics to locate, not verified chapter ranges.
    names={1:("python",),2:("numpy",),3:("pandas",),4:("pandas",),
           5:("plot",),6:("python",)}[phase]
    if unit["id"] in {"20","23","25","29","30","31","32","33","34"}:
        names=tuple(dict.fromkeys((*names,"python")))
    return [{**video,"url":"https://www.youtube.com/watch?v="+video["id"]}
            for name in names for video in groups[name] if re.fullmatch(r"[A-Za-z0-9_-]{11}", video["id"])]

def guided_for_unit(unit):
    if unit["kind"] != "lab":
        return None
    return guided_examples()[unit["id"]]
