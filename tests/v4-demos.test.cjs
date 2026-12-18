const {test}=require("node:test");
const assert=require("node:assert/strict");
const {results}=require("../project/learning/static/public_learning/demos.js");
const cases=[
 ["customers",215,"Total: 800"],["discrete",0,"Whole items: 0"],["continuous",26.75,"Recorded: 26.75 °C"],
 ["precision-compare",26.754,"2 decimals: 26.75"],["stock",20,"Updated stock = 0"],["types",7,'Integer: 7 + 2 = 9'],
 ["packing",29,"Remaining items: 5"],["precedence",3,"2 + 4 * 3 = 14"],["conditional",74,"Output: Normal"],
 ["conditional",75,"Output: Warning"],["conditional",90,"Output: Critical"],["logic",3,"A AND B = true"],
 ["branch-order",92,"Warning first: Warning"],["index",-1,"Value at index -1: 40"],["slice",0,"values[0:0] = []"],
 ["set-operations",3,"Intersection: [2,3]"],["dict-lookup",1,'record["stock"] = 8'],["loop",4,"Accumulator: 800"],
 ["loop-count",75,"Count: 2"],["attendance",20,"Return: 100.0%"],["function-trace",5,"Return: R125"],
 ["numpy-multiply",2,"Array multiplication: [2,4,6]"],["shape-reshape",5,"Invalid shape: 12 is not divisible by 5"],
 ["tolerance",0.2,"Selected: [9.9,10,10.2]"],["mask-trace",30,"Selected: [30,40]"],["broadcast",5,"Result: [[15,25],[35,45]]"],
 ["axis",0,"Mean along axis 0: [20,30]"],["axis",1,"Mean along axis 1: [15,35]"],["spread",0,"Population SD: 0.00"],
 ["filter",90,"Selected: [90,95]"],["loc-iloc",1,"iloc[1] = loc[205] → B"],["group",1,"A: 3"],
 ["weighted-groups",8,"Overall mean: 90.00"],["missing",1,"Mean: 60"],["missing",0,"Mean: 90"],
 ["dedup",1,"Total: 60"],["normalize",3,"Normalized: missing"],["cleaning-rules",105,"Cleaned: missing"],
 ["joins",3,"Result keys: [1,2,3]"],["multiplicity",3,"Output rows: 6"],["bars",60,"Product C: ██████ 60"],
 ["line",65,"Last change: 20"],["hist",10,"50–<60: 2 ██"],["chart-scale",79,"Displayed lengths: 1 and 11"],
 ["outlier-mean",100000,"Median: 4000"],["stats-reinforce",10,"Mean: 5"],["iqr",100,"Flagged: [100]"],
 ["validator",101,"Valid range: false"],["tests",2,"Correct mean or empty error: ValueError"],["test-boundary",100,"Expected: accepted"]
];
for(const [name,value,expected] of cases)test(name+" "+value,()=>assert.ok(results(name,value).includes(expected),results(name,value).join("\n")));

// V5 audited visual models run in the existing CI job.
require("./cdf-v5-source-audit.test.cjs");
require("./cdf-v5-professional-audit.test.cjs");
