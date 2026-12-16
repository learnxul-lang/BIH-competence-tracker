"""Versioned Lab 01 extension; original curriculum and practice keys stay immutable."""
from .foundation_v3 import exercise_defaults

TITLE = "Inventory intake — clean and type a raw record"
STARTER = """def convert(count, rate, name):
    # Part A: basic conversion
    pass


def prepare_record(count, rate, name, active):
    # Part B: independent inventory intake challenge (lab01-v2)
    pass
"""
REQUIREMENTS = (
    "Part A — Implement convert(count, rate, name) as in the original contract: return count as an integer, rate as a float, and name as a string, in a dictionary.",
    "Part B — Implement prepare_record(count, rate, name, active). All four arguments are strings. Convert count to int and rate to float; remove surrounding whitespace from the name while preserving its internal spaces and letter case.",
    "Convert the active string to a real Boolean. After removing surrounding whitespace, TRUE or true (in any letter case) means True; FALSE or false means False. Inputs are guaranteed to contain one of these two words.",
    "Return a new dictionary with exactly five keys: count (int), rate (float), name (str), active (bool), and total (float), where total is count multiplied by rate and rounded to two decimal places. Zero and negative counts are valid inventory adjustments.",
    "Both functions must return values, not just print them. Use meaningful variable names, add a short comment explaining Boolean conversion, and be prepared to explain why a nonempty string such as 'false' cannot be converted directly with bool().",
)
TASK = "Build a small inventory intake processor that turns raw text into reliable typed records. Complete both functions and check the normal, zero, signed and whitespace cases."
EXTRA_CASES = [
    {"name": "Inventory: active record", "function": "prepare_record", "args": ["4", "2.75", "  USB cable  ", " TRUE "], "expected": {"count": 4, "rate": 2.75, "name": "USB cable", "active": True, "total": 11.0}},
    {"name": "Inventory: inactive zero record", "function": "prepare_record", "args": ["0", "9.5", "Adapter", "false"], "expected": {"count": 0, "rate": 9.5, "name": "Adapter", "active": False, "total": 0.0}},
    {"name": "Inventory: signed adjustment and mixed case", "function": "prepare_record", "args": ["-3", "1.25", "  HD  Cable ", " FaLsE "], "expected": {"count": -3, "rate": 1.25, "name": "HD  Cable", "active": False, "total": -3.75}},
    {"name": "Inventory: decimal rounding and numeric whitespace", "function": "prepare_record", "args": [" 3 ", " 0.333 ", "Sensor", "TrUe"], "expected": {"count": 3, "rate": 0.333, "name": "Sensor", "active": True, "total": 1.0}},
]

def is_enhanced_record(record):
    return bool(record and record.python_exercise and record.python_exercise.starter == STARTER)

def enhanced_unit(unit):
    return {**unit, "task": TASK, "starter": STARTER, "tests": [*unit["tests"], *EXTRA_CASES]}

def active_unit(unit, record):
    if unit["key"] == "lab-01" and (record is None or is_enhanced_record(record)):
        return enhanced_unit(unit)
    return unit

def enhanced_defaults(unit):
    defaults = exercise_defaults(enhanced_unit(unit))
    defaults["rubric"] = (
        "Practical /60: Part A /15, Part B typed fields and whitespace /20, Boolean and total /15, generalisation and edge cases /10. "
        "Technical defence /30: explain conversions, Boolean interpretation, rounding and input assumptions. "
        "Documentation and modification /10: meaningful names, comment, and a live modification. "
        + " ".join(REQUIREMENTS) + " Browser tests are advisory; verify actual Python types independently."
    )
    return defaults

def attempt_defaults(unit):
    if unit["key"] == "lab-01":
        return enhanced_defaults(unit)
    return exercise_defaults(unit)
