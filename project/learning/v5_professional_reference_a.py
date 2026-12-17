"""CI-only trusted references for professional review."""
def enrolment_audit(students, courses, enrolments):
    s=set(students); cs=set(courses); seen=set(); counts={k:0 for k in courses}; rejected=[]
    for i,(a,b) in enumerate(enrolments):
        if a not in s or b not in cs or (a,b) in seen:rejected.append(i);continue
        seen.add((a,b));counts[b]+=1
    return dict(counts=counts,rejected=rejected)

def customer_totals(customers, orders):
    import sqlite3
    with sqlite3.connect(":memory:") as db:
        db.executescript("CREATE TABLE customer(id TEXT PRIMARY KEY); CREATE TABLE orders(customer TEXT,amount INTEGER);")
        db.executemany("INSERT INTO customer VALUES (?)",[(x,) for x in customers]);db.executemany("INSERT INTO orders VALUES (?,?)",orders)
        return [list(r) for r in db.execute("SELECT c.id,COUNT(o.amount),COALESCE(SUM(o.amount),0) FROM customer c LEFT JOIN orders o ON c.id=o.customer GROUP BY c.id ORDER BY c.id")]

def extract_sales(records, region, minimum):
    import sqlite3
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE sales(id TEXT,region TEXT,amount INTEGER)");db.executemany("INSERT INTO sales VALUES (?,?,?)",records)
        return [list(r) for r in db.execute("SELECT id,amount FROM sales WHERE region=? AND amount>=? ORDER BY id",(region,minimum))]

def dictionary_gaps(fields):
    required=("name","type","unit","definition","owner");out=[]
    for r in fields:
        missing=[k for k in required if not isinstance(r.get(k),str) or not r[k].strip()]
        if type(r.get("nullable")) is not bool:missing.append("nullable")
        if missing:out.append([r.get("name"),missing])
    return out

def retention_decisions(records, active_days, retention_days):
    return [[i,"invalid" if a<0 else "hold" if h else "active" if a<=active_days else "archive" if a<=retention_days else "review"] for i,a,h in records]

def accountability(assets):
    return sorted([[a,[k for k,v in zip(("owner","steward","custodian"),(o,s,c)) if not v]] for a,o,s,c in assets if not all((o,s,c))])

def privacy_mask(identifiers):
    a=["*"*(len(x)-2)+x[-2:] if len(x)>4 else "*"*len(x) for x in identifiers]
    return dict(masked=a,collisions=sorted({x for x in a if a.count(x)>1}))

def role_decisions(allow, deny, requests):
    decisions=[a in allow.get(r,[]) and a not in deny.get(r,[]) for r,a in requests]
    return dict(decisions=decisions,denied=[i for i,v in enumerate(decisions) if not v])

def privacy_review(records):
    keys=("purpose","retention","access","notice")
    return [[r["id"],[k for k in keys if r.get(k) is not True]] for r in records if any(r.get(k) is not True for k in keys)]

def quality_profile(records):
    missing=invalid=duplicates=bad=0;seen=set()
    for ident,m,s in records:
        miss=sum(v is None for v in (ident,m,s)); inv=int(m is not None and (type(m) is not int or not 0<=m<=100))+int(s is not None and type(s) is not bool); dup=int(ident is not None and ident in seen)
        if ident is not None:seen.add(ident)
        missing+=miss;invalid+=inv;duplicates+=dup;bad+=bool(miss or inv or dup)
    return dict(missing=missing,invalid=invalid,duplicates=duplicates,bad_rows=bad)

def csv_quality(text):
    import csv,io,re
    reader=csv.DictReader(io.StringIO(text));valid=[];duplicate=[];rejected=[];seen={}
    for i,r in enumerate(reader):
        ident=(r.get("id") or "").strip();m=(r.get("mark") or "").strip()
        if not ident or not re.fullmatch(r"[0-9]+",m) or int(m)>100:rejected.append(i);continue
        v=int(m)
        if ident in seen:(duplicate if seen[ident]==v else rejected).append(i)
        else:seen[ident]=v;valid.append([ident,v])
    return dict(valid=valid,duplicate=duplicate,rejected=rejected)

def quality_change(before, after):
    def q(a):
        return [len(a),100*sum(x is not None for x in a)/len(a) if a else None,100*sum(type(x) in (int,float) and 0<=x<=100 for x in a)/len(a) if a else None]
    a,b=q(before),q(after)
    return dict(before=[a[0]]+[round(x,2) if x is not None else None for x in a[1:]],after=[b[0]]+[round(x,2) if x is not None else None for x in b[1:]],change=[round(b[i]-a[i],2) if a[i] is not None and b[i] is not None else None for i in (1,2)])

def ingestion_audit(sources):
    out=[]
    for name,rows in sorted(sources.items()):
        a=[q for i,q in rows if isinstance(i,str) and i and type(q) is int and q>=0]
        out.append([name,len(a),len(rows)-len(a),sum(a)])
    return dict(sources=out,total=sum(r[3] for r in out))

def transform_audit(records):
    seen={};revenue=[];duplicate=[];rejected=[]
    for i,(ident,q,p) in enumerate(records):
        if ident is None or type(q) is not int or type(p) is not int or min(q,p)<0:rejected.append(i);continue
        if ident in seen:(duplicate if seen[ident]==(q,p) else rejected).append(i)
        else:seen[ident]=(q,p);revenue.append([ident,q*p])
    return dict(revenues=revenue,duplicates=duplicate,rejected=rejected)

def versioned_load(initial, incoming):
    data={i:(v,x) for i,v,x in initial};inserted=updated=ignored=0
    for i,v,x in incoming:
        if i not in data:inserted+=1;data[i]=(v,x)
        elif v>data[i][0]:updated+=1;data[i]=(v,x)
        else:ignored+=1
    return dict(rows=[[i,v,x] for i,(v,x) in sorted(data.items())],inserted=inserted,updated=updated,ignored=ignored)

def business_metrics(revenue, expenses, visits, purchases):
    return dict(profit=revenue-expenses,margin=round(100*(revenue-expenses)/revenue,2) if revenue else None,conversion=round(100*purchases/visits,2) if visits else None)

def dashboard_slice(records, categories, months):
    rows=[]
    for m in months:
        a=[v for mm,c,v in records if mm==m and c in categories and v is not None];rows.append([m,len(a),sum(a) if a else None])
    valid=[r[2] for r in rows if r[2] is not None]
    return dict(monthly=rows,total=sum(valid) if valid else None)

def period_report(before, after):
    def rate(rows):
        den=sum(n for k,n in rows);return sum(k for k,n in rows)/den if den else None
    a,b=rate(before),rate(after)
    return dict(before=round(a*100,2) if a is not None else None,after=round(b*100,2) if b is not None else None,pp=round((b-a)*100,2) if a is not None and b is not None else None,relative=round((b-a)/a*100,2) if a not in (None,0) and b is not None else None)

def architecture_decision(workloads):
    return [[i,"relational" if t else "object" if r else "warehouse" if a else "review"] for i,t,r,a in workloads]

def versioned_objects(uploads, requests):
    store={}
    for k,v in uploads:store.setdefault(k,[]).append(v)
    out=[]
    for k,n in requests:
        a=store.get(k,[]);out.append(a[-1] if n is None and a else a[n-1] if type(n) is int and 1<=n<=len(a) else None)
    return out

def storage_tradeoff(gb, copies, storage_rate, retrieval_gb, retrieval_rate, transfer_gb, transfer_rate):
    a=gb*copies*storage_rate;b=retrieval_gb*retrieval_rate;c=transfer_gb*transfer_rate
    return dict(storage=round(a,2),retrieval=round(b,2),transfer=round(c,2),total=round(a+b+c,2))

def chart_audit(a, b, baseline):
    return dict(change=round(100*(b-a)/a,2) if a else None,height_ratio=round((b-baseline)/(a-baseline),2) if a>baseline and b>=baseline else None)

def report_evidence(records):
    out=[]
    for p,n,k,m in records:
        if min(n,k,m)<0 or m>n or k>n-m:out.append([p,None,None,None]);continue
        o=n-m;out.append([p,o,round(100*k/o,2) if o else None,round(100*o/n,2) if n else None])
    return out

def forecast_scenarios(central, lower, upper, actual):
    if not lower<=central<=upper:return None
    return dict(downside=central-lower,upside=upper-central,error=abs(actual-central) if actual is not None else None)

def prepared_totals(rows, aliases):
    seen={};totals={};duplicate=[];rejected=[]
    for i,(ident,c,a) in enumerate(rows):
        k=aliases.get(c.strip().lower()) if isinstance(c,str) else None
        if not ident or k is None or type(a) is not int or a<0:rejected.append(i);continue
        if ident in seen:(duplicate if seen[ident]==(k,a) else rejected).append(i)
        else:seen[ident]=(k,a);totals[k]=totals.get(k,0)+a
    return dict(totals=totals,duplicates=duplicate,rejected=rejected,retained=len(seen))

def group_investigation(rows):
    from statistics import median
    groups=sorted({g for g,v in rows});out=[]
    for g in groups:
        values=[v for k,v in rows if k==g];a=[v for v in values if v is not None]
        out.append([g,len(a),len(values)-len(a),median(a) if a else None,max(a)-min(a) if a else None])
    return dict(groups=out,observed=sum(r[1] for r in out))

def portfolio_reconciliation(raw_count, accepted, duplicates, rejected, source_totals, reported_totals):
    keys=set(source_totals)|set(reported_totals);diff=sorted(k for k in keys if k not in source_totals or k not in reported_totals or source_totals[k]!=reported_totals[k]);ok=raw_count==accepted+duplicates+rejected
    return dict(counts=ok,differences=diff,reconciled=ok and not diff)
