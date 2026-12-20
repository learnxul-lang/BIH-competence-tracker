"""Staff/reference CI implementations, not learner starter code."""
import math

def numeric(value):
    return type(value) in (int,float) and math.isfinite(value)

def demand_summary(rows):
    valid = []
    for row in rows:
        if len(row)==3 and all(numeric(v) for v in row) and int(row[1])==row[1] and 0<=row[1]<=23 and row[2]>=0:
            valid.append(row[2])
    return [len(valid),len(rows)-len(valid),round(sum(valid)/len(valid),2) if valid else None]

def inventory(stock,demand,order):
    h=max(0,demand-stock-order)
    e=max(0,stock+order-demand)
    return [h,e,15*h+5*e,max(0,demand-stock)]

def defect_report(population,indices):
    if not population or not indices or any(type(i) is not int or not 0<=i<len(population) for i in indices):
        return None
    if len(set(indices))!=len(indices) or any(type(v) is not int or v not in (0,1) for v in population):
        return None
    a=100*sum(population)/len(population)
    b=100*sum(population[i] for i in indices)/len(indices)
    return [round(a,2),round(b,2),round(b-a,2)]

def delivery_report(rows):
    groups={}
    for region,promised,completed in rows:
        row=groups.setdefault(region,[0,0,0,None])
        if not numeric(promised) or not numeric(completed):
            row[1]+=1
        else:
            row[0]+=1
            row[2]+=int(completed<=promised)
    for row in groups.values():
        if row[0]:
            row[3]=round(100*row[2]/row[0],2)
    return groups
