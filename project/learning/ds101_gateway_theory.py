"""Private server-side Section A question generation and scoring contract."""
from random import Random
from django.utils.crypto import salted_hmac

VERSION = "ds101-gateway-theory-v2.0.2"
MAX_MARKS = (3, 2, 2, 3, 2, 3)
DURATION_MINUTES = 60
MAX_ANSWER = 2500

def issue_questions(participant_id, attempt_id):
    rng = Random(int(salted_hmac(VERSION, f"{participant_id}:{attempt_id}", algorithm="sha256").hexdigest(), 16))
    a, b = rng.randint(4, 9), rng.randint(2, 5)
    quantities = [[rng.randint(1, 5), rng.randint(1, 5)] for _ in range(3)]
    prices = [rng.randint(20, 45), rng.randint(15, 35)]
    results = [sum(q*p for q,p in zip(row,prices)) for row in quantities]
    coefficient = rng.randint(1,4)
    linear = rng.randint(15,35)
    x = rng.randrange(30,81,10)
    marginal = linear+2*coefficient*x/10
    late = rng.randrange(40,81,5)
    spoiled = late*rng.randint(2,4)//10
    topic = rng.choice([
        ("discounted products have a higher spoilage rate than other products",
         "shelf life, age of stock, product category or season"),
        ("distant deliveries have lower contribution than nearby deliveries",
         "basket value, region, vehicle type or order size"),
        ("late supplier batches are associated with more wastage",
         "product type, temperature, supplier or season"),
    ])
    questions = [
        f"Mnandi Foods observes that {topic[0]}. Classify the investigation as descriptive, diagnostic, predictive or prescriptive, with a reason. Explain why the observed association is not causal proof and name one plausible confounding variable.",
        f"One order contains {a} item lines and {b} delivery attempts. How many rows result from an inner join of the two tables using order_id alone? Explain how to avoid incorrect totals.",
        f"Mnandi Foods repeatedly checks membership in {rng.choice([50000,100000,200000])} product identifiers. Compare linear list search with set membership, including construction, typical lookup time and extra memory.",
        f"Three baskets contain quantities {quantities} of two food products. The corresponding unit-price vector is {prices} rand. Compute the matrix-vector product, show your working and interpret the result and units.",
        f"The hypothetical cost of processing x orders is C(x) = 500 + {linear}x + {coefficient/10:.1f}x² rand. Calculate the marginal cost at x = {x} and explain its business meaning.",
        f"Of 100 eligible supplier batches, {late} arrived late. Of the late batches, {spoiled} contained spoiled products. Calculate P(spoilage | late) and give two limitations of using this probability to predict future outcomes.",
    ]
    rubric = [
        f"1 mark: a justified descriptive association or diagnostic investigation of association (not causal diagnosis); 1 mark: association alone does not establish causation; 1 mark: plausible confounder, e.g. {topic[1]}.",
        f"1 mark: {a*b} joined rows. 1 mark: preaggregate each child to order grain, then join; avoid duplicated fees or amounts.",
        "1 mark: list scan O(n) versus expected O(1) set lookup. 1 mark: O(n) expected construction and extra O(n) storage; justify repeated use and note hash worst-case or overhead.",
        f"1 mark: correct multiplication method; 1 mark: {results}; 1 mark: each basket's revenue in rand before discounts/costs, not profit.",
        f"1 mark: C'(x) = {linear} + {2*coefficient/10:.1f}x, hence {marginal:.1f}; 1 mark: marginal increase of approximately R{marginal:.1f} per additional order near x={x}, not exact discrete next-order cost.",
        f"1 mark: {spoiled}/{late} = {spoiled/late:.6f} (equivalent fraction/percentage accepted); 1 mark each for two distinct valid limitations, e.g. selection, sample uncertainty, changing future conditions, or measurement quality.",
    ]
    return ([dict(key=f"q{i+1}", prompt=q, maximum=m) for i,(q,m) in enumerate(zip(questions,MAX_MARKS))],
            [dict(key=f"q{i+1}", criterion=c, maximum=m) for i,(c,m) in enumerate(zip(rubric,MAX_MARKS))])

def parse_answers(post):
    values = {}
    for i in range(1,7):
        key = f"q{i}"
        entries = post.getlist(key)
        if len(entries) != 1 or len(entries[0]) > MAX_ANSWER:
            raise ValueError("Each response must be supplied once and contain at most 2500 characters.")
        values[key] = entries[0]
    return values

def parse_grade(post):
    scores = {}
    for i, maximum in enumerate(MAX_MARKS, 1):
        key = f"q{i}"
        values = post.getlist(key)
        if len(values) != 1 or values[0] not in {str(n) for n in range(maximum+1)}:
            raise ValueError("Enter an integer mark within each question's allocation.")
        scores[key] = int(values[0])
    feedback = post.getlist("feedback")
    if len(feedback) != 1 or not feedback[0].strip() or len(feedback[0]) > 4000:
        raise ValueError("Independent marking evidence and feedback are required (maximum 4000 characters).")
    return scores, feedback[0].strip()
