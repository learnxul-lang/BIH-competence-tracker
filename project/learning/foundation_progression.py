"""Focused application lessons, not new graded assessment contracts.

Each example deliberately uses a different problem from the official laboratory.
Earlier concepts are referenced rather than reproduced.
"""
FOCUS = {
    "lab-08": {
        "title": "Combine small programming decisions into one solution",
        "intro": "A complete program takes input, checks it, processes it and returns a useful result. You already know conditions, loops, functions and exceptions. Here the new skill is deciding how those pieces fit together, not learning their syntax again.",
        "steps": [
            ("Plan the input and output", "A warehouse sends a list of delivery durations. The manager needs the number of deliveries, their total duration and the number delivered within 30 minutes. Decide what an empty list should mean before writing code."),
            ("Separate responsibilities", "A function should calculate the report. Input conversion belongs at the boundary if raw text is supplied; do not silently turn invalid text into zero. In this example the caller guarantees numeric durations."),
            ("Process once", "Keep a running total and a count of on-time deliveries. Each loop iteration adds one duration and uses a condition to decide whether to increase the second counter."),
            ("Check the result", "For 20, 35 and 30 minutes, the total is 85 and two deliveries are on time. The exact boundary of 30 counts. An empty list returns zeros, not an invented delivery."),
        ],
        "code": 'def delivery_report(minutes):\n    total = 0\n    on_time = 0\n    for duration in minutes:\n        total += duration\n        if duration <= 30:\n            on_time += 1\n    return {"deliveries": len(minutes), "total": total,\n            "on_time": on_time}\n\nprint(delivery_report([20, 35, 30]))',
        "output": "{'deliveries': 3, 'total': 85, 'on_time': 2}",
        "transfer": "Plan a report for temperatures that counts readings and readings above a chosen threshold. Decide how to handle an empty list. Explain how adding a mean changes your plan.",
    },
    "lab-13": {
        "title": "Compare project performance across several measurements",
        "intro": "A matrix can represent teams in rows and weeks in columns. The new skill is choosing the correct axis and explaining the meaning of each summary, rather than repeating how arrays are created.",
        "steps": [
            ("Identify the unit of observation", "In this example a row represents one team and a column represents one week. All values measure the same quantity: tasks completed."),
            ("Choose a calculation for the question", "A team total uses axis=1. A weekly total uses axis=0. A total across every team and week uses no axis."),
            ("Interpret the shape", "Two teams and three weeks produce two team totals and three weekly totals. Check the shape before trusting a result."),
            ("Recognise limitations", "A team with more people may complete more tasks without being more efficient. Missing observations must not be treated as zero unless that is what they mean."),
        ],
        "code": 'import numpy as np\ncompleted = np.array([[4, 6, 8], [3, 9, 6]])\nprint(completed.sum(axis=1))\nprint(completed.sum(axis=0))',
        "output": "[18 18]\n[ 7 15 14]",
        "transfer": "Construct a different three-team matrix. Compare total and average tasks per team and explain why the correct axis matters.",
    },
    "lab-16": {
        "title": "Investigate a dataset before analysing it",
        "intro": "Loading a file only puts its contents into memory. Inspection asks whether the records are suitable for a question. A preview is useful, but it is not evidence that every row is valid.",
        "steps": [
            ("Define a row", "Each row below is an order line, not necessarily a different customer."),
            ("Profile the dataset", "Check the row and column counts, data types, missing cells and repeated identifiers. Count distinct customers separately from order lines."),
            ("Distinguish observations from conclusions", "A missing amount is unknown, not zero. A repeated customer ID may simply mean another order."),
            ("Record the next action", "Ask why the amount is missing before choosing a cleaning rule. Keep the raw records unchanged."),
        ],
        "code": 'import pandas as pd\norders = pd.DataFrame({"customer": [1, 1, 2], "amount": [80, None, 40]})\nprint(orders.shape)\nprint(orders.isna().sum())\nprint(orders["customer"].nunique())',
        "output": "(3, 2)\ncustomer    0\namount      1\ndtype: int64\n2",
        "transfer": "Profile a small dataset of room bookings. Identify a missing value, a repeated ID and the meaning of a row without changing any data.",
    },
    "lab-19": {
        "title": "Derive useful columns without changing the raw data",
        "intro": "A derived column is calculated from existing columns. Unlike grouping, which summarises many rows, a row-wise transformation normally keeps the original number of rows.",
        "steps": [
            ("Choose the measurement", "A parcel's shipping cost is its mass multiplied by a rate per kilogram."),
            ("Keep the units consistent", "Convert grams to kilograms before multiplying. The resulting cost is in rand, not rand per kilogram."),
            ("Preserve the original", "Copy the table, calculate a new column and leave the original measurement available for checking."),
            ("Check special cases", "A zero mass gives zero in this simplified model. A missing mass should remain missing; negative masses require investigation."),
        ],
        "code": 'import pandas as pd\nraw = pd.DataFrame({"mass_g": [500, 1250], "rate": [20, 24]})\nresult = raw.copy()\nresult["cost"] = (result["mass_g"] / 1000 * result["rate"]).round(2)\nprint(result["cost"].tolist())',
        "output": "[10.0, 30.0]",
        "transfer": "Create a column for electricity cost from kilowatt-hours and a tariff. Explain the unit of the new column and how missing inputs should behave.",
    },
    "lab-20": {
        "title": "Detect problems before deciding how to clean",
        "intro": "A data-quality check identifies values that violate a stated rule. Detection and correction are separate decisions. An unusual value is not automatically an error.",
        "steps": [
            ("Define a valid range", "A percentage battery reading should be between 0 and 100 inclusive."),
            ("Flag failures", "A value of 110 violates that rule. Keep the original value and record the reason."),
            ("Separate missing and invalid", "None means there is no recorded measurement. It is different from a numeric value outside the valid range."),
            ("Do not repair without evidence", "Clamping 110 to 100 hides the failure. Investigate the device or source first."),
        ],
        "code": 'readings = [0, 75, 110, -4, 100, None]\nfor value in readings:\n    if value is None:\n        print("Missing")\n    elif not 0 <= value <= 100:\n        print("Invalid:", value)',
        "output": "Invalid: 110\nInvalid: -4\nMissing",
        "transfer": "Specify a range for a different measurement and give examples at both boundaries, outside the range and missing.",
    },
    "lab-23": {
        "title": "Standardise categories using an explicit mapping",
        "intro": "Standardisation makes equivalent records use the same representation. It is not permission to guess what an unknown category means. Use documented aliases and preserve a reason when a value cannot be recognised.",
        "steps": [
            ("Define canonical names", "An equipment register uses Laptop and Desktop as official labels."),
            ("Normalise the text", "Remove surrounding whitespace and use a consistent case for matching."),
            ("Map approved aliases", "The alias notebook means Laptop in this fictional register. Unknown labels remain unclassified."),
            ("Keep evidence", "Retain the raw label alongside the normalised label so another person can audit the mapping."),
        ],
        "code": 'aliases = {"laptop": "Laptop", "notebook": "Laptop", "desktop": "Desktop"}\nraw = [" Laptop ", "NOTEBOOK", "desktop", "unknown"]\nfor label in raw:\n    print(label, "->", aliases.get(label.strip().lower()))',
        "output": " Laptop  -> Laptop\nNOTEBOOK -> Laptop\ndesktop -> Desktop\nunknown -> None",
        "transfer": "Design an alias mapping for three transport categories. Show the expected results for whitespace, mixed case and an unrecognised label.",
    },
    "lab-25": {
        "title": "Design a repeatable cleaning pipeline",
        "intro": "A cleaning pipeline applies several operations in a deliberate order. The important new skill is understanding how one step affects the next and how to verify the final dataset.",
        "steps": [
            ("Preserve the raw records", "Make a separate cleaned result and keep the original source unchanged."),
            ("Choose the order of operations", "For a list of email addresses, separate missing values, trim whitespace and normalise according to a documented rule before checking duplicates. Otherwise equivalent values may appear different."),
            ("Document the policy", "In this example only the domain is lowercased; the local part is preserved. Blank values are excluded. Real email validation requires additional rules."),
            ("Verify and reconcile", "Count original, rejected, duplicate and retained records. Run the same pipeline twice on clean output and check that the result is unchanged."),
        ],
        "code": 'raw = ["a@EXAMPLE.COM", " a@example.com ", "", None, "b@example.com"]\ncleaned = []\nfor item in raw:\n    if item is None or not item.strip():\n        continue\n    local, domain = item.strip().rsplit("@", 1)  # example inputs are well formed\n    value = local + "@" + domain.lower()\n    if value not in cleaned:\n        cleaned.append(value)\nprint(cleaned)',
        "output": "['a@example.com', 'b@example.com']",
        "transfer": "Design a cleaning pipeline for a different category list. Explain why normalisation must occur before duplicate removal, and how to reconcile record counts.",
    },
    "lab-29": {
        "title": "Turn exploratory statistics into investigative questions",
        "intro": "Exploratory data analysis is an investigation rather than a single calculation. Begin with a question, inspect the observations, compare summaries and decide what evidence is missing.",
        "steps": [
            ("Ask a measurable question", "Are delivery times generally similar or do some orders take substantially longer?"),
            ("Use several summaries", "Compare median and mean, range and sample size. A large maximum may affect the mean."),
            ("Investigate rather than delete", "A slow delivery may be a real event. Check dates, routes and source records before excluding it."),
            ("Communicate uncertainty", "Five delivery times are not enough to establish a trend for the whole company."),
        ],
        "code": 'import pandas as pd\nminutes = pd.Series([20, 22, 24, 25, 90])\nprint(minutes.mean())\nprint(minutes.median())\nprint(minutes.count())',
        "output": "36.2\n24.0\n5",
        "transfer": "Explore a different dataset. Write two observations supported by calculated values and one question that cannot yet be answered.",
    },
    "lab-30": {
        "title": "Communicate findings with a denominator and a limitation",
        "intro": "A good analytical finding says what was measured, how many observations were included and what cannot be concluded. A percentage without its denominator can be misleading.",
        "steps": [
            ("Define the measure", "A support team measures the proportion of recorded tickets answered within one day."),
            ("Choose a denominator", "There are four recorded response times and one missing response time. Excluding the missing value gives a denominator of four, not five."),
            ("Describe the result", "Three of four recorded tickets met the target: 75%. This describes recorded tickets only."),
            ("State the limitation", "The missing response could change the result. Report completeness and avoid claiming that a policy caused the outcome."),
        ],
        "code": 'times = [12, 20, None, 30, 8]\nvalid = [t for t in times if t is not None]\nmet = len([t for t in valid if t <= 24])\nprint(f"{met}/{len(valid)} = {100 * met / len(valid):.1f}%" if valid else "No recorded times")',
        "output": "3/4 = 75.0%",
        "transfer": "Write a one-paragraph finding for a different dataset, including its denominator, missing observations and an appropriate limitation.",
    },
    "lab-31": {
        "title": "Translate a business rule into a validation contract",
        "intro": "A validation contract specifies what input is permitted and how invalid input is recognised. It lets different parts of a system agree on the meaning of valid data.",
        "steps": [
            ("Specify the rule", "A booking duration must be an integer from 1 to 120 minutes. Booleans are not durations."),
            ("Check type before range", "A string such as '30' is not an integer until it is converted under a separate input policy."),
            ("Check boundaries", "Both 1 and 120 are valid; 0 and 121 are not. True is rejected even though Python treats bool as a subclass of int."),
            ("Choose the response", "Return a Boolean when the caller only needs acceptance or rejection. A larger system may need a detailed reason."),
        ],
        "code": 'def valid_duration(value):\n    return type(value) is int and 1 <= value <= 120\n\nfor value in [1, 120, 0, True, "30"]:\n    print(valid_duration(value))',
        "output": "True\nTrue\nFalse\nFalse\nFalse",
        "transfer": "Write the contract for valid parcel quantities and identify normal, boundary and invalid-type examples.",
    },
    "lab-34": {
        "title": "Write documentation another developer can actually use",
        "intro": "Documentation explains how to use a function, what its inputs and outputs mean, and what happens in unusual cases. It is different from a comment that describes one line of code.",
        "steps": [
            ("State purpose and units", "A function that converts minutes to hours should say which unit it receives and returns."),
            ("Define inputs", "Specify accepted types and assumptions. The example accepts non-negative numbers and does not perform validation."),
            ("Describe the result", "The output is a floating-point number. It is not rounded unless the contract says so."),
            ("Include an example", "Show a small input and expected result. Keep the documentation consistent when the implementation changes."),
        ],
        "code": 'def to_hours(minutes):\n    """Convert a non-negative duration in minutes to hours.\n\n    Assumes a numeric input. Returns a float without rounding.\n    Example: to_hours(90) returns 1.5.\n    """\n    return minutes / 60\n\nprint(to_hours(90))',
        "output": "1.5",
        "transfer": "Document a function that converts kilometres to metres, including input assumptions, output type, units and a worked example.",
    },
}

def focused_note(unit_key):
    from django.template.loader import render_to_string
    from django.utils.safestring import mark_safe
    lesson = FOCUS.get(unit_key)
    if not lesson:
        return None
    references = {
        "lab-08": [("lab-03", "Conditions"), ("lab-04", "Loops"), ("lab-07", "Functions and exceptions")],
        "lab-13": [("lab-09", "Array dimensions"), ("lab-12", "Numerical statistics")],
        "lab-16": [("lab-15", "Loading datasets")],
        "lab-19": [("lab-18", "Grouping and aggregation")],
        "lab-20": [("lab-16", "Inspecting data")],
        "lab-23": [("lab-22", "Duplicate records")],
        "lab-25": [("lab-20", "Detect problems"), ("lab-21", "Missing values"), ("lab-22", "Duplicates"), ("lab-23", "Standardisation")],
        "lab-29": [("lab-28", "Scatter plots and correlation")],
        "lab-30": [("lab-26", "Honest charts"), ("lab-29", "Exploratory analysis")],
        "lab-31": [("lab-20", "Quality rules")],
        "lab-34": [("lab-31", "Validation"), ("lab-33", "Reproducibility")],
    }
    return {"id": "focus-" + unit_key, "title": lesson["title"],
            "body": mark_safe(render_to_string("foundation_focused_lesson.html", {
                "focus": lesson, "review_links": references.get(unit_key, ()),
            }))}
