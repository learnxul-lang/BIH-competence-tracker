"""Render the approved V4 teaching catalogue inside the unchanged V3 workflow."""
import re
from django.utils.safestring import mark_safe
from .public_learning import catalogue, enabled, published_lessons, MODULE_LINKS
from .public_demos import demos_for
from .reader import render_lesson
from .data_format_addendum import insert_addendum

# Stable official unit keys mapped to pinned V4 teaching IDs.
UNIT_LESSONS = {
    "lab-01": [
        "v4-00-data-and-information",
        "v4-00-quantitative-and-qualitative-data",
        "v4-00-structure-sources-and-observations",
        "v4-01-setup-and-first-program",
        "v4-01-variables-and-types"
    ],
    "lab-02": [
        "v4-01-arithmetic-and-comparisons"
    ],
    "lab-03": [
        "v4-01-conditions-and-logical-operators"
    ],
    "lab-04": [
        "v4-01-loops-and-comprehensions"
    ],
    "lab-05": [
        "v4-01-collections"
    ],
    "lab-06": [
        "v4-01-collections"
    ],
    "lab-07": [
        "v4-01-functions-modules-and-classes",
        "v4-01-exceptions-and-validation"
    ],
    "lab-08": [
        "v4-01-conditions-and-logical-operators",
        "v4-01-loops-and-comprehensions",
        "v4-01-functions-modules-and-classes",
        "v4-01-exceptions-and-validation"
    ],
    "lab-09": [
        "v4-02-arrays-and-vectorisation",
        "v4-02-dimensions-and-properties"
    ],
    "lab-10": [
        "v4-02-indexing-slicing-and-filtering"
    ],
    "lab-11": [
        "v4-02-broadcasting"
    ],
    "lab-12": [
        "v4-02-aggregation-and-statistics"
    ],
    "lab-13": [
        "v4-02-dimensions-and-properties",
        "v4-02-aggregation-and-statistics"
    ],
    "lab-14": [
        "v4-03-series-and-dataframes"
    ],
    "lab-15": [
        "v4-03-loading-and-inspecting-data"
    ],
    "lab-16": [
        "v4-03-loading-and-inspecting-data",
        "v4-04-data-cleaning"
    ],
    "lab-17": [
        "v4-03-selection-filtering-and-sorting"
    ],
    "lab-18": [
        "v4-03-derived-columns-and-grouping"
    ],
    "lab-19": [
        "v4-03-derived-columns-and-grouping"
    ],
    "lab-20": [
        "v4-04-data-cleaning",
        "v4-04-types-dates-and-valid-ranges"
    ],
    "lab-21": [
        "v4-04-missing-values"
    ],
    "lab-22": [
        "v4-04-duplicates-and-inconsistent-categories"
    ],
    "lab-23": [
        "v4-04-duplicates-and-inconsistent-categories",
        "v4-04-types-dates-and-valid-ranges"
    ],
    "lab-24": [
        "v4-05-keys-and-cardinality",
        "v4-05-merging",
        "v4-05-concatenation"
    ],
    "lab-25": [
        "v4-04-data-cleaning",
        "v4-04-missing-values",
        "v4-04-duplicates-and-inconsistent-categories",
        "v4-04-types-dates-and-valid-ranges",
        "v4-04-preserve-raw-data-and-document-decisions"
    ],
    "lab-26": [
        "v4-06-data-visualisation",
        "v4-06-bar-and-line-charts",
        "v4-06-honest-charts-and-saving-figures"
    ],
    "lab-27": [
        "v4-06-histograms"
    ],
    "lab-28": [
        "v4-06-scatter-pie-and-box-plots",
        "v4-07-correlation"
    ],
    "lab-29": [
        "v4-07-exploratory-data-analysis",
        "v4-07-descriptive-statistics",
        "v4-07-univariate-bivariate-and-multivariate-analysis",
        "v4-07-correlation",
        "v4-07-quartiles-and-outliers"
    ],
    "lab-30": [
        "v4-07-communicating-findings",
        "v4-06-honest-charts-and-saving-figures"
    ],
    "lab-31": [
        "v4-08-validation-and-documentation",
        "v4-08-rules-and-testing"
    ],
    "lab-32": [
        "v4-08-rules-and-testing"
    ],
    "lab-33": [
        "v4-08-reproducibility"
    ],
    "lab-34": [
        "v4-08-validation-and-documentation",
        "v4-08-reproducibility",
        "v4-09-integrated-data-investigation"
    ]
}

from .v22_source import EXTRAS, source_enabled, source_section, private_pack


def expanded_notes(unit_key, *, member=True):
    if not enabled():
        return []
    ids = UNIT_LESSONS.get(unit_key, ())
    approved = {row["id"]: row for row in published_lessons()}
    revision = catalogue()["source_revision"]
    result = []
    use_source = source_enabled()
    if use_source and unit_key == "lab-01" and ids and all(k in approved for k in ids):
        overview = source_section("source-overview", member=member, workspace=True)
        if overview:
            result.append({"id":"source-overview","title":"Course guide","body":overview,"source":True,"extra":True})
    for lesson_id in ids:
        item = approved.get(lesson_id)
        if item is None:
            continue
        if use_source:
            body = source_section(lesson_id, member=member, workspace=True)
            if body:
                body = insert_addendum(lesson_id, body)
                result.append({"id":lesson_id,"title":item["title"],"body":body,"source":True,"extra":lesson_id.startswith("v4-09-")})
                continue
        rendered = render_lesson(item["markdown"], {"path": "DATA SCIENCE/Python For Data.md", "source_revision": revision}, revision, {})
        # Scope heading anchors to this lesson and keep hierarchy within the Learn panel.
        html = re.sub(r'<(/?)h([1-6])\b', lambda m: '<'+m[1]+'h'+str(min(6,int(m[2])+3)), rendered["html"])
        html = re.sub(r'(<h[4-6] id=")([^"]+)(")', lambda m: m[1]+lesson_id+'-'+m[2]+m[3], html)
        html = re.sub(r'href="#([^"]+)"', lambda m: 'href="#'+lesson_id+'-'+m[1]+'"', html)
        result.append({"id":lesson_id,"title":item["title"],"body":insert_addendum(lesson_id, mark_safe(html)),"demos":demos_for(item["demos"]),"references":MODULE_LINKS.get(item["module"],[])})
    if member and use_source and ids and all(k in approved for k in ids) and private_pack():
        for extra in EXTRAS.get(unit_key, ()):
            if extra == "source-overview":
                continue
            body = source_section(extra, member=True, workspace=True)
            if body:
                result.append({"id":extra,"title":"Supplementary "+extra.replace("source-","").replace("-"," ").title(),"body":body,"source":True,"extra":True})
    return result


# The original Lab 01 mapping is retained for source fidelity and private runtime
# access. These presentation keys separate prerequisites from assessed teaching.
INTRO_KEYS = tuple(k for k in UNIT_LESSONS["lab-01"] if k.startswith("v4-00-"))
SETUP_KEY = "v4-01-setup-and-first-program"
VARIABLES_KEY = "v4-01-variables-and-types"
PREPARATORY_KEYS = ("source-overview", *INTRO_KEYS, SETUP_KEY)
PROJECT_KEY = "v4-09-integrated-data-investigation"
PROJECT_TOPICS = (PROJECT_KEY, "source-lab-09")


def topic_owner(topic):
    return "lab-34" if topic in PROJECT_TOPICS else "lab-01"


def preparatory_links(keys, *, member=True):
    from django.urls import reverse
    if not enabled():
        return []
    approved = {row["id"]: row for row in published_lessons()}
    result = []
    for key in keys:
        if key == "source-overview":
            if not (source_enabled() and all(k in approved for k in UNIT_LESSONS["lab-01"])
                    and source_section(key)):
                continue
            title = "Course guide"
        elif key == "source-lab-09":
            if not member:
                continue
            if not (source_enabled() and all(k in approved for k in UNIT_LESSONS["lab-34"])
                    and private_pack() and source_section(key, member=True)):
                continue
            title = "Project reference activity"
        elif key in approved:
            title = approved[key]["title"]
        else:
            continue
        result.append({"key": key, "title": title,
                       "url": reverse("learning:foundation_topic", args=[key]),
                       "status": "Learning notes", "teaching": True})
    return result


def module_zero_links():
    """Introductory topics have their own matching titles and routes."""
    return preparatory_links(("source-overview", *INTRO_KEYS))


def setup_links():
    return preparatory_links((SETUP_KEY,))


def project_links():
    return preparatory_links(PROJECT_TOPICS)


# Keep the source/access mapping intact. This separate presentation mapping gives
# every original lesson a single primary owner, without touching the pinned source
# or access rules for private reinforcement.
PRIMARY_TOPIC_OWNER = {}
for _unit, _topics in UNIT_LESSONS.items():
    for _topic in _topics:
        PRIMARY_TOPIC_OWNER.setdefault(_topic, _unit)
PRIMARY_TOPIC_OWNER.update({
    "v4-04-data-cleaning": "lab-20",
    "v4-04-types-dates-and-valid-ranges": "lab-23",
    "v4-08-rules-and-testing": "lab-32",
})

COLLECTIONS_TOPIC = "v4-01-collections"
DICTIONARY_HEADING = "<h5>Dictionaries: keys, values and nested records</h5>"


def assessed_notes(unit_key, *, member=True):
    """Present primary topics once; integrated units teach application instead."""
    from .foundation_progression import focused_note
    notes = expanded_notes(unit_key, member=member)
    result = []
    for note in notes:
        topic = note["id"]
        if unit_key == "lab-01" and topic != VARIABLES_KEY:
            continue
        if unit_key == "lab-34" and topic in PROJECT_TOPICS:
            continue
        if topic == COLLECTIONS_TOPIC and note.get("source") and unit_key in {"lab-05", "lab-06"}:
            # The pinned source is composed of complete blocks. Split at its
            # verified dictionary heading, keeping its original private blocks
            # with the corresponding topic. The approved new Lab 06 lesson is
            # the main explanation, and legacy dictionary practice is optional.
            before, separator, after = str(note["body"]).partition(DICTIONARY_HEADING)
            if separator:
                if unit_key == "lab-05":
                    result.append({**note, "title": "Lists, tuples and sets", "body": mark_safe(before)})
                else:
                    result.append({**note, "id": "dictionary-source-reference",
                                   "title": "Additional dictionary examples and practice",
                                   "body": mark_safe(separator + after), "reference_only": True})
                continue
        if topic in PRIMARY_TOPIC_OWNER and PRIMARY_TOPIC_OWNER[topic] != unit_key:
            continue
        result.append(note)
    # Release new teaching only alongside approved source topics. No change to
    # existing feature flags, unlocks, submissions, marks or assessment content.
    approved = {row["id"] for row in published_lessons()} if enabled() else set()
    ids = UNIT_LESSONS.get(unit_key, ())
    if ids and all(topic in approved for topic in ids):
        focus = focused_note(unit_key)
        if focus:
            result.insert(0, focus)
        from .curriculum_v5 import depth_note
        depth = depth_note(unit_key)
        if depth:
            result.append(depth)
    return result
