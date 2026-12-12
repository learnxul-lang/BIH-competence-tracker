"""Read-only presentation model for the adaptive career roadmap."""
from django.urls import reverse
from .foundation_v3 import snapshot, curriculum
from users.access import unrestricted_learning
from users.forms import User_Registration_Form


def foundation_modules(user, gate):
    if not gate:
        return []
    rows = snapshot(user)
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
    context["foundation_modules"] = foundation_modules(user, gate)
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
