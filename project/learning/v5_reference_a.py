"""Trusted CI-only references; never execute learner code."""
def inventory_batch(records):
    import re
    accepted=[]; rejected=[]
    for i,row in enumerate(records):
        if len(row)!=4:
            rejected.append(i); continue
        n,q,p,a=(v.strip() for v in row)
        if not n or not re.fullmatch(r"[+-]?[0-9]+",q) or not re.fullmatch(r"[+-]?[0-9]+",p) or int(p)<0 or a.lower() not in ("true","false"):
            rejected.append(i); continue
        accepted.append([n,int(q),int(p),a.lower()=="true",int(q)*int(p)])
    return dict(accepted=accepted,rejected=rejected)

def invoice(lines, discount, delivery):
    if type(discount) is not int or not 0<=discount<=100 or type(delivery) is not int or delivery<0: return None
    if any(len(r)!=2 or any(type(v) is not int or v<0 for v in r) for r in lines): return None
    s=sum(q*p for q,p in lines); d=(s*discount+50)//100; f=delivery if lines else 0
    return dict(subtotal=s,discount=d,delivery=f,total=s-d+f)

def eligibility(age, attendance, documents):
    if type(age) is not int or type(attendance) not in (int,float) or not 0<=age<=120 or not 0<=attendance<=100 or type(documents) is not bool: return "invalid"
    return [k for k,ok in [("age",18<=age<=65),("attendance",attendance>=80),("documents",documents)] if not ok]

def ledger(transactions):
    credit=debit=count=0; rejected=[]
    for i,v in enumerate(transactions):
        if type(v) is not int: rejected.append(i); continue
        count+=1
        if v>0: credit+=v
        elif v<0: debit-=v
    return dict(credit=credit,debit=debit,net=credit-debit,count=count,rejected=rejected)

def reconcile_rosters(a, b):
    aa,bb=list(dict.fromkeys(a)),list(dict.fromkeys(b))
    return dict(union=list(dict.fromkeys(a+b)),common=[x for x in aa if x in set(bb)],only_a=[x for x in aa if x not in set(bb)],only_b=[x for x in bb if x not in set(aa)])

def team_report(records):
    groups={}; rejected=[]
    for i,r in enumerate(records):
        t=r.get("team"); a=r.get("tasks")
        if not isinstance(t,str) or not t or not isinstance(a,list) or any(type(x) is not int or x<0 for x in a): rejected.append(i); continue
        g=groups.setdefault(t,dict(records=0,tasks=0,hours=0))
        g["records"]+=1; g["tasks"]+=len(a); g["hours"]+=sum(a)
    return dict(groups=groups,rejected=rejected)

def registration(record):
    import re
    out={}; errors=[]
    for k in ("name","age","attendance"):
        raw=record.get(k); value=None
        if isinstance(raw,str):
            t=raw.strip()
            if k=="name": value=t or None
            elif re.fullmatch(r"[0-9]+",t):
                n=int(t)
                if (16<=n<=80 if k=="age" else 0<=n<=100): value=n
        if value is None: errors.append(k)
        out[k]=value
    out["errors"]=errors
    return out

def participant_summary(records):
    counts={"distinction":0,"pass":0,"fail":0}; teams={}; valid={}; rejected=[]
    for i,r in enumerate(records):
        ident=r.get("id"); team=r.get("team"); mark=r.get("mark")
        if not isinstance(ident,str) or not ident or ident in valid or not isinstance(team,str) or not team or type(mark) is not int or not 0<=mark<=100: rejected.append(i); continue
        valid[ident]=mark; teams.setdefault(team,[]).append(mark)
        counts["distinction" if mark>=80 else "pass" if mark>=50 else "fail"]+=1
    return dict(counts=counts,teams={k:round(sum(v)/len(v),2) for k,v in teams.items()},top=sorted(k for k,v in valid.items() if v==max(valid.values())) if valid else [],rejected=rejected)

def matrix_profile(rows):
    import math
    n=len(rows); m=len(rows[0]) if rows else 0
    if any(len(r)!=m or any(type(x) not in (int,float) or not math.isfinite(x) for x in r) for r in rows): return None
    return dict(shape=[n,m],size=n*m,ndim=2,row_sums=[sum(r) for r in rows])

def quality_mask(values, status, low, high):
    if len(values)!=len(status) or low>high: return None
    mask=[x is not None and ok is True and low<=x<=high for x,ok in zip(values,status)]
    return dict(kept=[x for x,b in zip(values,mask) if b],rejected=[i for i,b in enumerate(mask) if not b],mask=mask)

def calibrate(matrix, offsets, factors):
    if not matrix:return []
    m=len(matrix[0])
    if not m or any(len(r)!=m for r in matrix) or len(offsets) not in (1,m) or len(factors) not in (1,m):return None
    return [[round((v+offsets[i if len(offsets)>1 else 0])*factors[i if len(factors)>1 else 0],2) for i,v in enumerate(r)] for r in matrix]

def variability(values, target):
    from statistics import mean,pstdev,stdev
    a=[v for v in values if v is not None]; n=len(a)
    return dict(count=n,missing=len(values)-n,mean=round(mean(a),3) if n else None,population_sd=round(pstdev(a),3) if n else None,sample_sd=round(stdev(a),3) if n>1 else None,bias=round(mean(a)-target,3) if n else None)

def performance_matrix(matrix, sizes):
    m=len(matrix[0]) if matrix else 0
    if len(matrix)!=len(sizes) or any(type(x) is not int or x<=0 for x in sizes) or any(len(r)!=m for r in matrix):return None
    totals=[sum(x for x in r if x is not None) for r in matrix]; counts=[sum(x is not None for x in r) for r in matrix]
    den=sum(c*w for c,w in zip(counts,sizes))
    return dict(team_totals=totals,week_totals=[sum(r[j] for r in matrix if r[j] is not None) for j in range(m)],counts=counts,weighted_mean=round(sum(t*w for t,w in zip(totals,sizes))/den,3) if den else None)

def table_schema(records):
    fields=("id","quantity","amount"); valid=[]; rejected=[]; seen=set(); extras=set()
    for i,r in enumerate(records):
        extras.update(set(r)-set(fields)); ident=r.get("id"); q=r.get("quantity"); a=r.get("amount")
        if not isinstance(ident,str) or not ident or ident in seen or type(q) is not int or q<0 or type(a) not in (int,float) or a<0: rejected.append(i);continue
        seen.add(ident); valid.append({k:r[k] for k in fields})
    return dict(valid=valid,rejected=rejected,unexpected=sorted(extras))

def import_records(csv_text, json_text, xml_text):
    import csv,json,io,re,xml.etree.ElementTree as ET
    try:
        reader=csv.DictReader(io.StringIO(csv_text))
        if reader.fieldnames!=["id","quantity"]:return None
        j=json.loads(json_text); root=ET.fromstring(xml_text)
        if not isinstance(j,list) or root.tag!="rows" or any(x.tag!="row" for x in root):return None
        rows=list(reader)+j+[{"id":r.findtext("id"),"quantity":r.findtext("quantity")} for r in root]; result=[]
        for r in rows:
            ident=r.get("id"); q=r.get("quantity")
            if not isinstance(ident,str) or not ident:return None
            if isinstance(q,str) and re.fullmatch(r"[0-9]+",q):q=int(q)
            if type(q) is not int or q<0:return None
            result.append(dict(id=ident,quantity=q))
        return dict(records=result,total=sum(r["quantity"] for r in result))
    except (ValueError,TypeError,AttributeError,ET.ParseError,csv.Error):return None

def profile_orders(records):
    a=[r["amount"] for r in records if r["amount"] is not None]; ids=[r["customer"] for r in records if r["customer"] is not None]
    return dict(rows=len(records),missing_amount=len(records)-len(a),distinct_customers=len(set(ids)),repeat_customer_rows=len(ids)-len(set(ids)),min=min(a) if a else None,max=max(a) if a else None)

def select_transactions(records, minimum, region, limit):
    rows=[r for r in records if r["region"]==region and r["amount"] is not None and r["amount"]>=minimum]
    return [r["id"] for r in sorted(rows,key=lambda r:(-r["amount"],r["id"]))[:limit]]
