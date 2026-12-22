"""Section C rubric, pinned provenance and strict evidence validation.

Do not fetch learner URLs or execute submitted code on the Django server.
"""
import re

VERSION = "ds101-gateway-project-v2.0.4"
DURATION_DAYS = 7
RUBRIC = (
    ("c1", "Scientific investigation", 5, "At least three answerable questions, population, unit of analysis, definitions, baselines, success criteria and limitations."),
    ("c2", "SQL and data quality", 8, "Relational schema, validation and reconciliation, SELECT, WHERE, GROUP BY, CASE WHEN, joins, CTEs and window functions; preserve raw records."),
    ("c3", "Python and algorithms", 5, "Reusable functions using Pandas, NumPy and suitable data structures; compare loop and vectorised calculation; benchmark and test independently."),
    ("c4", "Applied linear algebra", 6, "Product/basket vectors, dot products and matrix operations for revenue or contribution; scaling and PCA with meaningful interpretation."),
    ("c5", "Applied calculus", 6, "Derive and optimise a stated price-demand or resource-allocation model; check boundaries, feasibility and integer stock choices; distinguish assumptions from evidence."),
    ("c6", "Applied probability", 6, "Simple and conditional probabilities, independence, expected profit and downside risk, theoretical versus empirical distributions and seeded Monte Carlo comparisons."),
    ("c7", "Scientific communication", 4, "Five evidence-supported findings, useful plots, prioritised recommendations, limitations and three future research questions."),
)
COMMIT_URL = re.compile(r"https://github[.]com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9_.-]{1,100})/commit/([0-9a-fA-F]{40})")
SHA256 = re.compile(r"[0-9a-f]{64}")

def rubric_snapshot():
    return [dict(key=key, title=title, maximum=maximum, criterion=criterion)
            for key,title,maximum,criterion in RUBRIC]

def commit_url(value):
    match = COMMIT_URL.fullmatch(value)
    if not match or match[2] in {".", ".."}:
        raise ValueError("Use an HTTPS GitHub commit URL with the full 40-character commit SHA, not a branch, shortened hash or external URL.")
    return f"https://github.com/{match[1]}/{match[2]}/commit/{match[3].lower()}"

def field(post, key, limit, required=False):
    values = post.getlist(key)
    if len(values) != 1 or len(values[0]) > limit:
        raise ValueError(f"Provide {key} once, within {limit} characters.")
    value = values[0].strip()
    if required and not value:
        raise ValueError(f"{key} is required.")
    return value

def parse_submission(post, digest, rubric, final=False):
    url = field(post, "commit_url", 240, final)
    supplied = field(post, "dataset_sha256", 64, final).lower()
    if url:
        url = commit_url(url)
    if supplied and (not SHA256.fullmatch(supplied) or supplied != digest):
        raise ValueError("Dataset SHA-256 must match your issued archive.")
    instructions = field(post, "run_instructions", 4000, final)
    provenance = field(post, "provenance", 3000, final)
    attestation = post.getlist("attestation")
    if attestation not in ([], ["yes"]):
        raise ValueError("Invalid attestation.")
    if final and attestation != ["yes"]:
        raise ValueError("Confirm independent work and synthetic data only.")
    evidence = {q["key"]:field(post, q["key"], 2500, final) for q in rubric}
    return dict(commit_url=url, dataset_sha256=supplied, run_instructions=instructions,
                provenance=provenance, attestation=bool(attestation), evidence=evidence)

def parse_grade(post, rubric, answers, digest):
    marks = {}
    verification = {}
    for q in rubric:
        key, maximum = q["key"], q["maximum"]
        mark = field(post, key+"_mark", 2, True)
        if mark not in {str(n) for n in range(maximum+1)}:
            raise ValueError("Marks must be integers within the approved allocation.")
        marks[key] = int(mark)
        verification[key] = field(post, key+"_verification", 4000, True)
    feedback = field(post, "feedback", 4000, True)
    check = field(post, "repository_check", 16, True)
    if check not in {"verified","unverified"}:
        raise ValueError("Select the repository verification outcome.")
    verified = check == "verified"
    if verified:
        commit_url(answers.get("commit_url",""))
        if answers.get("dataset_sha256") != digest or not answers.get("attestation"):
            raise ValueError("Repository verification requires pinned provenance and independent-work attestation.")
    elif sum(marks.values()) != 0:
        raise ValueError("Positive marks require independent verification of the submitted repository and issued dataset. Leave the attempt awaiting review if verification is incomplete.")
    return marks, verification, feedback, verified
