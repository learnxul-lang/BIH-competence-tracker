"""Supplemental mastery and independent assessor fixtures.

Legacy catalogue bytes, pass rules and submitted exercise snapshots stay unchanged.
No learner code is executed on the server. The server secret derives fresh cases;
staff review remains mandatory and browser results remain advisory.
"""
import json
from math import comb, exp, erf, sqrt, isfinite
from collections import Counter
from random import Random
from django.utils.crypto import salted_hmac
from .python_assessment import validate_cases, validate_sql_cases

EVIDENCE = [["30+ household readings with units; raw-to-valid row reconciliation; three measurable questions; temperature/hour plots; confounding analysis.","20+ candidate orders across three demand scenarios; separate shortage/surplus costs; plot penalties and justify a decision.","1,000 synthetic defect flags; repeated sample estimates at 10, 50 and 100; biased-sample comparison; seeds and signed errors.","100 synthetic deliveries; valid/missing/on-time reconciliation by region; three KPIs; aggregate-only publication and bias review."],["Original relational schema with keys; paid/unknown/pending exclusions; reconcile selected amounts to source.","Include customers with no orders; demonstrate join multiplicity; verify one row per client and explain COUNT semantics.","Trace at least two CTE stages; compare known revenue against raw totals; justify thresholds and unknown amounts.","Check deterministic day/id ordering, equal timestamps and NULL exclusion; reproduce running totals manually; discuss leakage.","Audit duplicates versus legitimate repeated orders; reconcile total/known/missing counts; document treatment and consequences.","Parameterized extraction at two cutoffs; reconcile SQL and Python totals; plot results; demonstrate no future records leak."],["Compare frequency and first-seen order against an independent baseline; preserve input; analyse expected time/space.","Trace a realistic event sequence including empty take; verify FIFO and remaining queue; explain operation costs.","Measure midpoint probes on duplicates, absent thresholds and different sizes; compare with a linear boundary oracle.","Demonstrate stable ties, reversed and sorted sequences; show input unchanged; trace insertion steps.","Repeat timing measurements at several sizes; separate construction, lookups and memory; verify both implementations agree."],["Rank a synthetic catalogue; test scaling, zero vectors and ties; explain cosine versus distance and limitations.","Verify row/column labels and dimensions; reconcile revenue and units against manual calculations; separate revenue from profit.","Construct rotation, scale and shear; plot before/after; validate determinant and transformed coordinates; discuss interpolation.","Derive a solution by elimination; check residuals, rank and nonnegative feasibility; examine a singular or ill-conditioned case.","Plot residuals and fit; compare held-out error against a baseline; verify residual orthogonality and discuss extrapolation.","Validate transition column sums; check conservation of counts and stationary vector; compare multiple starting populations.","Show training centring, eigenvalues/variance, projection and reconstruction; compare PCA/SVD outputs and explain lost detail."],["Plot demand and revenue over valid domain; test both sides of delivery threshold; distinguish revenue from profit.","Derive marginal cost and compare finite differences at several step widths; plot tangent and exact next-unit cost.","Derive partials with units; plot a surface/contours; compare analytical and numerical gradients and a chain-rule example.","Compare competing models and outliers using MAE/MSE/RMSE; separately verify binary log loss; justify business metric.","Implement simultaneous updates; plot convergence at different learning rates; evaluate held-out error and compare least squares.","Verify feasible integer optimum and constraints; investigate capacity changes, ties and continuous optimum; derive price optimum.","Validate increasing timestamps; compare irregular-grid estimates and analytical integrals; quantify errors and missing-reading policy."],["Reconcile mutually exclusive groups and total; construct records; compare observed joint probability with independence assumption.","Show probability tree and total alert rate; compare multiple prevalence rates; explain sensitivity versus precision.","Plot both discrete distributions, compare SciPy and tails; investigate nonconstant rate or dependent defects.","Compare empirical and theoretical normal/exponential samples; verify interval bounds and units; explain interarrival assumptions.","Check probability weights; compare expected profit and downside probability for each stock quantity; compare supplier variability.","Use fixed seeds and multiple independent runs at 100,1000,10000 trials; compare binomial tail and empirical uncertainty.","Reconcile confusion matrix; compare thresholds/costs, class imbalance and calibration; select using validation and report separate test results."]]

def evidence_for(module, lab_id):
    return EVIDENCE[module-1][int(lab_id[-3:])-1]

def rng_for(user, revision, purpose):
    seed = salted_hmac("ds101-independent-v1.8", f"{user.pk}:{revision}:{purpose}").hexdigest()
    return Random(int(seed,16))

def fresh_cases(user, revision, module, lab, activity_key):
    """Generate server-derived cases once when a new exercise snapshot is created."""
    r = rng_for(user, revision, f"{module}:{activity_key}:assessor")
    j = int(lab["id"][-3:])
    a,b,c = (r.randint(3,17) for _ in range(3))
    rd=lambda x:round(x,6)
    def case(fn,args,expected):
        return dict(name="Independent generated case",function=fn,args=args,expected=expected)
    if module==1:
        if j==1: out=[case("demand_summary",[[[a,6,b],[a+1,8,c],[a,25,1]]],[2,1,round((b+c)/2,2)])]
        elif j==2:
            stock=a; demand=a+b; order=c
            short=max(0,demand-stock-order); surplus=max(0,stock+order-demand)
            out=[case("inventory",[stock,demand,order],[short,surplus,15*short+5*surplus,b])]
        elif j==3:
            pop=[1]*a+[0]*b; ids=list(range(a+b));r.shuffle(ids);ids=ids[:3]
            mean=100*a/(a+b); est=100*sum(pop[i] for i in ids)/len(ids)
            out=[case("defect_report",[pop,ids],[round(mean,2),round(est,2),round(est-mean,2)])]
        else:
            rows=[["X",a,a-1],["X",a,a+1],["Y",b,b],["Y",None,c]]
            out=[case("delivery_report",[rows],{"X":[2,0,1,50],"Y":[1,1,1,100]})]
    elif module==2:
        x=100+a*7;y=100+b*11;z=c*5; base=1000+a*10+b
        if j<=5:
            setup=("CREATE TABLE clients(id INTEGER PRIMARY KEY,region TEXT);"
                   "CREATE TABLE orders(id INTEGER PRIMARY KEY,client_id INTEGER REFERENCES clients(id),day INTEGER,amount INTEGER,status TEXT);"
                   f"INSERT INTO clients VALUES({base},'A'),({base+1},'B'),({base+2},'C');"
                   f"INSERT INTO orders VALUES(1,{base},1,{x},'paid'),(2,{base},2,{y},'paid'),(3,{base+1},2,{z},'pending'),(4,{base+1},3,NULL,'paid');")
            expected={1:[[1,x],[2,y]],2:[[base,2],[base+1,2],[base+2,0]],3:[[base,x+y]],4:[[1,1,x],[2,2,x+y],[3,2,x+y+z]],5:[[4,3,1]]}[j]
            out=[dict(name="Independent generated SQL population",setup=setup,expected=expected)]
        else: out=[case("extract_totals",[[[base,1,x],[base,2,y],[base+1,3,z],[base+1,1,None]],2],[[base,x+y]])]
    elif module==3:
        if j==1:
            vals=[f"R{a}",f"S{b}",f"R{a}",f"T{c}"]
            out=[case("profile",[vals],[dict(Counter(vals)),list(dict.fromkeys(vals))])]
        elif j==2:
            x,y=f"A{a}",f"B{b}";out=[case("process_events",[[["take",None],["add",x],["add",y],["take",None]]],[[None,x],[y]])]
        elif j==3: out=[case("first_at_least",[[a,a+2,a+2,a+5],a+2],1)]
        elif j==4:
            vals=[[f"A{a}",b],[f"B{b}",b-1],[f"C{c}",b]]
            out=[case("stable_sort",[vals],sorted(vals,key=lambda v:v[1]))]
        else:
            vals=[a,a+b,a+b+c,a];queries=[a,a+b+c,-1]
            out=[case("compare_membership",[vals,queries],[1+3+4,[True,True,False]]),case("unique_in_order",[vals],[a,a+b,a+b+c])]
    elif module==4:
        if j==1: out=[case("compare",[[a,0],[0,b]],[rd(sqrt(a*a+b*b)),0])]
        elif j==2: out=[case("plan",[[[a,b]],[c,10],[[a,b]],[[2,1],[1,3]]],[[a*c+b*10],[[2*a+b,a+3*b]]])]
        elif j==3: out=[case("transform",[[[a,b],[b,c]],[[1,2],[0,1]]],[[[a+2*b,b],[b+2*c,c]],1])]
        elif j==4: out=[case("solve_resources",[[[2,1],[1,1]],[2*a+b,a+b]],[2,[a,b],True])]
        elif j==5: out=[case("fit_sales",[[1,2,3],[a+b,a+2*b,a+3*b]],[a,b,0])]
        elif j==6: out=[case("retention",[[[.75,.25],[.25,.75]],[4*a,4*b],1],[3*a+b,a+3*b])]
        else:
            vals=[[a,b],[a+2,b+2],[a+4,b+4]]
            out=[case("reduce_data",[vals,1],[1,vals])]
    elif module==5:
        if j==1:
            p=a*4;basket=140+b
            out=[case("retail",[p,basket],[200-2*p,p*(200-2*p),30 if basket<150 else 0])]
        elif j==2: out=[case("cost_report",[a],[rd(500+10*a+.05*a*a),rd(10+.1*a),rd(10+.1*a+.05)])]
        elif j==3: out=[case("sensitivity",[a,b],[rd(20+3*a+2*b+.1*a*b),[rd(3+.1*b),rd(2+.1*a)]])]
        elif j==4: out=[case("losses",[[a,b,c],[a+1,b-1,c+1]],[1,1,1])]
        elif j==5:
            x=[1,2];y=[a,b];eta=.05;intercept=eta*(a+b);w=eta*(a+2*b)
            out=[case("train",[x,y,eta,1],[rd(intercept),rd(w),rd(((intercept+w-a)**2+(intercept+2*w-b)**2)/2)])]
        elif j==6:
            wood=a+b;slots=b+c
            best=max((50*x+30*y,-x,-y) for x in range(slots+1) for y in range(slots+1) if 2*x+y<=wood and x+y<=slots)
            out=[case("optimise",[wood,slots],[-best[1],-best[2],best[0]])]
        else: out=[case("energy",[[0,a,a+b],[c,c+2,c+4]],[(c+1)*a+(c+3)*b])]
    else:
        if j==1:
            total=100;shirts=2*a;hoodies=2*b;both=min(a,b)
            u=shirts+hoodies-both
            out=[case("purchase_probabilities",[total,shirts,hoodies,both],[rd(u/100),rd(both/100),rd(1-u/100)])]
        elif j==2:
            prior=a/100;sensitivity=.8;fpr=b/100
            out=[case("fraud_posterior",[prior,sensitivity,fpr],rd(prior*sensitivity/(prior*sensitivity+(1-prior)*fpr)))]
        elif j==3:
            p=a/20;k=2;n=5;rate=b/2
            out=[case("binomial_probability",[n,k,p],rd(comb(n,k)*p**k*(1-p)**(n-k))),case("poisson_probability",[0,rate],rd(exp(-rate)))]
        elif j==4: out=[case("normal_acceptance",[a,2,a-2,a+2],rd(erf(1/sqrt(2)))),case("arrival_probability",[.1,b],rd(1-exp(-.1*b)))]
        elif j==5:
            x=a;y=a+2*b;out=[case("risk_summary",[[x,y],[.5,.5]],[a+b,b*b,b])]
        elif j==6:
            seed=r.randint(1000,10000000);rr=Random(seed);p=a/20;visitors=5;stock=2;trials=100
            hits=sum(sum(rr.random()<p for _ in range(visitors))>stock for _ in range(trials))
            out=[case("simulate_stockout",[visitors,p,stock,trials,seed],rd(hits/trials))]
        else:
            out=[case("evaluate_threshold",[[1,0,1,0],[.9,.7,.4,.1],.5,a*10,b*100],dict(tp=1,fp=1,tn=1,fn=1,precision=.5,recall=.5,accuracy=.5,total_cost=20*a+100*b))]
    # Public repository cases are regression examples, not secret tests. Fresh cases
    # are held in the authorised reviewer snapshot; retain the old examples too.
    combined=lab["assessor_tests"]+out
    validator=validate_sql_cases if lab.get("language")=="sql" else validate_cases
    return validator(json.dumps(combined))

def mastery_questions(user, revision, module, variant):
    """Three additional numeric/code-reasoning challenges per module, ungraded."""
    r=rng_for(user,revision,f"mastery:{module}:{variant}")
    a,b,c=(r.randint(4,20) for _ in range(3))
    qs={
      1:[(f"Of {a+b} valid deliveries, {a} are on time. Give the percentage (not proportion).",100*a/(a+b),"100 × on time / valid total"),
         (f"Population mean {a}; sample mean {b}. Give signed sampling error.",b-a,"Sample mean minus population mean"),
         (f"Baseline absolute error {a}; new error {b}. Give signed error reduction (baseline − new).",a-b,"Positive reduction means improvement")],
      2:[(f"A parent key has {a} child rows in one table and {b} in another. How many joined pairs?",a*b,"Multiply child cardinalities"),
         (f"A LEFT JOIN keeps {a} parents with one child and {b} without children. COUNT(child_id)?",a,"NULL placeholders are excluded"),
         (f"Rows have amounts {a}, NULL, {b}, {c}. What does AVG(amount) return?",(a+b+c)/3,"Divide by three known values")],
      3:[(f"How many unordered distinct pairs can be made from {a} products?",a*(a-1)/2,"n(n−1)/2"),
         (f"A linear search scans {a} records for an absent ID. Equality checks?",a,"Every element is checked"),
         (f"For sorted list [0,{a},{a},{a+b}], first index with value at least {a} (zero-based)?",1,"Return the leftmost qualifying index")],
      4:[(f"Vector ({a},0) is perpendicular to (0,{b}). Their dot product?",0,"Multiply matched components and sum"),
         (f"Sell {a} items at R{b} and {c} items at R10. Total revenue in rand?",a*b+10*c,"Quantity-price dot product"),
         (f"Matrix [[{a},1],[0,{b}]]: determinant?",a*b,"ad−bc")],
      5:[(f"Marginal cost derivative 10+0.1q at q={a}?",10+.1*a,"Substitute the quantity"),
         (f"For loss (w−3)^2, w={a}, learning rate .25, next weight?",a-.5*(a-3),"Subtract .25 × 2(w−3)"),
         (f"Constant power {a} kW for {b} hours: energy in kWh?",a*b,"Integrate the rate over time")],
      6:[(f"Among 100 shoppers, {a+b} bought shirts, {b+c} hoodies, {b} both. Give union probability.",(a+b+c)/100,"Subtract overlap once and divide by total"),
         (f"Binomial trials n={a}, probability .2. Expected successes?",.2*a,"np"),
         (f"Two equally likely delivery times {a} and {a+2*b} days. Standard deviation?",b,"Each is b days from the mean")]
    }[module]
    return [{"prompt":q,"expected":v,"explanation":e} for q,v,e in qs]

def mark_number(raw, expected):
    try:
        value=float(raw)
        return isfinite(value) and abs(value-expected)<=max(.0005,abs(expected)*1e-5)
    except (ValueError,TypeError,OverflowError):
        return False
