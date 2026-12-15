"""Read-only presentation model for the adaptive career roadmap."""
from django.urls import reverse
from .foundation_v3 import snapshot, curriculum
from users.access import unrestricted_learning
from users.forms import User_Registration_Form


def foundation_modules(user, gate, rows=None):
    if not gate:
        return []
    rows = snapshot(user) if rows is None else rows
    opened = [row for row in rows if row["unlocked"]]
    current = next((row for row in opened if not row["complete"]), None)
    current = current or (opened[-1] if opened else None)
    modules = []
    for number, title in enumerate([*curriculum()["phases"], "Final capstone"], 1):
        members = [row for row in rows if row["phase"] == number]
        units = []
        for row in members:
            record = row["record"]
            submitted = bool(record and record.status == "submitted")
            lab = row["kind"] == "lab"
            if not row["unlocked"]:
                status = "Locked"
            elif row["complete"]:
                status = "Lab submitted" if lab else "Passed"
            elif submitted:
                status = "Awaiting grade" if row["mark"] is None else "Reassessment required"
            elif row["progress"] or record:
                status = "In progress"
            else:
                status = "Available"
            units.append({
                "title": row["title"], "kind": "Practical lab" if lab else "Phase assessment" if row["kind"] == "phase" else "Final capstone",
                "status": status, "mark": row["mark"], "mastered": row["mastered"] if lab else None,
                "url": reverse("learning:foundation_v3", args=[row["key"]]) if row["unlocked"] else None,
                "current": bool(current and row["key"] == current["key"]),
                "key": row["key"],
            })
        modules.append({"title": title, "number": number, "units": units,
                        "done": sum(row["complete"] for row in members), "total": len(members),
                        "open": any(unit["current"] for unit in units)})
    return modules


def decorate_roadmap(context, user, profile):
    context["level_name"] = "All levels · Superadmin access" if unrestricted_learning(user) else dict(User_Registration_Form.LEVELS).get(profile.level, "Not assigned")
    gate = context.get("foundation_gate")
    from .foundation_expanded import module_zero_links
    context["module_zero_links"] = module_zero_links() if gate else []
    context["foundation_modules"] = foundation_modules(user, gate)
    from .course_contents import course_contents
    context["unified_course_contents"] = course_contents(context["foundation_modules"], context["module_zero_links"]) if gate else []
    context["foundation_url"] = reverse("learning:foundation_v3_home") if gate else None
    # Published and unlocked only: source links and withheld entries are never counted as progress.
    for group in context["groups"]:
        eligible = [item for item in group["items"] if item["review_status"] == "published" and not item["foundation_locked"]]
        group["published_count"] = len(eligible)
        group["completed_count"] = sum(bool(item["personal"] and item["personal"].progress == "completed") for item in eligible)
        group["locked_count"] = sum(item["foundation_locked"] for item in group["items"])
        group["resource_count"] = len(group["items"])
    groups = context["groups"]
    eligible = [item for group in groups for item in group["items"] if item["review_status"] == "published" and not item["foundation_locked"]]
    unfinished = [item for item in eligible if not item["personal"] or item["personal"].progress != "completed"]
    in_progress = [item for item in unfinished if item["personal"] and item["personal"].progress == "in_progress"]
    context["roadmap_resume"] = max(in_progress, key=lambda item: item["personal"].updated_at) if in_progress else next(iter(unfinished), None)
    context["roadmap_published"] = len(eligible)
    context["roadmap_completed"] = sum(group["completed_count"] for group in groups)
    return context

# Stable display order; official labels and membership come from the catalogue.
DEPARTMENT_ORDER = ("CYBER", "DS", "DE", "FRT_DEV", "BCK_DEV", "FS_DEV", "CLOUD", "NET", "RESEARCH")


def department_cards(context, study_path, all_departments):
    """Group already authorised, reviewed and filtered resources for display only.

    Overlapping catalogue paths are intentional (e.g. full-stack includes
    front-end and back-end). Keep global progress on the original unique items.
    """
    from .catalog import DEPARTMENTS, PATHS
    if context["scope"] != "department":
        return [], []
    codes = DEPARTMENT_ORDER if all_departments else (
        (study_path,) if study_path in DEPARTMENTS else ()
    )
    cards = []
    assigned = set()
    for code in codes:
        sections = []
        for group in context["groups"]:
            items = [item for item in group["items"] if item["path"].startswith(PATHS[code])]
            if not items:
                continue
            assigned.update(item["key"] for item in items)
            parts = group["name"].split(" / ")
            # Remove only the enclosing department folder(s), never the topic.
            skip = 2 if code in {"FRT_DEV", "BCK_DEV"} else 1
            label = " / ".join(parts[skip:]) or "General"
            sections.append({"label": label, "items": items})
        if context["query"] and not sections:
            continue
        items = [item for section in sections for item in section["items"]]
        eligible = [item for item in items if item["review_status"] == "published" and not item["foundation_locked"]]
        cards.append({"code": code, "label": DEPARTMENTS[code], "sections": sections,
                      "resource_count": len(items), "published_count": len(eligible),
                      "completed_count": sum(bool(item["personal"] and item["personal"].progress == "completed") for item in eligible),
                      "locked_count": sum(item["foundation_locked"] for item in items)})
    # Do not silently discard a future source folder without a department mapping.
    # This is an admin-only disclosure, not a tenth department.
    unassigned = []
    if all_departments:
        for group in context["groups"]:
            items = [item for item in group["items"] if item["key"] not in assigned]
            if items:
                unassigned.append({"label": group["name"], "items": items})
    return cards, unassigned
