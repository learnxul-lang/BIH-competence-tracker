"""Opt-in public Learning Studio prototype; never reads learner records."""
import os
from django.http import Http404
from django.shortcuts import render
from django.views.decorators.http import require_safe
from django.views.decorators.cache import never_cache
from .public_learning import enabled, published_lessons
from users.learning_library import is_learning_host

SOURCE_ID = "v4-00-quantitative-and-qualitative-data"
TURNS = (
    ("Learner", "shop", "Imagine I manage a supermarket. I count the items sold and measure the temperature of the refrigerators. Are those the same kind of data?"),
    ("Facilitator", "shop", "Both are quantitative data, because they express numerical quantities. But one is counted and the other is measured. That difference matters."),
    ("Learner", "count", "So if I sell three apples in the morning and two more later, I have sold five apples. I cannot sell three point seven whole apples."),
    ("Facilitator", "count", "Exactly. The number of whole apples sold is discrete data. It has separate possible values, such as zero, one, two, or three. A count moves in steps."),
    ("Learner", "measure", "Now the refrigerator might be at four degrees, or four point two, or four point two five. The temperature can fall between the marks on our scale."),
    ("Facilitator", "measure", "Yes. Temperature is continuous data. In principle it can take any value within a range. A thermometer rounds the reading to its precision, but that does not make the underlying quantity discrete."),
    ("Learner", "compare", "Would a supermarket analyst use different graphs to show the number of apples sold and the temperatures recorded?"),
    ("Facilitator", "compare", "Often. A bar chart can show counts by category, while a line chart can show temperature measured over time. Choose the chart for the question, not just the data type."),
    ("Learner", "practice", "Try another example. A hospital records the number of patients and each patient's height. Which variable is discrete? Which is continuous? Think before moving on."),
    ("Facilitator", "answer", "The number of patients is discrete. Height is continuous, even if a recorded height is rounded. Remember: ask whether you count separate values or measure a quantity along a scale."),
)
def available(request):
    return (os.environ.get("BIH_LEARNING_STUDIO_ENABLED", "").lower() in ("1", "true")
            and enabled() and is_learning_host(request)
            and any(row["id"] == SOURCE_ID for row in published_lessons()))

@never_cache
@require_safe
def pilot(request):
    if not available(request):
        raise Http404
    turns = [{"speaker": speaker, "scene": scene, "text": text, "index": i}
             for i, (speaker, scene, text) in enumerate(TURNS)]
    response = render(request, "learning_studio.html", {"turns": turns, "source_id": SOURCE_ID,
        "recordings_enabled": os.environ.get("BIH_LEARNING_STUDIO_RECORDED_ENABLED") == "true"})
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["Content-Security-Policy"] = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self'; media-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
    return response
