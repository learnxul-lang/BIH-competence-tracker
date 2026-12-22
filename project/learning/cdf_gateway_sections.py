"""Pinned synthetic CDF assessment contracts; no learner code execution."""
import csv
import hashlib
import io
import re
from random import Random
from django.utils.crypto import salted_hmac
from .cdf_gateway import VERSION

LIMITS = {"code": 6000, "explanation": 2500, "evidence": 3000}
PROJECT_FIELDS = {"repository": 300, "digest": 64, "reproduction": 4000,
                  "preparation": 4000, "analysis": 4000, "findings": 4000, "validation": 4000}
CRITERIA = {
    "B": (("b1","Python programming",7),("b2","NumPy analysis",7),
          ("b3","Pandas manipulation",7),("b4","Data quality and integration",7),
          ("b5","Visualization and interpretation",7)),
    "C": (("c1","Problem framing and provenance",4),("c2","Cleaning and integration",7),
          ("c3","Analysis and visualization",8),("c4","Evidence-based findings",5),
          ("c5","Reproducibility and independent validation",6)),
    "D": (("d1","Oral technical defence",7),("d2","Live modification and testing",8)),
}
DURATIONS = {"B":120, "C":10080, "D":30}
MINIMUM = {"B":21,"C":18,"D":9}

def rng_for(user_id, attempt_id, purpose):
    return Random(int(salted_hmac(VERSION, f"{user_id}:{attempt_id}:{purpose}", algorithm="sha256").hexdigest(),16))

def prefix(**values):
    return "\n".join(f"{k} = {v!r}" for k,v in values.items()) + "\n"

def practical_fixture(r):
    values = [r.randint(-5,20) for _ in range(7)] + [0]
    matrix = [[r.randint(1,30) for _ in range(3)] for _ in range(4)]
    rows = [{"team":team,"hours":r.randint(1,10),"tasks":r.randint(1,20)}
            for team in ["A","B","A","B","C","C"]]
    raw = [{"id":1,"team":" A ","score":r.randint(20,90)},{"id":2,"team":"b","score":None},
           {"id":3,"team":"B","score":r.randint(20,90)},{"id":4,"team":"A","score":120}]
    raw.append(dict(raw[0]))
    series = [r.randint(10,35) for _ in range(5)] + [r.randint(70,100)]
    groups = {t:sum(x["tasks"] for x in rows if x["team"]==t) for t in ["A","B","C"]}
    cleaned = [{"id":x["id"],"team":x["team"].strip().upper(),"score":x["score"]}
               for x in raw[:4] if x["score"] is not None and 0<=x["score"]<=100]
    ordered = sorted(series)
    controls = [
        (prefix(values=values), {"count":len([x for x in values if x>=0]),"total":sum(x for x in values if x>=0)}),
        (prefix(matrix=matrix), {"shape":[4,3],"rows":[sum(x) for x in matrix],"columns":[sum(x) for x in zip(*matrix)]}),
        (prefix(rows=rows),groups),
        (prefix(raw=raw),cleaned),
        (prefix(minutes=series),{"mean":sum(series)/len(series),"median":(ordered[2]+ordered[3])/2,"count":len(series)}),
    ]
    return controls

def task(key, title, prompt, fixture, starter):
    return dict(key=key,title=title,prompt=prompt,fixture=fixture,starter=starter,language="python")

def issue_practical(user_id, ident):
    public = practical_fixture(rng_for(user_id,ident,"B:issued"))
    novel = practical_fixture(rng_for(user_id,ident,"B:review"))
    prompts = [
        ("Using values, implement a reusable function returning the count and total of nonnegative integers (zero counts). Test empty and all-negative input. Explain your loop or comprehension.","# values is supplied\n"),
        ("Using matrix, create a NumPy array, report shape, row sums and column sums. Validate the dimensions and explain the axes.","import numpy as np\n"),
        ("Using rows, build a DataFrame, compute total tasks per team, sorted by team, and verify the grouped total matches the raw total. Explain the grain.","import pandas as pd\n"),
        ("Using raw, preserve the source, remove exact duplicates, normalize team labels by stripping and uppercasing, reject missing or out-of-range scores (valid 0–100). Report accepted records and reasons for exclusions. Reconcile counts.","import pandas as pd\n"),
        ("Using minutes, compute mean, median and count, produce a labelled boxplot of delivery durations with units, and explain the effect of the largest observation. Do not claim causation.","import matplotlib.pyplot as plt\n"),
    ]
    tasks=[]; review={}
    for (key,title,_),(prompt,starter),(fixture,expected),(review_fixture,review_expected) in zip(CRITERIA["B"],prompts,public,novel):
        tasks.append(task(key,title,prompt,fixture,starter))
        review[key]=dict(fixture=review_fixture,issued_expected=expected,novel_expected=review_expected,
            rubric="Correct implementation /4, independent validation /2, interpretation /1. Independently rerun in disposable isolation; inspect charts and explanations manually.")
    return {"tasks":tasks}, review

def dataset(r):
    out=io.StringIO(newline="")
    writer=csv.writer(out,lineterminator="\n")
    writer.writerow(["event_id","participant_id","team","hours","tasks","score"])
    rows=[]
    for i in range(1,41):
        rows.append([i,r.randint(1,15),r.choice(["A","B","C"," a ","b"]),r.randint(1,12),r.randint(0,9),r.randint(20,100)])
    rows[3][5]="";rows[8][5]=105;rows.append(rows[1][:])
    writer.writerows(rows)
    return out.getvalue()

def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def issue_project(user_id, ident):
    data=dataset(rng_for(user_id,ident,"C:issued"))
    novel=dataset(rng_for(user_id,ident,"C:review"))
    return {"csv":data,"digest":sha(data),"title":"BIH Community Data Investigation",
            "prompt":"Investigate fictional participant activity. Preserve the issued CSV; define observation grain and data-quality rules, reconcile counts, analyze team performance and create labelled charts. Report at least five evidence-based findings, limitations and reproducible tests. Submit a pinned GitHub commit and exact dataset digest."}, {
            "csv":novel,"digest":sha(novel),"rubric":"Inspect the exact commit and issued CSV; independently rerun against issued and novel data, check raw-data preservation, chart semantics and conclusions. Record evidence for each criterion."}

def issue_defence(user_id, ident):
    r=rng_for(user_id,ident,"D:issued"); n=rng_for(user_id,ident,"D:review")
    values=[r.randint(1,100),None,0,r.randint(1,100),-1,101]
    other=[None,n.randint(1,100),100,0,-2,102]
    return {"tasks":[task("d2","Live data-validation modification",
            "Modify a score-validation function to return valid scores (0–100 inclusive) and count rejected missing or out-of-range values. Preserve input order, do not mutate it, and explain your tests.",prefix(scores=values),"# scores is supplied\n")],
            "oral_prompts":["Explain the grain and missing-value policy in your submitted project.","Reproduce one calculation and explain its limitation.","Explain a validation test and how your project handles unfamiliar data."]}, {
            "d2":{"fixture":prefix(scores=other),"issued_expected":{"valid":[x for x in values if x is not None and 0<=x<=100],"rejected":3},"novel_expected":{"valid":[x for x in other if x is not None and 0<=x<=100],"rejected":3}},
            "d1":{"rubric":"Project-specific reasoning /3, reproduction /2, limitations and validation /2. Record contemporaneous oral evidence."}}

def field(post,key,limit,required=False):
    values=post.getlist(key)
    if len(values)!=1 or len(values[0])>limit or (required and not values[0].strip()):
        raise ValueError(f"Invalid or missing field: {key}.")
    return values[0]

COMMIT = re.compile(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/commit/[0-9a-fA-F]{40}\Z")
def parse_answers(section,post,issued,final=False):
    if section=="C":
        answers={k:field(post,k,v,required=final) for k,v in PROJECT_FIELDS.items()}
        if final and (not COMMIT.fullmatch(answers["repository"]) or answers["digest"]!=issued["digest"]):
            raise ValueError("Provide an exact HTTPS GitHub commit URL and the issued SHA-256.")
        return answers
    return {q["key"]:{k:field(post,q["key"]+"_"+k,v) for k,v in LIMITS.items()} for q in issued["tasks"]}

def parse_grade(section,post):
    marks={}; evidence={}
    for key,title,maximum in CRITERIA[section]:
        value=field(post,key,3,True)
        if value not in {str(i) for i in range(maximum+1)}:
            raise ValueError("Mark outside criterion allocation.")
        marks[key]=int(value)
        evidence[key]=field(post,key+"_verification",4000,True).strip()
    if section=="C" and sum(marks.values())>0 and field(post,"repository_verified",3)!="yes":
        raise ValueError("Verify the pinned commit and issued digest before awarding marks.")
    if section in {"B","D"} and sum(marks.values())>0 and field(post,"independent_verified",3)!="yes":
        raise ValueError("Independently verify the work before awarding marks.")
    return marks,evidence,field(post,"feedback",4000,True).strip()
