"""Re-run the authored DS201 examples and representative academic arithmetic.
Run with Python from a checked-out repository using the scientific teaching dependencies.
No credentials, application startup or production data are needed.
"""
import json
import contextlib
import io
import warnings
import itertools
import math
import re
import os
from pathlib import Path
os.environ.setdefault("MPLBACKEND", "Agg")
import numpy as np
import scipy.stats as st
warnings.filterwarnings("ignore", message="FigureCanvasAgg is non-interactive")
root = Path(__file__).resolve().parents[2]
curriculum_dir = root / "project" / "learning"
snippets = []
for module in range(8):
    path = curriculum_dir / ("ds201_public.json" if module == 0 else f"ds201_module{module:02}_public.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    for lesson in data["lessons"]:
        for block in re.findall(r"```python\s*\n([\s\S]+?)```", lesson["markdown"]):
            snippets.append((module, lesson["key"], block))
assert len(snippets) == 44, f"Expected 44 examples, found {len(snippets)}"
spaces={}; passed=0
for module,label,code in snippets:
    ns=spaces.setdefault(module,{"__name__":"__main__"})
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(code, label, "exec"), ns)
    passed+=1
print(f"Python examples: {passed}/{len(snippets)} passed")
count=0
def close(label, actual, expected, atol=1e-7):
    global count
    assert np.allclose(actual,expected,rtol=0,atol=atol), (label,actual,expected)
    count+=1
    print("PASS",label)
# Module 00
close("outage rate", [12/600*1000,18/1500*1000], [20,12])
close("population and sample means",[np.mean([42,48,50,55,60,65,68,72,75,81,87,97]),np.mean([48,55,75,87]),np.mean([75,81,87,97]),np.mean([42,48,50,55])],[66.67,66.25,85,48.75],.005)
close("mentorship means",[np.mean([60,70,55,75]),np.mean([72,84,65,91])],[65,78])
close("simulation duration sensitivity",[np.mean([3,5,4,6,7,35]),np.median([3,5,4,6,7,35]),np.mean([3,5,4,6,7])],[10,5.5,5])
close("rate practice",[24/800*1000,35/2000*1000],[30,17.5])
# Module 01
x=np.array([2,4,4,5,5,6,8,14])
close("delivery mean and variance",[np.mean(x),np.var(x),np.var(x,ddof=1)], [6,11.75,94/7])
close("delivery quartiles",np.quantile(x,[.25,.5,.75]),[4,5,6.5])
close("manual quartile fences",np.quantile([2,4,5,7,8,10,12,22],[.25,.5,.75]),[4.75,7.5,10.5])
close("frequency grouping",np.histogram([2,3,4,4,5,6,7,8,9,14],bins=[0,5,10,15])[0],[4,5,1])
close("variance by hand",[np.var([3,5,7,9]),np.var([3,5,7,9],ddof=1)],[5,20/3])
close("sample standard deviations",[np.std([3,4,5,6,7],ddof=1),np.std([1,2,5,8,9],ddof=1)],[1.58,3.54],.005)
close("standardisation", (14-6)/np.std(x,ddof=1),2.18,.005)
# Module 02
close("estimated proportion SE",math.sqrt(.08*.92/100),.0271,.00005)
close("precision sample size",math.ceil((1.96*12/3)**2),62)
close("weighted mean",.8*65+.2*85,69)
close("sampling distribution",np.var([np.mean(p) for p in itertools.product([1,5],repeat=2)]),2)
close("known-SD CI",[40-1.96*10/math.sqrt(25),40+1.96*10/math.sqrt(25)],[36.08,43.92])
close("t CI",st.t.interval(.95,9,loc=100,scale=np.std([99,101,100,98,102,101,99,100,100,100],ddof=1)/math.sqrt(10)),[99.17,100.83],.005)
close("sample size example",math.ceil((1.96*20/3)**2),171)
# Module 03
close("z-test p",2*st.norm.sf(2.4),.0164,.00005)
close("specified power",[st.norm.sf(1.96-2)+st.norm.cdf(-1.96-2),st.norm.sf(1.96-4)+st.norm.cdf(-1.96-4)],[.516,.979],.0005)
t=st.ttest_1samp([102,98,101,104,100,103,105,99],100)
close("one-sample t",[t.statistic,t.pvalue],[1.7321,.1269],.00005)
t=st.ttest_ind([72,75,78,80,85],[62,65,70,73,80],equal_var=False)
close("Welch t",[t.statistic,t.df,t.pvalue],[2.0795,7.1805,.0751],.00006)
t=st.ttest_rel([65,72,77,60,83,66,69,79],[60,68,72,55,80,62,66,74])
close("paired t",[t.statistic,t.pvalue],[13.56,.00000279],.005)
t=st.ttest_1samp([2,4,6,6,7],0)
close("worked paired t and CI",[t.statistic,*st.t.interval(.95,4,loc=5,scale=2/math.sqrt(5))],[5.590,2.52,7.48],.005)
for label,tab,expected in [("chi-square original",[[36,24],[24,36]],4.8),("chi-square extension",[[30,20],[20,30]],4),("chi-square practice",[[24,16],[16,24]],3.2)]:
    v=st.chi2_contingency(tab,correction=False);close(label,v.statistic,expected)
close("chi-square p at 3.2",st.chi2.sf(3.2,1),.0736,.00005)
v=st.f_oneway([60,65,70,64,66],[70,75,72,74,79],[80,78,82,85,79])
close("original ANOVA",v.statistic,29.2609,.00005)
v=st.f_oneway([2,4,6],[4,6,8],[6,8,10]);close("manual ANOVA",[v.statistic,v.pvalue],[3,.125])
close("rank U",st.mannwhitneyu([1,3,7],[2,4,6]).statistic,4)
close("familywise error",1-.95**6,.2649,.00005)
# Module 04
close("confounder standardization",.5*(.60+.90)-.5*(.45+.90),.075)
for label,a,b,n,zexp,pexp in [("A/B 1000",100,130,1000,2.1027,.03549),("A/B 500",60,80,500,1.822,.0684),("A/B 400",80,100,400,1.693,.0905)]:
    pooled=(a+b)/(2*n); z=(b-a)/n/math.sqrt(pooled*(1-pooled)*2/n)
    close(label,[z,2*st.norm.sf(z)],[zexp,pexp],.001)
close("A/B 1000 interval",np.array([.03-1.96*math.sqrt(.1*.9/1000+.13*.87/1000),.03+1.96*math.sqrt(.1*.9/1000+.13*.87/1000)]),[.00207,.05793],.00001)
close("mean power size",2*144*(1.96+.842)**2/25,90.44587,.0001)
close("independent mean size",2*100*(1.96+.842)**2/16,98.14005,.0001)
close("blocked contrast",(20*6+40*3)/60,4)
# Module 05
m=st.linregress([1,2,3,4,5],[52,55,61,64,68]);close("OLS", [m.slope,m.intercept,m.rvalue**2],[4.1,47.7,.9888],.00005)
m=st.linregress([1,2,3],[2,3,5]);close("manual OLS",[m.slope,m.intercept],[1.5,1/3])
close("VIF",1/(1-.9**2),5.263,.001)
close("adjusted R squared",1-(1-.8)*19/17,.776,.001)
close("held-out errors",[np.mean(np.abs([2,1,2])),np.sqrt(np.mean(np.array([2,1,2])**2))],[1.667,1.732],.0005)
# Module 06
d=spaces[6]["df"];close("EDA rows, missing and baseline",[len(d),d.isna().sum().sum(),d["on_time"].sum()],[12,2,9])
close("EDA Pearson r",d[["actual_hours","review_score"]].corr().iloc[0,1],-.8761,.00005)
close("EDA original descriptive",[d.actual_hours.mean(),d.actual_hours.median(),d.actual_hours.std()],[12.36,10,6.53],.005)
close("EDA outlier quartiles",np.quantile([2,4,5,6,7,8,10,30],[.25,.75]),[4.75,8.5])
close("EDA sensitivity mean",[np.mean([3,4,5,6,7,8,9,40]),np.mean([3,4,5,6,7,8,9])],[10.25,6])
# Module 07
close("proportions and practical significance",[130/1000-100/1000,((130/1000)-(100/1000))/(100/1000)],[.03,.30])
close("bar scale ratio",95/90,1.056,.001)
print(f"{count} representative numerical checks passed.")
