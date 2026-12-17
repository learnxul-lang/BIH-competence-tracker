const test=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");
const original=fs.readFileSync("project/learning/static/learning/df_professional.js","utf8");
const marker='document.querySelectorAll("[data-df-visual]").forEach';
assert.ok(original.includes(marker));
const sandbox={window:{},console};
vm.runInNewContext(original.slice(0,original.indexOf(marker))+"window.audit={staticVisuals,interactives,questions};\n})();",sandbox);
const {staticVisuals,interactives,questions}=sandbox.window.audit;
const staticCases={
  "database-examples": [
    "University",
    "Supermarket",
    "Hospital"
  ],
  "relations": [
    "Primary key: student_id",
    "Foreign key: student_id"
  ],
  "lifecycle": [
    "Collect",
    "Dispose"
  ],
  "cia": [
    "Confidentiality",
    "Integrity",
    "Availability"
  ],
  "population": [
    "Population",
    "Sample"
  ],
  "etl-diagram": [
    "Extract",
    "Transform",
    "Load"
  ],
  "cloud": [
    "Cloud platform"
  ],
  "storage-architectures": [
    "Warehouse",
    "Data lake",
    "Lakehouse"
  ],
  "storytelling": [
    "Data",
    "Visuals",
    "Narrative"
  ],
  "marks-trend": [
    "<td>Dec</td><td>82</td>"
  ],
  "domains": [
    "20%",
    "22%",
    "24%",
    "14%"
  ],
  "supermarket": [
    "Products",
    "Sales",
    "Customers"
  ],
  "joins": [
    "INNER JOIN",
    "LEFT JOIN",
    "RIGHT JOIN",
    "FULL OUTER JOIN"
  ],
  "lineage": [
    "Student registration",
    "Management dashboard"
  ],
  "classification": [
    "Public",
    "Restricted"
  ],
  "encryption": [
    "Plaintext",
    "Ciphertext"
  ],
  "profiling": [
    "<td>Missing</td><td>420</td>"
  ],
  "before-after": [
    "<td>Validity</td><td>74</td><td>98</td>"
  ],
  "temperature": [
    "<td>12:00</td><td>95</td>"
  ],
  "distributions": [
    "Normal distribution",
    "Positively skewed distribution"
  ],
  "histogram": [
    "<td>98–102</td><td>54</td>"
  ],
  "variance": [
    "Population SD: 1.41 g",
    "Population SD: 14.14 g"
  ],
  "precision": [
    "Accurate and precise",
    "Precise, not accurate"
  ],
  "boxplot": [
    "Q1 = 60",
    "Median 70",
    "Q3 = 80",
    "Outlier"
  ],
  "clt": [
    "small samples",
    "larger samples"
  ],
  "survey": [
    "5.62%",
    "10.38%"
  ],
  "poisson": [
    "<td>0</td><td>13.506</td><td>13.534</td>"
  ],
  "correlation": [
    "Strong positive",
    "Strong negative",
    "Nonlinear relationship"
  ],
  "calibration": [
    "<td>10</td><td>0.7</td>"
  ],
  "moving-average": [
    "<td>Dec</td><td>270</td><td>240</td>"
  ],
  "time-components": [
    "Trend",
    "Seasonality"
  ],
  "ingestion": [
    "Web application",
    "IoT sensor"
  ],
  "batch-stream": [
    "08:00",
    "12:00",
    "16:00"
  ],
  "retail": [
    "R480,000",
    "R360,000",
    "R120,000",
    "25%"
  ],
  "funnel": [
    "width:40%",
    "width:12%",
    "width:7%",
    "width:5%",
    "Purchases · 500"
  ],
  "scalability": [
    "Low demand",
    "High demand"
  ],
  "confounding-scatter": [
    "<td>390</td><td>170</td>"
  ],
  "confounding-diagram": [
    "Hot weather"
  ],
  "forecast": [
    "<td>Mar</td><td>—</td><td>400</td><td>460</td><td>340</td>"
  ]
};
const interactiveCases=[
  [
    "sql",
    {
      "q": "avg"
    },
    [
      "68.80%"
    ]
  ],
  [
    "access",
    {
      "role": "Student"
    },
    [
      "<td>Manage user permissions</td><td>Denied</td>"
    ]
  ],
  [
    "cleaning",
    {
      "a": true,
      "b": true,
      "c": true,
      "d": true
    },
    [
      "<strong>0</strong>",
      "<strong>100%</strong>",
      "<strong>2</strong>"
    ]
  ],
  [
    "confidence",
    {
      "n": 100,
      "sd": 10
    },
    [
      "68.04–71.96%",
      "±1.96"
    ]
  ],
  [
    "pipeline",
    {
      "stage": 3
    },
    [
      "960 validated records stored",
      "Complete"
    ]
  ],
  [
    "dashboard",
    {
      "period": "3"
    },
    [
      "<strong>1040</strong>",
      "<strong>768</strong>",
      "73.8%",
      "<strong>272</strong>"
    ]
  ],
  [
    "cloud-selector",
    {
      "scenario": "transactions"
    },
    [
      "Operational database"
    ]
  ],
  [
    "misleading",
    {
      "mode": "truncated"
    },
    [
      "7 percentage points",
      "truncated axis exaggerates"
    ]
  ],
  [
    "masking",
    {
      "mode": "masked"
    },
    [
      "******1234",
      "does not necessarily anonymise"
    ]
  ],
  [
    "normal",
    {
      "mean": 60,
      "sd": 20,
      "k": "3"
    },
    [
      "99.73%",
      "0 to 120"
    ]
  ],
  [
    "zscore",
    {
      "mark": 80,
      "mean": 65,
      "sd": 10
    },
    [
      "1.50",
      "above"
    ]
  ],
  [
    "sample-size",
    {
      "n": 100
    },
    [
      "1.20 min",
      "±2.35"
    ]
  ],
  [
    "binomial",
    {
      "n": 5,
      "p": 20
    },
    [
      "1.00",
      "32.77%"
    ]
  ],
  [
    "regression",
    {
      "hours": 5.5
    },
    [
      "42.000 + 5.333x",
      "71.33%"
    ]
  ],
  [
    "hypothesis",
    {
      "mean": 104
    },
    [
      "Z = 2.00",
      "0.0455",
      "Reject the null hypothesis"
    ]
  ],
  [
    "hypothesis",
    {
      "mean": 100
    },
    [
      "1.0000",
      "Fail to reject the null hypothesis"
    ]
  ],
  [
    "sensors",
    {
      "count": 200,
      "freq": 1
    },
    [
      "1.73 GB",
      "51.84 GB"
    ]
  ],
  [
    "cloud-cost",
    {
      "storage": 100,
      "copies": "2",
      "price": 0.5
    },
    [
      "200 GB",
      "R100.00"
    ]
  ],
  [
    "stats-assessment",
    {
      "answer": "b"
    },
    [
      "Incorrect",
      "smaller standard deviation"
    ]
  ]
];
function verify(html,tokens,id){
 for(const token of tokens)assert.ok(html.includes(token),id+" expected "+token);
 assert.doesNotMatch(html,/="(?:NaN|Infinity|-Infinity)"/);
}
test("all professional static visuals have a specific review fixture",()=>assert.deepEqual(Object.keys(staticCases).sort(),Object.keys(staticVisuals).sort()));
test("all professional interactive definitions have a specific review fixture",()=>assert.deepEqual([...new Set(interactiveCases.map(r=>r[0]))].sort(),Object.keys(interactives).sort()));
for(const [id,tokens] of Object.entries(staticCases))test("professional "+id,()=>verify(staticVisuals[id](),tokens,id));
for(const [id,state,tokens] of interactiveCases)test("professional "+id+" "+JSON.stringify(state),()=>verify(interactives[id].draw({...interactives[id].initial,...state}),tokens,id));
test("professional quiz answer correspondence",()=>{
 assert.deepEqual(Array.from(questions,q=>q[1][q[2]]),["Uniqueness","WHERE","Confidentiality","It decreases","ETL"]);
});
