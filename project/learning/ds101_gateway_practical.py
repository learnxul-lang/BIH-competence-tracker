"""Versioned Section B fixtures. Private reviewer fixtures never reach learners."""
import json
from collections import defaultdict
from math import comb, atan2, cos, sin, sqrt
from random import Random
from django.utils.crypto import salted_hmac

VERSION = "ds101-gateway-practical-v2.0.3"
DURATION_MINUTES = 120
TASKS = ("b1", "b2", "b3", "b4")
DIMENSIONS = {"correctness": 2, "validation": 2, "interpretation": 1}
LIMITS = {"code": 6000, "explanation": 2500, "evidence": 3000}

def sql_fixture(r):
    orders = [(1,"completed",r.randint(1200,2500)), (2,"completed",1500),
              (3,"cancelled",0), (4,"completed",2000)]
    items = [(1,1,2,r.randint(2500,4000),1700,200),(2,1,1,2600,1800,0),
             (3,2,3,1800,1200,100),(4,3,1,3000,2000,0),(5,4,2,1400,900,0)]
    deliveries = [(1,1,r.randint(900,1600),"failed"),(2,1,1800,"completed"),
                  (3,2,None,"completed"),(4,4,5000,"completed")]
    schema = """CREATE TABLE orders(order_id INTEGER PRIMARY KEY,status TEXT NOT NULL,delivery_fee_cents INTEGER NOT NULL);
CREATE TABLE order_items(item_id INTEGER PRIMARY KEY,order_id INTEGER REFERENCES orders(order_id),quantity INTEGER,unit_price_cents INTEGER,unit_cost_cents INTEGER,discount_cents INTEGER);
CREATE TABLE deliveries(delivery_id INTEGER PRIMARY KEY,order_id INTEGER REFERENCES orders(order_id),cost_cents INTEGER,status TEXT);"""
    def literal(v):
        return "NULL" if v is None else "'" + v.replace("'","''") + "'" if isinstance(v,str) else str(v)
    setup = schema + "\n" + "\n".join(
        "INSERT INTO "+name+" VALUES "+",".join("("+",".join(map(literal,row))+")" for row in values)+";"
        for name,values in (("orders",orders),("order_items",items),("deliveries",deliveries)))
    expected = []
    for oid,status,fee in orders:
        if status!="completed":
            continue
        revenue=sum(q*p-d for _,o,q,p,c,d in items if o==oid)
        cogs=sum(q*c for _,o,q,p,c,d in items if o==oid)
        costs=[c for _,o,c,_ in deliveries if o==oid]
        delivery=sum(costs) if costs and None not in costs else None
        expected.append([oid,revenue,cogs,fee,delivery,None if delivery is None else revenue+fee-cogs-delivery])
    return setup, expected

def algorithm_fixture(r):
    records = [[f"T{i:03d}",r.randrange(100,5000)] for i in range(1,9)]
    records += [records[1][:], [records[3][0],records[3][1]+100],
                records[0][:], [records[5][0],records[5][1]+200]]
    r.shuffle(records)
    seen = {}
    conflicts = set()
    exact = 0
    values = set()
    for ident,amount in records:
        if (ident,amount) in values:
            exact += 1
        values.add((ident,amount))
        if ident in seen and seen[ident]!=amount:
            conflicts.add(ident)
        seen.setdefault(ident,amount)
    return records, dict(first_seen=[[k,v] for k,v in seen.items()], conflicts=sorted(conflicts), exact_duplicates=exact)

def pca_fixture(r):
    # Eight observations with nonconstant features and differing scales.
    return [[r.randint(12,80),r.randint(40,180),r.randint(2,25)] for _ in range(8)]

def pca_control(matrix):
    """Independent three-feature covariance eigenvalues, using Jacobi rotations."""
    means=[sum(col)/len(matrix) for col in zip(*matrix)]
    centered=[[v-m for v,m in zip(row,means)] for row in matrix]
    variances=[sum(v*v for v in col)/(len(matrix)-1) for col in zip(*centered)]
    controls={}
    for name,scales in (("unscaled",[1.0]*3),("sample_standardised",[sqrt(v) if v else 1.0 for v in variances])):
        data=[[v/s for v,s in zip(row,scales)] for row in centered]
        a=[[sum(row[i]*row[j] for row in data)/(len(data)-1) for j in range(3)] for i in range(3)]
        for _ in range(80):
            i,j=max(((i,j) for i in range(3) for j in range(i+1,3)),key=lambda pair:abs(a[pair[0]][pair[1]]))
            if abs(a[i][j])<1e-10:
                break
            theta=0.5*atan2(2*a[i][j],a[j][j]-a[i][i])
            c,s=cos(theta),sin(theta)
            rotation=[[float(k==l) for l in range(3)] for k in range(3)]
            rotation[i][i]=rotation[j][j]=c
            rotation[i][j]=s
            rotation[j][i]=-s
            ar=[[sum(a[k][l]*rotation[l][m] for l in range(3)) for m in range(3)] for k in range(3)]
            a=[[sum(rotation[l][k]*ar[l][m] for l in range(3)) for m in range(3)] for k in range(3)]
        eigenvalues=sorted([max(0.0,a[i][i]) for i in range(3)],reverse=True)
        total=sum(eigenvalues)
        controls[name]={"eigenvalues_sample_covariance":[round(v,8) for v in eigenvalues],
            "first_two_retained_fraction":round(sum(eigenvalues[:2])/total,8) if total else 0,
            "mean_squared_reconstruction_error_all_entries":round(eigenvalues[2]*(len(data)-1)/(len(data)*3),8)}
    return {"column_means":means,"controls":controls,
            "note":"Equivalent component sign flips accepted. Population scaling changes eigenvalue units; use matching conventions. Reconstruction error here is averaged over all entries."}

def risk_fixture(r):
    n=r.randint(12,24)
    p=r.randint(3,7)/10
    stock=max(1,min(n-1,round(n*p)+r.randint(-2,2)))
    seed=r.randint(100,99999)
    fixture=dict(n=n,p=p,stock=stock,trials=5000,seed=seed)
    exact=sum(comb(n,k)*p**k*(1-p)**(n-k) for k in range(stock+1,n+1))
    return fixture, exact

def python_prefix(values):
    # Generated trusted literals only. No learner text is interpolated here.
    return "\n".join(f"{name} = {value!r}" for name,value in values.items())+"\n"

def issue_tasks(user_id, attempt_id):
    def rng(purpose):
        digest=salted_hmac(VERSION,f"{user_id}:{attempt_id}:{purpose}",algorithm="sha256").hexdigest()
        return Random(int(digest,16))
    def fixtures(r):
        sql,sql_expected=sql_fixture(r)
        records,alg_expected=algorithm_fixture(r)
        matrix=pca_fixture(r)
        risk,risk_expected=risk_fixture(r)
        return [
            (sql,sql_expected),
            (python_prefix({"records":records}),alg_expected),
            (python_prefix({"features":matrix}),pca_control(matrix)),
            (python_prefix(risk),risk_expected),
        ]
    public=fixtures(rng("learner"))
    novel=fixtures(rng("reviewer"))
    specs=[
        ("Order profitability","sql",30,
         "Return one row per completed order sorted by order_id: order_id, revenue_cents (quantity × price minus line discount), cogs_cents, delivery_fee_cents, delivery_cost_cents and contribution_cents. Aggregate each child before joining. If any delivery cost is unknown, both delivery cost and contribution are NULL. Exclude cancelled orders. Reconcile counts and amounts; explain missing costs and distinct failed attempts.",
         "-- Write your SELECT or CTE query here.\n"),
        ("Transaction integrity","python",25,
         "Using records (pairs of transaction ID and amount in cents), preserve the first-seen record per ID, flag every conflicting ID, and count exact repeated (ID, amount) observations. Print the first-seen list, sorted conflicts and duplicate count. Validate against edge cases. Benchmark a list-scan approach versus a dictionary/set approach on larger synthetic inputs; separate construction and lookup costs and discuss memory.",
         "# records is supplied by the fixture.\n"),
        ("Product feature analysis","python",35,
         "Using features (rows = products; columns = margin in cents, sales count, waste units), centre and justify scaling, compute PCA using NumPy, report the first two components and variance retained, reconstruct the scaled data and quantify reconstruction error. Validate shape, centring and variance; explain limitations and why PCA cannot establish causality.",
         "# features is supplied by the fixture.\nimport numpy as np\n"),
        ("Stock shortage risk","python",30,
         "Using n potential customers, independent purchase probability p, stock, trials and seed, compute P(demand > stock) exactly under the binomial model. Run seeded Monte Carlo with the supplied trial count, compare with theory and discuss sampling uncertainty and assumptions. Check boundary cases (stock zero and stock at least n).",
         "# n, p, stock, trials and seed are supplied by the fixture.\n"),
    ]
    tasks=[];review=[]
    for key,spec,learner,private in zip(TASKS,specs,public,novel):
        title,language,minutes,prompt,starter=spec
        tasks.append(dict(key=key,title=title,language=language,minutes=minutes,prompt=prompt,starter=starter,fixture=learner[0]))
        review.append(dict(key=key,fixture=private[0],issued_control=learner[1],novel_control=private[1],
            criterion="Correctness 0–2: reproduce correct results on issued and novel input. Validation 0–2: independent checks, edge cases and reproducibility. Interpretation 0–1: explain meaning, assumptions and limitations. Record observed independent evidence; browser reports alone are not grades."))
    return tasks,review

def parse_answers(post):
    answers={}
    for task in TASKS:
        record={}
        for name,limit in LIMITS.items():
            values=post.getlist(f"{task}_{name}")
            if len(values)!=1 or len(values[0])>limit:
                raise ValueError(f"{task}: provide each field once within its character limit.")
            record[name]=values[0]
        answers[task]=record
    return answers

def parse_grade(post):
    marks={};verification={}
    for task in TASKS:
        marks[task]={}
        for dimension,maximum in DIMENSIONS.items():
            values=post.getlist(f"{task}_{dimension}")
            if len(values)!=1 or values[0] not in {str(n) for n in range(maximum+1)}:
                raise ValueError("Every dimension requires a valid integer mark.")
            marks[task][dimension]=int(values[0])
        evidence=post.getlist(f"{task}_verification")
        if len(evidence)!=1 or not evidence[0].strip() or len(evidence[0])>4000:
            raise ValueError("Independent verification evidence is required for every task.")
        verification[task]=evidence[0].strip()
    feedback=post.getlist("feedback")
    if len(feedback)!=1 or not feedback[0].strip() or len(feedback[0])>4000:
        raise ValueError("Feedback is required (maximum 4000 characters).")
    return marks,feedback[0].strip(),verification
