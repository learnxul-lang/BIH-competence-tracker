"""Trusted CI-only references; never execute learner code."""
def group_report(records):
    groups={}
    for t,m,v in records:
        a=groups.setdefault((t,m),[])
        if v is not None:a.append(v)
    all_values=[v for a in groups.values() for v in a]
    return dict(groups=[[t,m,len(a),sum(a),round(sum(a)/len(a),3) if a else None] for (t,m),a in sorted(groups.items())],overall_mean=round(sum(all_values)/len(all_values),3) if all_values else None)

def derive_costs(records):
    result=[]
    for mass,unit,rate,revenue in records:
        if mass is None or rate is None or mass<0 or rate<0 or unit not in ("g","kg"):result.append([None,None,None]);continue
        cost=mass/(1000 if unit=="g" else 1)*rate; profit=None if revenue is None else revenue-cost
        result.append([round(cost,2),None if profit is None else round(profit,2),None if revenue in (None,0) else round(100*profit/revenue,2)])
    return result

def quality_rules(records):
    seen=set();result=[]
    for r in records:
        ident,p,start,end=(r.get(k) for k in ("id","percentage","start","end")); f=[]
        if any(x is None for x in (ident,p,start,end)):f.append("missing")
        if p is not None and (type(p) not in (int,float) or not 0<=p<=100):f.append("range")
        if ident is not None and ident in seen:f.append("duplicate")
        if ident is not None:seen.add(ident)
        if start is not None and end is not None and end<start:f.append("dates")
        result.append(f)
    return result

def missing_sensitivity(values):
    a=[v for v in values if v is not None]; mean=round(sum(a)/len(a),3) if a else None
    return dict(observed=len(a),missing=len(values)-len(a),observed_mean=mean,zero_mean=round(sum(a)/len(values),3) if values else None,imputed_mean=mean)

def deduplicate_orders(records):
    groups={};duplicate=[];rejected=[]
    for i,r in enumerate(records):
        if r[0] is None:rejected.append(i);continue
        g=groups.setdefault(r[0],[])
        if any(records[j]==r for j in g):duplicate.append(i)
        else:g.append(i)
    kept=[]
    for g in groups.values():(kept if len(g)==1 else rejected).extend(g)
    return dict(kept=sorted(kept),duplicate=duplicate,rejected=sorted(rejected))

def standardize_records(records, aliases):
    import re
    from datetime import date
    valid=[];rejected=[]
    for i,(c,m,u,d) in enumerate(records):
        try:
            if c.strip().lower() not in aliases or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",m) or u not in ("g","kg") or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",d):raise ValueError()
            valid.append([aliases[c.strip().lower()],round(float(m)*(1000 if u=="kg" else 1),3),date.fromisoformat(d).isoformat()])
        except ValueError:rejected.append(i)
    return dict(valid=valid,rejected=rejected)

def join_sales(orders, products):
    lookup=dict(products)
    if len(lookup)!=len(products):return None
    matched=[];unmatched=[]
    for ident,p,q in orders:
        if p in lookup:matched.append([ident,q*lookup[p]])
        else:unmatched.append(ident)
    return dict(matched=matched,unmatched=unmatched,total=sum(x[1] for x in matched))

def clean_pipeline(records, aliases):
    import re
    cleaned=[];duplicates=[];rejected=[];seen={}
    for i,(ident,c,q) in enumerate(records):
        ident=ident.strip();c=c.strip().lower()
        if not ident or c not in aliases or not re.fullmatch(r"[0-9]+",q.strip()):rejected.append(i);continue
        row=[ident,aliases[c],int(q)]
        if ident in seen:(duplicates if row==seen[ident] else rejected).append(i)
        else:seen[ident]=row;cleaned.append(row)
    return dict(cleaned=cleaned,duplicates=duplicates,rejected=rejected)

def chart_data(records, months):
    def observed(a):
        a=[x for x in a if x is not None]
        return sum(a) if a else None
    return dict(monthly=[observed([v for m,b,v in records if m==month]) for month in months],branches=[[branch,observed([v for m,b,v in records if b==branch])] for branch in sorted({b for m,b,v in records})])

def histogram_density(values, edges):
    if len(edges)<2 or any(b<=a for a,b in zip(edges,edges[1:])):return None
    counts=[0]*(len(edges)-1)
    for v in values:
        if v is None:continue
        for i,(a,b) in enumerate(zip(edges,edges[1:])):
            if a<=v<b or i==len(counts)-1 and v==b:counts[i]+=1;break
    n=sum(counts)
    return dict(counts=counts,density=[round(c/(n*(b-a)),4) if n else None for c,a,b in zip(counts,edges,edges[1:])],excluded=len(values)-n)

def paired_analysis(x, y):
    import math
    if len(x)!=len(y):return None
    a=[(v,w) for v,w in zip(x,y) if v is not None and w is not None];n=len(a);r=None
    if n>1:
        mx=sum(v for v,w in a)/n;my=sum(w for v,w in a)/n
        den=math.sqrt(sum((v-mx)**2 for v,w in a)*sum((w-my)**2 for v,w in a))
        if den:r=round(sum((v-mx)*(w-my) for v,w in a)/den,3)
    return dict(count=n,removed=len(x)-n,r=r)

def eda_summary(records):
    from statistics import median
    def stats(values):
        a=[v for v in values if v is not None]
        return [len(a),len(values)-len(a),round(sum(a)/len(a),3) if a else None,round(median(a),3) if a else None,min(a) if a else None,max(a) if a else None]
    groups=sorted({g for g,v in records})
    return dict(groups=[[g]+stats([v for h,v in records if h==g]) for g in groups],overall=stats([v for g,v in records]))

def compare_rates(before, after):
    def calc(a):
        n=sum(v is not None for v in a);k=sum(v is True for v in a);p=k/n if n else None
        return [k,n,len(a),round(p*100,2) if p is not None else None],p
    a,p=calc(before);b,q=calc(after)
    return dict(before=a,after=b,pp=round((q-p)*100,2) if p is not None and q is not None else None,relative=round((q-p)/p*100,2) if p not in (None,0) and q is not None else None)

def validate_bookings(records):
    seen=set();result=[]
    for r in records:
        ident,s,e=(r.get(k) for k in ("id","start","end"));errors=[]
        id_ok=type(ident) is int and ident>0;time_ok=all(type(x) is int and 0<=x<=1440 for x in (s,e))
        if not id_ok:errors.append("id")
        if not time_ok:errors.append("time")
        elif e<=s:errors.append("order")
        if id_ok and ident in seen:errors.append("duplicate")
        if id_ok:seen.add(ident)
        result.append(errors)
    return result

def detect_defect(candidate, cases):
    f={"correct":lambda x:10<=x<=20,"exclusive":lambda x:10<x<20,"lower_only":lambda x:x>=10,"upper_only":lambda x:x<=20}[candidate]
    return [x for x in cases if f(x)!=(10<=x<=20)]

def reproducible_transform(values, offset, factor):
    return dict(original=list(values),adjusted=[round((v+offset)*factor,3) if v is not None else None for v in values],observed=sum(v is not None for v in values))

def documentation_check(manifest, actual_fields):
    required=("purpose","inputs","outputs","setup","example","limitations")
    return dict(missing=[k for k in required if not isinstance(manifest.get(k),str) or not manifest[k].strip()],undocumented=sorted(set(actual_fields)-set(manifest.get("fields",[]))))
