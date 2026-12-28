"""Version-pinned practice runtime inputs. No official answers or grade controls."""
from .ds201_laboratory_catalog import catalogue, pilot_specifications

VERSION = "2.0.2"
LAB_IDS = tuple(f"DS201-LAB-00.{n:02}" for n in range(1, 7))
STARTERS = (
    """# Inspect the source proposals, then develop your question audit.
for proposal in fixture["proposals"]:
    print(proposal)
# Add your own structured question table and design notes.
""",
    """# Inspect the population and one-based sample indices.
print("Population size:", len(fixture["population"]))
print("Sample indices:", fixture["balanced_sample_indices"], fixture["high_sample_indices"])

def sample_mean(values, indices):
    # TODO: validate one-based indices and calculate the sample mean.
    raise NotImplementedError

# Calculate the population mean, sample means and signed differences.
""",
    """# Python types are not the same as statistical measurement scales.
for name, example in fixture["fields"]:
    print(name, repr(example), type(example).__name__)
# Build your own data dictionary with classifications and validation rules.
""",
    """# Inspect group labels before building a tidy Pandas DataFrame.
print("Groups:", list(fixture["groups"]))

def summarize_scores(values):
    # TODO: return [count, mean, median, minimum, maximum].
    raise NotImplementedError

# Build your group summary, compare means and construct a labelled chart.
""",
    """# Inspect the two study designs.
for design in fixture["designs"]:
    print(design["name"], design["assignment"], design["risk"])
# Create your own design audit, confounding diagram and protocol.
""",
    """# Inspect the independent investigation schema.
print("Columns:", fixture["columns"])
print("Record count:", len(fixture["records"]))

def on_time_rate(values):
    # TODO: validate binary outcomes and return the proportion (0 to 1).
    raise NotImplementedError

# Build your DataFrame, validate, summarize and create a labelled plot.
""",
)
# Small illustrative cases, unrelated to the issued cohort. Advisory only.
CASES = {
    LAB_IDS[1]: [
        {"name": "One-based selection", "function": "sample_mean",
         "args": [[4, 8, 12], [1, 3]], "expected": 8},
        {"name": "Single selection", "function": "sample_mean",
         "args": [[3, 9], [2]], "expected": 9},
    ],
    LAB_IDS[3]: [
        {"name": "Simple odd-length sample", "function": "summarize_scores",
         "args": [[2, 4, 6]], "expected": [3, 4, 4, 2, 6]},
        {"name": "Even-length sample", "function": "summarize_scores",
         "args": [[2, 4]], "expected": [2, 3, 3, 2, 4]},
    ],
    LAB_IDS[5]: [
        {"name": "Two binary outcomes", "function": "on_time_rate",
         "args": [[1, 0]], "expected": 0.5},
        {"name": "All on time", "function": "on_time_rate",
         "args": [[1, 1]], "expected": 1},
    ],
}


def lab_snapshots():
    catalog = catalogue()
    pilot = pilot_specifications()
    titles = {row["id"]: row["title"] for row in catalog["labs"] if row["module"] == 0}
    if (catalog["schema_version"] != "2.0.1" or pilot["schema_version"] != "2.0.1"
            or tuple(row["id"] for row in pilot["labs"]) != LAB_IDS
            or set(titles) != set(LAB_IDS)):
        raise ValueError("Module 00 specification drift")
    return {row["id"]: {**row, "title": titles[row["id"]],
                       "starter": STARTERS[i], "cases": CASES.get(row["id"], []),
                       "rubric": pilot["practice_rubric"]}
            for i, row in enumerate(pilot["labs"])}


def fixture_source(snapshot):
    # repr of trusted JSON types yields native Python values, including True/False.
    # The existing runtime prepends this string to the learner's code in an opaque iframe.
    source = "fixture = " + repr(snapshot["fixture"])
    if len(source) > 8000:
        raise ValueError("Fixture exceeds runtime bridge limit")
    return source
