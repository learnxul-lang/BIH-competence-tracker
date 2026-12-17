"""CI-only trusted statistical references."""
def sample_interval(values, sigma):
    import math
    a=[v for v in values if v is not None];n=len(a)
    if not n:return dict(n=0,mean=None,se=None,interval=None)
    m=sum(a)/n;se=sigma/math.sqrt(n)
    return dict(n=n,mean=round(m,3),se=round(se,3),interval=[round(m-1.96*se,3),round(m+1.96*se,3)])

def z_evidence(sample_mean, null_mean, sigma, n, alpha):
    import math
    if sigma<=0 or n<=0 or not 0<alpha<1:return None
    delta=sample_mean-null_mean;z=delta/(sigma/math.sqrt(n));p=math.erfc(abs(z)/math.sqrt(2))
    return dict(z=round(z,3),p=round(p,4),effect=delta,decision="reject" if p<alpha else "fail to reject")

def regression_evidence(x, y, prediction_x):
    n=len(x)
    if n!=len(y) or n<2:return None
    mx=sum(x)/n;my=sum(y)/n;den=sum((v-mx)**2 for v in x)
    if not den:return None
    b=sum((v-mx)*(w-my) for v,w in zip(x,y))/den;a=my-b*mx
    residuals=[w-(a+b*v) for v,w in zip(x,y)]
    return dict(intercept=round(a,3),slope=round(b,3),residuals=[round(v,3) for v in residuals],predictions=[round(a+b*v,3) for v in prediction_x],mae=round(sum(abs(v) for v in residuals)/n,3))

def density_check(counts, edges):
    if len(edges)!=len(counts)+1 or not counts or any(type(c) is not int or c<0 for c in counts) or any(b<=a for a,b in zip(edges,edges[1:])) or sum(counts)==0:return None
    n=sum(counts)
    return dict(density=[round(c/(n*(b-a)),4) for c,a,b in zip(counts,edges,edges[1:])],area=[round(c/n,4) for c in counts])

def accuracy_precision(readings, reference):
    import math
    from statistics import mean,stdev
    a=[v for v in readings if v is not None];n=len(a);m=mean(a) if n else None;sd=stdev(a) if n>1 else None
    return dict(mean=round(m,3) if m is not None else None,bias=round(m-reference,3) if m is not None else None,sample_sd=round(sd,3) if sd is not None else None,se=round(sd/math.sqrt(n),3) if sd is not None else None)

def quality_yield(mean, sigma, lower, upper, batch):
    import math
    if sigma<=0 or lower>upper or batch<0:return None
    def cdf(x):return (1+math.erf((x-mean)/(sigma*math.sqrt(2))))/2
    p=cdf(upper)-cdf(lower)
    return dict(probability=round(p,4),accepted=round(batch*p,2),rejected=round(batch*(1-p),2))

def approximation_error(n,p,k):
    import math
    if type(n) is not int or type(k) is not int or not 0<=k<=n or not 0<p<1:return None
    b=math.comb(n,k)*p**k*(1-p)**(n-k);l=n*p;q=math.exp(-l)*l**k/math.factorial(k)
    return dict(exact=round(b,6),approx=round(q,6),error=round(abs(b-q),6))

def feature_zscores(values):
    from statistics import mean,pstdev
    a=[x for x in values if x is not None]
    if not a:return dict(mean=None,sd=None,z=[None]*len(values))
    m=mean(a);s=pstdev(a)
    return dict(mean=round(m,3),sd=round(s,3),z=[round((x-m)/s,3) if x is not None and s else None for x in values])

def iqr_report(values):
    if not values:return None
    a=sorted(values)
    def q(p):
        i=(len(a)-1)*p;j=int(i);return a[j]+(a[min(j+1,len(a)-1)]-a[j])*(i-j)
    l,u=q(.25),q(.75);lo=l-1.5*(u-l);hi=u+1.5*(u-l)
    return dict(q1=round(l,3),q3=round(u,3),fences=[round(lo,3),round(hi,3)],flagged=[v for v in values if v<lo or v>hi])

def clt_comparison(sample_means, population_sd, sample_size):
    import math
    from statistics import mean,pstdev
    if not sample_means or sample_size<=0 or population_sd<0:return None
    s=pstdev(sample_means);se=population_sd/math.sqrt(sample_size)
    return dict(empirical_mean=round(mean(sample_means),3),empirical_sd=round(s,3),theoretical_se=round(se,3),gap=round(abs(s-se),3))

def calibration_limits(readings, slope, intercept, minimum, maximum):
    if slope<=0 or minimum>maximum:return None
    a=[(r-intercept)/slope for r in readings]
    return dict(estimates=[round(x,3) for x in a],in_range=[minimum<=x<=maximum for x in a])

def forecast_holdout(training, holdout, window):
    if not holdout or not 1<=window<=len(training):return None
    f=sum(training[-window:])/window;b=training[-1]
    return dict(forecast=round(f,3),naive=b,mae=round(sum(abs(v-f) for v in holdout)/len(holdout),3),naive_mae=round(sum(abs(v-b) for v in holdout)/len(holdout),3))

def wilson_interval(successes,n):
    import math
    if type(n) is not int or type(successes) is not int or n<=0 or not 0<=successes<=n:return None
    p=successes/n;z=1.96;d=1+z*z/n;center=(p+z*z/(2*n))/d;half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return dict(p=round(p,4),interval=[round(max(0,center-half),4),round(min(1,center+half),4)])

def anova_evidence(groups):
    k=len(groups);n=sum(len(g) for g in groups)
    if k<2 or n<=k or any(not g for g in groups):return None
    m=sum(sum(g) for g in groups)/n;means=[sum(g)/len(g) for g in groups]
    ssb=sum(len(g)*(a-m)**2 for g,a in zip(groups,means));ssw=sum(sum((v-a)**2 for v in g) for g,a in zip(groups,means))
    return dict(between=round(ssb,3),within=round(ssw,3),df=[k-1,n-k],f=round((ssb/(k-1))/(ssw/(n-k)),3) if ssw else None,eta2=round(ssb/(ssb+ssw),3) if ssb+ssw else None)

def model_comparison(actual, candidate, baseline):
    import math
    n=len(actual)
    if not n or len(candidate)!=n or len(baseline)!=n:return None
    e=[a-b for a,b in zip(actual,candidate)];c=sum(abs(x) for x in e)/n;b=sum(abs(a-v) for a,v in zip(actual,baseline))/n
    return dict(candidate_mae=round(c,3),baseline_mae=round(b,3),rmse=round(math.sqrt(sum(x*x for x in e)/n),3),improvement=round(b-c,3))
