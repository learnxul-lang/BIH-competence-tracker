"""Reviewed-code teaching addendum; never mutates the pinned V2.2 catalogue.

Call only while rendering an already approved lesson. No practice bank, answer
reveals, participant data, or Python execution is included in this addendum.
"""
from django.template.loader import render_to_string
from django.utils.safestring import mark_safe

TOPICS = {
    "v4-00-structure-sources-and-observations": "module00",
    "v4-01-functions-modules-and-classes": "python",
    "v4-02-arrays-and-vectorisation": "numpy",
    "v4-03-loading-and-inspecting-data": "pandas",
    "v4-06-bar-and-line-charts": "matplotlib",
    "v4-07-exploratory-data-analysis": "eda",
}


def insert_addendum(lesson_id, body):
    if lesson_id == "v4-05-merging":
        return mark_safe(body + "\n" + render_to_string("learning/cdf_join_null.html"))
    topic = TOPICS.get(lesson_id)
    if not topic:
        return body
    template = ("learning/data_formats.html" if topic == "module00"
                else "learning/data_format_reading.html")
    addition = render_to_string(template, {"topic": topic})
    # Insert immediately before the sources paragraph in Module 00.
    # Works with both the approved original HTML and the Markdown fallback.
    if topic == "module00":
        anchor = "<p>Sources include"
        if anchor in body:
            before, after = body.split(anchor, 1)
            return mark_safe(before + addition + anchor + after)
    return mark_safe(body + "\n" + addition)
