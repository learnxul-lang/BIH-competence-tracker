"""Versioned CDF gateway policy. Does not change legacy qualification."""
VERSION = "cdf-gateway-v1.0"
SECTIONS = (
    ("A", "Foundational theory", 20, 12, 45),
    ("B", "Practical examination", 35, 21, 120),
    ("C", "Integrated capstone project", 30, 18, 10080),
    ("D", "Technical defence and live modification", 15, 9, 30),
)
PASS_MARK = 75
CORE_PASS_MARK = 65

def qualification(marks, prerequisites_verified):
    """Only call with independently verified official marks, never POST data."""
    maxima = {key: maximum for key, _, maximum, _, _ in SECTIONS}
    if not isinstance(marks, dict) or set(marks) - set(maxima):
        raise ValueError("Unknown section.")
    for key, value in marks.items():
        if type(value) is not int or not 0 <= value <= maxima[key]:
            raise ValueError("Invalid section mark.")
    complete = set(marks) == set(maxima)
    total = sum(marks.values())
    section_pass = {key: marks.get(key, -1) >= minimum
                    for key, _, _, minimum, _ in SECTIONS}
    return {"total": total, "complete": complete, "section_pass": section_pass,
            "passed": bool(prerequisites_verified is True and complete and
                           total >= PASS_MARK and all(section_pass.values()))}

def eligibility_from_rows(rows):
    """Evaluate official V3 snapshots, not self-reported or browser scores."""
    labs = [r for r in rows if r["kind"] == "lab"]
    phases = [r for r in rows if r["kind"] == "phase"]
    def verified(row):
        mark = row.get("mark")
        record = row.get("record")
        return (record is not None and record.status == "submitted" and
                type(mark) is int and CORE_PASS_MARK <= mark <= 100)
    mastered = sum(r.get("mastered") is True for r in labs)
    passed_labs = sum(verified(r) for r in labs)
    passed_phases = sum(verified(r) for r in phases)
    # V1 capstone replaces the old capstone for this new gateway only.
    expected_labs = {f"lab-{i:02}" for i in range(1, 35)}
    expected_phases = {f"phase-{i}" for i in range(1, 7)}
    valid = (len(labs) == 34 and len(phases) == 6 and
             {r["key"] for r in labs} == expected_labs and
             {r["key"] for r in phases} == expected_phases)
    return {"mastered": mastered, "labs_passed": passed_labs,
            "phases_passed": passed_phases,
            "eligible": bool(valid and mastered == 34 and passed_labs == 34 and passed_phases == 6)}

def eligibility(user):
    from .foundation_v3 import snapshot
    return eligibility_from_rows(snapshot(user))
