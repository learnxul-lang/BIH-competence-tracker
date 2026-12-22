"""Private supervised assessment contracts. Generated fixtures are synthetic."""
import re
from collections import defaultdict
from math import comb
from random import Random
from django.utils.crypto import salted_hmac
from .ds101_gateway_practical import sql_fixture, python_prefix
from .ds101_gateway_project import field

VERSION="ds101-supervised-v2.0.5"
DEFENCE_MINUTES=20
CODING_MINUTES=30
DEFENCE=(
    ("d1","Scientific reasoning",3,"Explain the scientific questions and causal limitations of your submitted investigation."),
    ("d2","SQL and accounting integrity",3,"Show how your SQL grain, joins and reconciliation prevent duplicated amounts and handle unknown costs."),
    ("d3","Algorithms",2,"Explain your choice of data structures, complexity, benchmark and memory trade-offs."),
    ("d4","Mathematical reasoning",3,"Reproduce one mathematical derivation and defend the feasibility and boundaries of your optimisation."),
    ("d5","Probability and uncertainty",2,"Explain your probability assumptions, uncertainty and simulation validation."),
    ("d6","Interpretation",2,"Defend your recommendations using evidence, and identify limitations."),
)
CODING=(
    ("e1","Understanding the change",2),
    ("e2","Correct implementation",4),
    ("e3","Testing and validation",2),
    ("e4","Explanation",2),
)
SCENARIOS={
    "capacity":"Reduced warehouse capacity",
    "category":"Unseen product category",
    "expiry":"Missing expiry date",
    "demand":"Changed demand probability",
    "delivery":"Additional delivery attempts",
}
MEET=re.compile(r"https://meet[.]google[.]com/[a-z]{3}-[a-z]{4}-[a-z]{3}")

def defence_snapshot():
    return [dict(key=k,title=t,maximum=m,prompt=p) for k,t,m,p in DEFENCE]

def coding_rubric():
    return [dict(key=k,title=t,maximum=m) for k,t,m in CODING]

def meeting_url(text):
    if text and not MEET.fullmatch(text):
        raise ValueError("Use a Google Meet meeting URL, or leave it blank for an in-person session.")
    return text

def question_snapshot(post):
    return [{**q,"prompt":field(post,q["key"]+"_prompt",1200,True)}
            for q in defence_snapshot()]

def issue_challenge(session_id,scenario):
    if scenario not in SCENARIOS:
        raise ValueError("Select an approved scenario.")
    def generate(purpose):
        r=Random(int(salted_hmac(VERSION,f"{session_id}:{scenario}:{purpose}",algorithm="sha256").hexdigest(),16))
        language="python"
        if scenario=="capacity":
            old=r.randint(40,60)
            capacity=old-r.randint(12,20)
            max_a,max_b=r.randint(15,30),r.randint(15,30)
            a,b=r.randint(25,45),r.randint(18,35)
            values=dict(original_capacity=old,capacity=capacity,max_a=max_a,max_b=max_b,margin_a=a,margin_b=b)
            best=max((a*x+b*y,-x,-y) for x in range(max_a+1) for y in range(max_b+1) if 2*x+y<=capacity)
            control=dict(x=-best[1],y=-best[2],contribution=best[0])
            prompt="Adapt your inventory optimisation approach to the reduced capacity. Product A uses two storage units, B uses one. Maximise contribution with integer nonnegative quantities bounded by max_a and max_b; break ties by smaller A then B. Report quantities, contribution, feasibility and tests. Explain how to adapt the original project."
        elif scenario=="category":
            records=[["Dairy",r.randint(1,5),r.randint(20,45)],["Fresh produce",r.randint(1,5),r.randint(20,45)],
                     ["New category "+str(r.randint(1,99)),r.randint(1,5),r.randint(20,45)],["Dairy",r.randint(1,5),r.randint(20,45)]]
            values=dict(records=records)
            totals=defaultdict(int)
            for cat,q,p in records: totals[cat]+=q*p
            control=dict(sorted(totals.items()))
            prompt="Adapt your category aggregation to accept any category without hard-coding names. Each record is category, quantity, unit contribution (rand). Return contribution by category; test a further unseen category and reconcile the total."
        elif scenario=="expiry":
            values=dict(as_of="2026-06-20",batches=[["B1","2026-06-21",r.randint(2,15)],["B2",None,r.randint(2,15)],["B3","2026-06-20",r.randint(2,15)],["B4","2026-06-30",r.randint(2,15)]])
            control=dict(available=values["batches"][0][2]+values["batches"][3][2],unknown=["B2"],expired=["B3"])
            prompt="Modify batch availability to flag missing expiry dates without treating unknown stock as available. Each batch has ID, expiry date or None, and quantity. On or after expiry exclude it. Report available quantity, unknown and expired batch IDs and test boundary dates."
        elif scenario=="demand":
            n=r.randint(12,22);p=r.randint(4,7)/10;stock=round(n*p)
            values=dict(n=n,old_p=p-0.2,p=p,stock=stock,trials=5000,seed=r.randint(100,99999))
            tail=lambda probability:sum(comb(n,k)*probability**k*(1-probability)**(n-k) for k in range(stock+1,n+1))
            control=dict(old_risk=tail(values["old_p"]),new_risk=tail(p))
            prompt="Adapt your inventory risk model to the changed purchasing probability. Compute old and new exact binomial P(demand > stock), run a seeded Monte Carlo for the new probability, compare results and validate boundary cases. Explain assumptions."
        else:
            language="sql"
            setup,control=sql_fixture(r)
            # The issued fixture includes an extra genuine failed delivery attempt.
            extra=r.randint(350,950)
            setup+="\nINSERT INTO deliveries VALUES (5,1,"+str(extra)+",'failed');"
            for row in control:
                if row[0]==1:
                    row[4]+=extra;row[5]-=extra
            prompt="Adapt your order contribution query for an additional genuine failed delivery attempt. Return one row per completed order, sorted by ID: order_id, revenue_cents, cogs_cents, delivery_fee_cents, delivery_cost_cents, contribution_cents. Aggregate children before joining; any unknown delivery cost yields NULL cost and contribution. Test reconciliation."
            return dict(title=SCENARIOS[scenario],language=language,prompt=prompt,fixture=setup,starter="-- Adapt your query here.\n"),control
        return dict(title=SCENARIOS[scenario],language=language,prompt=prompt,fixture=python_prefix(values),starter="# Adapt your implementation here.\n"),control
    issued,expected=generate("issued")
    novel,novel_expected=generate("novel")
    return issued,dict(issued_control=expected,novel_fixture=novel["fixture"],novel_control=novel_expected)

def parse_coding(post):
    return {name:field(post,name,limit) for name,limit in (("code",6000),("explanation",2500),("evidence",3000))}

def parse_marks(post,rubric):
    marks={};evidence={}
    for q in rubric:
        k=q["key"];maximum=q["maximum"]
        score=field(post,k+"_mark",2,True)
        if score not in {str(n) for n in range(maximum+1)}:
            raise ValueError("Mark outside approved range.")
        marks[k]=int(score)
        evidence[k]=field(post,k+"_verification",4000,True)
    return marks,evidence,field(post,"feedback",4000,True)
