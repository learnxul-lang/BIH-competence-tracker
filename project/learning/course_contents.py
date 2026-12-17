"""Presentation-only course outline. Official unit identities and gates are unchanged."""
from django.urls import reverse

MODULES = (
    ("Introduction to Data", ()),
    ("Python Programming", ()),
    ("Numerical Computing — NumPy", ()),
    ("Data Manipulation — Pandas", ()),
    ("Data Quality and Integration", ("df004",)),
    ("Visualization and Analysis", ()),
    ("Reliable Data Practices", ("df002", "df003")),
    ("Relational Databases and SQL", ("df001",)),
    ("Applied and Inferential Statistics", ("df005",)),
    ("Data Engineering and Cloud Infrastructure", ("df006", "df008")),
    ("Business Intelligence and Data Storytelling", ("df007", "df009")),
    ("Professional Data+ Preparation", ("df010",)),
)


def course_contents(official_modules, introductory_links, current_key=None, *, guest=False):
    """Combine existing assessed units and intact read-only teaching routes.
    
    Only the display order changes. Neither module numbers nor teaching links
    participate in progression, grades, assessment counts or completion.
    """
    from .df_professional import links
    from .foundation_expanded import setup_links, project_links, preparatory_links, SETUP_KEY, PROJECT_TOPICS
    teaching = {row["key"]: row for row in links()}
    if guest:
        for key, row in teaching.items():
            row["url"] = reverse("public_learning:guest_professional", args=[key])
            row.pop("activities_url", None)
        def guest_topics(keys):
            return [{**row, "url": reverse("public_learning:guest_topic", args=[row["key"]])}
                    for row in preparatory_links(keys, member=False)]
    assessed = {module["number"]: module for module in official_modules}
    result = []
    for number, (title, keys) in enumerate(MODULES):
        existing = assessed.get(number) if 1 <= number <= 6 else None
        units = list(existing["units"]) if existing else []
        if number == 0:
            units = [{**link, "status": "Learning notes", "teaching": True}
                     for link in introductory_links]
        if number == 1:
            units = (guest_topics((SETUP_KEY,)) if guest else setup_links()) + units
        if number == 11:
            # Retain the original Lab 34 access gate on moved project material.
            unlocked = any(row["key"] == "lab-34" and row.get("url")
                           for row in assessed[6]["units"])
            units = (guest_topics(PROJECT_TOPICS) if guest else
                     [{**row, "url": row["url"] if unlocked else None,
                       "status": "Learning notes" if unlocked else "Locked"}
                      for row in project_links()]) + units
        units.extend({**teaching[key], "status": "Learning notes", "teaching": True}
                     for key in keys)
        result.append({
            "number": f"{number:02}", "title": f"Module {number:02} — {title}",
            "display_title": title,
            "units": units, "done": existing["done"] if existing else 0,
            "total": existing["total"] if existing else 0,
            "open": any(current_key and item.get("key") == current_key for item in units),
            "capstone": False,
        })
    capstone = assessed[7]
    result.append({
        "number": "capstone", "title": "Final Capstone Assessment",
        "display_title": "Final Capstone Assessment",
        "units": list(capstone["units"]), "done": capstone["done"],
        "total": capstone["total"],
        "open": current_key == "capstone", "capstone": True,
    })
    return result


def adjacent_lessons(modules, key):
    """Return adjacent curriculum entries without turning locked units into links."""
    units = [row for module in modules for row in module["units"]]
    index = next(i for i, row in enumerate(units) if row.get("key") == key)
    return (units[index-1] if index else None,
            units[index+1] if index+1 < len(units) else None)
