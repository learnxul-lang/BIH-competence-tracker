"""CDF V1 Section A: issued variants and bounded independent marking."""
from random import Random
from django.utils.crypto import salted_hmac
from .cdf_gateway import VERSION

DURATION_MINUTES = 45
MAX_MARKS = (4, 4, 4, 4, 4)
MAX_ANSWER = 2500

def issue_questions(participant_id, attempt_id):
    rng = Random(int(salted_hmac(VERSION + ":A", f"{participant_id}:{attempt_id}",
                                 algorithm="sha256").hexdigest(), 16))
    a, b, c, d = [rng.randint(2, 15) for _ in range(4)]
    p, q = rng.randint(10, 60), rng.randint(2, 8)
    questions = [
        "A participant dataset contains a participant ID, age in completed years, height in metres and a department name. Classify each as categorical or numerical (and discrete or continuous when applicable). Explain why a numeric identifier is not a measurement.",
        f"Predict the returned value of sum(x for x in [{a}, {b}, {c}, {d}] if x % 2 == 0). Explain the condition, iteration and what would happen for an empty list.",
        f"A NumPy array is [[{a}, {b}], [{c}, {d}]]. Calculate its shape, sum(axis=0) and sum(axis=1); explain what each axis means in a table of observations.",
        f"A dataset has {p} rows, {q} missing measurements and repeated participant identifiers. Explain how to inspect the missing values, distinguish repeated entities from duplicate events, preserve raw records and document a justified cleaning decision.",
        "A manager wants to compare the distributions of delivery durations across two regions. Choose and justify a visualization, explain how to label it and describe one limitation of drawing causal conclusions from observed differences.",
    ]
    rubric = [
        "1 mark categorical ID with explanation; 1 age discrete; 1 height continuous; 1 department categorical.",
        f"1 mark correct sum {sum(x for x in (a,b,c,d) if x%2==0)}; 1 condition; 1 iteration; 1 empty input returns zero.",
        f"1 shape (2,2); 1 column sums [{a+c},{b+d}]; 1 row sums [{a+b},{c+d}]; 1 correct axis interpretation.",
        "1 missingness inspection; 1 distinguish grain and genuine duplicates; 1 preserve raw input; 1 justified documented policy.",
        "1 suitable comparable distribution chart; 1 justification; 1 clear comparable units/axes/labels; 1 valid causal limitation.",
    ]
    return ([dict(key=f"q{i+1}", prompt=p, maximum=m) for i,(p,m) in enumerate(zip(questions,MAX_MARKS))],
            [dict(key=f"q{i+1}", criterion=r, maximum=m) for i,(r,m) in enumerate(zip(rubric,MAX_MARKS))])

def parse_answers(post):
    values = {}
    for i in range(1, len(MAX_MARKS)+1):
        key = f"q{i}"
        entries = post.getlist(key)
        if len(entries) != 1 or len(entries[0]) > MAX_ANSWER:
            raise ValueError("Supply each response once, at most 2500 characters.")
        values[key] = entries[0]
    return values

def parse_grade(post):
    marks = {}
    for i, maximum in enumerate(MAX_MARKS, 1):
        key = f"q{i}"
        values = post.getlist(key)
        if len(values) != 1 or values[0] not in {str(n) for n in range(maximum+1)}:
            raise ValueError("Enter an integer mark within each allocation.")
        marks[key] = int(values[0])
    feedback = post.getlist("feedback")
    if len(feedback) != 1 or not feedback[0].strip() or len(feedback[0]) > 4000:
        raise ValueError("Independent marking evidence and feedback required.")
    return marks, feedback[0].strip()
