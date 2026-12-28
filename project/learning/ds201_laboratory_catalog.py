"""Versioned DS201 lab development catalogue; specifications only.

No Django view, runtime execution, persistence, scoring, eligibility or public
assessment activation. The existing teaching curriculum remains unchanged.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERSION = "2.0.1"
COUNTS = (6,7,7,8,8,8,10,7)

def _read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))

def catalogue():
    """Return a fresh in-memory development catalogue (not an assessment API)."""
    return _read("ds201_laboratory_catalog_v2_0_1.json")

def pilot_specifications():
    """Learner-safe fixed practice fixtures, not official or private answer cases."""
    return _read("ds201_module00_laboratory_pilot_v2_0_1.json")

def validate_catalogue():
    catalog = catalogue()
    pilot = pilot_specifications()
    if catalog["schema_version"] != VERSION or pilot["schema_version"] != VERSION:
        raise ValueError("Lab specification version mismatch")
    if catalog["curriculum_version"] != "1.7" or pilot["course"] != "DS201":
        raise ValueError("Unexpected curriculum or course")
    if catalog["assessment_state"] != "not_active" or pilot["assessment_state"] != "not_active":
        raise ValueError("Catalogue is not an activation mechanism")
    expected=[]
    expected_versions=["1.0","1.1","1.2","1.3","1.4","1.5","1.6","1.7"]
    for m,count in enumerate(COUNTS):
        path="ds201_public.json" if m==0 else f"ds201_module{m:02}_public.json"
        source=_read(path)
        if len(source["labs"])!=count or source["version"]!=expected_versions[m]:
            raise ValueError("Curriculum version/count drift")
        for i,(legacy,title,competence) in enumerate(source["labs"],1):
            expected.append(dict(id=f"DS201-LAB-{m:02}.{i:02}",legacy_label=legacy,module=m,
                title=title,competence=competence,source_version=source["version"],
                state="pilot_specified" if m==0 else "planned"))
    if catalog["labs"]!=expected:
        raise ValueError("Catalogue does not match V1.7 source")
    rubric=pilot["practice_rubric"]
    if len(rubric)!=4 or len({r["key"] for r in rubric})!=4 or any(type(r["maximum"]) is not int or r["maximum"]<=0 for r in rubric) or sum(r["maximum"] for r in rubric)!=10:
        raise ValueError("Invalid proposed practice rubric")
    if [p["id"] for p in pilot["labs"]]!=[r["id"] for r in expected if r["module"]==0]:
        raise ValueError("Module 00 pilot coverage mismatch")
    for p in pilot["labs"]:
        if type(p["minutes"]) is not int or not 15<=p["minutes"]<=120 or not p["scenario"].strip() or not p["fixture"]:
            raise ValueError("Incomplete pilot specification")
        for key in ("tasks","deliverables","validation"):
            if not isinstance(p[key],list) or not p[key] or not all(isinstance(x,str) and x.strip() for x in p[key]):
                raise ValueError("Incomplete pilot evidence requirements")
    return {"total":len(expected),"pilot_specified":len(pilot["labs"]),"planned":len(expected)-len(pilot["labs"]),"activated":0}
