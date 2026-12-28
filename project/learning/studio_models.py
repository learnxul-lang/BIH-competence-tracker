"""Bounded synthetic demonstrations. No user-supplied code, runtime or data access.

Each spec selects a deterministic model and a finite range of inputs.
All values are illustrative; the full lesson remains authoritative.
"""
def spec(kind, title, label, values, initial, **params):
    return {"kind":kind,"title":title,"label":label,"values":values,"initial":initial,"params":params}

MODELS = {
("cdf","v4-00-data-and-information"):spec("stats","Daily customer counts","Friday visits",[150,180,215,250,300],215,base=[120,150,135,180]),
("cdf","v4-01-arithmetic-and-comparisons"):spec("revenue","Checkout arithmetic","Quantity",[1,2,3,4,5],3,price=150),
("cdf","v4-01-conditions-and-logical-operators"):spec("stock","Stock threshold","Stock",[0,4,8,10,12],8,threshold=10),
("cdf","v4-01-loops-and-comprehensions"):spec("filter","Filter and sum sales","Minimum (strictly above)",[0,100,150,200,250],200,base=[100,250,150,300]),
("cdf","v4-01-functions-modules-and-classes"):spec("revenue","Function inputs and return","Quantity",[1,2,3,4,5],3,price=150),
("cdf","v4-02-arrays-and-vectorisation"):spec("array","Elementwise calibration","Offset",[0,1,2,3,4],2,base=[20,22,24]),
("cdf","v4-02-dimensions-and-properties"):spec("shape","Array shape","Number of rows",[1,2,3,4],2,cols=3),
("cdf","v4-02-indexing-slicing-and-filtering"):spec("filter","Boolean mask","Score threshold",[65,75,80,85,90],80,base=[75,80,90]),
("cdf","v4-02-broadcasting"):spec("broadcast","Row-wise adjustment","Second learner adjustment",[0,2,4,6],2,base=[[70,80,90],[60,75,85]]),
("cdf","v4-02-aggregation-and-statistics"):spec("stats","Response time summary","Third time (ms)",[40,60,100,150,200],100,base=[20,30]),
("cdf","v4-03-selection-filtering-and-sorting"):spec("filter","Filter and sort order values","Minimum (strictly above)",[0,100,200,250,400],200,base=[100,400,250]),
("cdf","v4-03-derived-columns-and-grouping"):spec("revenue","Revenue derived from quantity","Quantity",[1,2,3,4,5],3,price=150),
("cdf","v4-04-missing-values"):spec("missing","Missing versus observed zero","Missing replacement (0=keep missing, 1=fill zero)",[0,1],0),
("cdf","v4-05-keys-and-cardinality"):spec("pairs","Customer-to-order matches","Orders for one customer",[1,2,3,4],3,left=1),
("cdf","v4-05-merging"):spec("join","Compare join results","Join (0=inner, 1=left, 2=outer)",[0,1,2],0,left=[1,2,3],right=[2,3,4]),
("cdf","v4-05-concatenation"):spec("concat","Stack monthly records","February row count",[1,2,3,4],2,jan=2),
("cdf","v4-06-bar-and-line-charts"):spec("stats","Sales category comparison","Keyboard sales",[20,30,45,60,80],45,base=[25,60],labels=["Laptop","Mouse","Keyboard"]),
("cdf","v4-06-histograms"):spec("histogram","Marks distribution","Bin width",[10,20,25,50],20,base=[45,50,52,55,60,62,65,68,70,72,75,80,85,90,95]),
("cdf","v4-06-honest-charts-and-saving-figures"):spec("comparison","Compare using a zero baseline","Store B sales",[98,99,100,105,110],100,a=98),
("cdf","v4-07-descriptive-statistics"):spec("stats","Effect of an extreme value","Third response time",[40,100,200,500,1000],100,base=[20,30]),
("cdf","v4-07-quartiles-and-outliers"):spec("fence","IQR outlier rule","Observed value",[-5,0,20,35,40],35,q1=10,q3=20),
("cdf","v4-08-validation-and-documentation"):spec("denominator","Validate a mean","Denominator",[2,3,4,5],3,total=240),
("cdf","v4-08-rules-and-testing"):spec("range","Attendance range validation","Attendance (%)",[-10,0,50,100,130],100,low=0,high=100),
("ds101","research-objectives"):spec("rate","On-time delivery rate","Late deliveries",[0,5,12,20,30],12,total=100),
("ds101","sql-relational-grain"):spec("pairs","Customer and order grain","Orders per customer",[1,2,3,4],3,left=1),
("ds101","sql-multitable-joins"):spec("pairs","Join multiplication","Payment rows",[1,2,3,4],3,left=2),
("ds101","sql-subqueries-cte"):spec("filter","Orders above a threshold","Threshold",[100,150,200,250,300],200,base=[100,200,300]),
("ds101","sql-window-functions"):spec("running","Running total","Third order amount",[0,50,100,200],50,base=[100,200]),
("ds101","sql-quality"):spec("missing","COUNT of values versus rows","Missing replacement (0=keep missing, 1=fill zero)",[0,1],0),
("ds101","algorithm-stacks-queues"):spec("queue","Order of removal","Mode (0=queue, 1=stack)",[0,1],0,base=["A","B","C"]),
("ds101","algorithm-search"):spec("search","Search a sorted array","Target",[10,20,30,40,50,60],50,base=[10,20,30,40,50]),
("ds101","algorithm-sorting"):spec("sort","Stable sorting","Score of C",[70,80,90,100],80),
("ds101","algorithm-complexity"):spec("growth","Compare operation growth","Input size",[10,20,50,100,200],20),
("ds101","linear-vectors"):spec("vector","Positive scaling and norm","Scale factor",[1,2,3,4],2,x=1,y=2),
("ds101","linear-matrices"):spec("matrix","Matrix-vector order totals","Price of second item",[10,20,30,40],20,matrix=[[2,1],[1,3]],first=10),
("ds101","linear-transformations"):spec("vector","Uniform coordinate scaling","Scale factor",[1,2,3,4],2,x=2,y=1),
("ds101","linear-systems"):spec("systems","Solve production constraints","Available wood",[70,80,90,100,110,140,150],100,slots=70),
("ds101","linear-least-squares"):spec("fit","Compare fitted line residuals","Slope (intercept fixed at zero)",[0.5,1,1.5,2,2.5],1.5,x=[1,2,3],y=[2,3,5]),
("ds101","linear-eigen"):spec("retention","Apply fixed monthly transitions","Months",[0,1,2,3,4,5],2,active=100),
("ds101","calculus-derivatives"):spec("cost","Marginal factory cost","Units per day",[0,50,100,110,150,200],100),
("ds101","calculus-gradients"):spec("partial","Delivery cost partial derivatives","Distance (km)",[0,5,10,15,20],10,weight=5),
("ds101","calculus-loss"):spec("loss","Compare MAE and MSE","Second residual",[0,2,4,6,8],4,first=-2),
("ds101","calculus-descent"):spec("descent","One gradient descent update","Learning rate",[0.05,0.1,0.5,0.9,1.2],0.1),
("ds101","calculus-optimisation"):spec("profit","Price and profit","Selling price (rand)",[30,40,50,60,65,70,80,90,100],65),
("ds101","calculus-integration"):spec("energy","Trapezoid area","Ending power (kW)",[2,3,4,5,6],4,start=2,hours=2),
("ds101","probability-events"):spec("complement","Purchase and complement","Purchase probability",[0,0.1,0.3,0.5,0.8,1],0.3),
("ds101","probability-bayes"):spec("bayes","Base rate and alert precision","Fraud cases among 10000",[100,200,500,1000],100),
("ds101","probability-discrete"):spec("binomial","Expected defect count","Defect probability",[0,0.1,0.2,0.5,1],0.1,n=10),
("ds101","probability-risk"):spec("risk","Demand uncertainty","Probability of demand 60",[0,0.25,0.5,0.75,1],0.5),
("ds101","probability-decisions"):spec("threshold","Threshold and classified scores","Threshold",[0.2,0.4,0.5,0.6,0.8],0.5,scores=[0.2,0.48,0.65,0.9],actual=[0,1,0,1]),
}
def model_for(source):
    """Models are authored only for explicitly mapped English episodes."""
    return MODELS.get((source.course,source.key))
