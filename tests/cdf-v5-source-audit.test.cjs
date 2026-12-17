const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

// Inspect trusted local teaching models in a clean test-only VM. The
// production bundle does not expose private assessment or test data.
function loadSource() {
 const file = "project/learning/static/public_learning/v22_source.js";
 const original = fs.readFileSync(file,"utf8");
 const marker = "mountAll();\n})();";
 assert.ok(original.includes(marker));
 const sandbox = {window:{},console};
 vm.runInNewContext(original.replace(marker,"window.audit = {specs, teachingVisual};\n})();"),sandbox);
 return sandbox.window.audit;
}
const {specs,teachingVisual} = loadSource();
const fixtures = [
  [
    "customers",
    {
      "Mon": 0,
      "Tue": 0,
      "Wed": 0,
      "Thu": 0,
      "Fri": 0
    },
    [
      "<div class=\"metric\">0</div>",
      "Busiest: Mon, Tue, Wed, Thu, Fri"
    ]
  ],
  [
    "discrete",
    {
      "n": 0
    },
    [
      "<div class=\"metric\">0</div>"
    ]
  ],
  [
    "continuous",
    {
      "t": 36.72,
      "p": "1"
    },
    [
      "36.7 °C",
      "36.72"
    ]
  ],
  [
    "classify",
    {
      "q": "Blood group",
      "a": "Nominal"
    },
    [
      "Correct"
    ]
  ],
  [
    "stock",
    {
      "sold": 10
    },
    [
      "<div class=\"metric\">0</div>"
    ]
  ],
  [
    "types",
    {
      "type": "String",
      "v": 12,
      "n": 3
    },
    [
      "121212"
    ]
  ],
  [
    "types",
    {
      "type": "Integer",
      "v": 12,
      "n": 3
    },
    [
      "<div class=\"metric\">36</div>"
    ]
  ],
  [
    "packing",
    {
      "n": 23,
      "c": 5
    },
    [
      "<div class=\"metric\">4</div>",
      "<div class=\"metric\">3</div>"
    ]
  ],
  [
    "conditional",
    {
      "cpu": 75
    },
    [
      "RUN → Warning"
    ]
  ],
  [
    "conditional",
    {
      "cpu": 90
    },
    [
      "RUN → Critical"
    ]
  ],
  [
    "logic",
    {
      "a": "True",
      "b": "False",
      "op": "and"
    },
    [
      "<div class=\"metric\">false</div>"
    ]
  ],
  [
    "index",
    {
      "i": -1
    },
    [
      "<div class=\"metric\">85</div>"
    ]
  ],
  [
    "slice",
    {
      "a": 4,
      "b": 2
    },
    [
      "<div class=\"metric\">[]</div>"
    ]
  ],
  [
    "loop",
    {
      "n": 4
    },
    [
      "<div class=\"metric\">800</div>"
    ]
  ],
  [
    "attendance",
    {
      "a": 1,
      "t": 0
    },
    [
      "ValueError"
    ]
  ],
  [
    "attendance",
    {
      "a": 15,
      "t": 20
    },
    [
      "75%"
    ]
  ],
  [
    "numpy-multiply",
    {
      "n": 3
    },
    [
      "Array:",
      "90</span>"
    ]
  ],
  [
    "numpy-array",
    {
      "mode": "Column",
      "r": 0,
      "c": 1
    },
    [
      "[80,70,95]"
    ]
  ],
  [
    "tolerance",
    {
      "t": 0.1
    },
    [
      "<div class=\"metric\">4</div>"
    ]
  ],
  [
    "broadcast",
    {
      "shape": "(2,)",
      "a": 1,
      "b": 2,
      "c": 3
    },
    [
      "ValueError"
    ]
  ],
  [
    "broadcast",
    {
      "shape": "(2,1)",
      "a": 1,
      "b": 2,
      "c": 3
    },
    [
      "<td>71</td><td>81</td><td>91</td>",
      "<td>62</td><td>77</td><td>87</td>"
    ]
  ],
  [
    "axis",
    {
      "axis": "0",
      "op": "Sum"
    },
    [
      "[50,70,90]"
    ]
  ],
  [
    "spread",
    {
      "d": 10
    },
    [
      "14.142",
      "1.414"
    ]
  ],
  [
    "filter",
    {
      "min": 90,
      "team": "All",
      "sort": "Highest first"
    },
    [
      "<td>Nandi</td>",
      "<td>Sam</td>",
      "<div class=\"metric\">2</div>"
    ]
  ],
  [
    "group",
    {
      "op": "Maximum"
    },
    [
      "<td>2, 3</td><td>3</td>",
      "<td>1, 4</td><td>4</td>"
    ]
  ],
  [
    "missing",
    {
      "m": "Replace with zero"
    },
    [
      "<div class=\"metric\">60</div>"
    ]
  ],
  [
    "dedup",
    {
      "d": "Yes"
    },
    [
      "<div class=\"metric\">3</div>",
      "<div class=\"metric\">9</div>"
    ]
  ],
  [
    "normalize",
    {
      "v": "constructor"
    },
    [
      "<td>None</td>"
    ]
  ],
  [
    "cleaning-workflow",
    {
      "step": 5
    },
    [
      "Verify the result"
    ]
  ],
  [
    "database-relations",
    {
      "r": "Many-to-many"
    },
    [
      "memberships"
    ]
  ],
  [
    "joins",
    {
      "j": "outer"
    },
    [
      "<div class=\"metric\">4</div>",
      "<td>NaN</td>"
    ]
  ],
  [
    "multiplicity",
    {
      "l": 3,
      "r": 4
    },
    [
      "<div class=\"metric\">12</div>"
    ]
  ],
  [
    "chart-selection",
    {
      "q": "Monthly sales",
      "a": "Line"
    },
    [
      "Correct"
    ]
  ],
  [
    "bars",
    {
      "m": 0
    },
    [
      "<b>0</b>"
    ]
  ],
  [
    "line",
    {
      "p": 0
    },
    [
      "11:00",
      "Hourly readings: 25, 40, 65, 0, 75, 55"
    ]
  ],
  [
    "hist",
    {
      "w": "20"
    },
    [
      "<div class=\"metric\">15</div>",
      "<td>40–60</td><td>4</td>",
      "<td>60–80</td><td>7</td>"
    ]
  ],
  [
    "chart-scale",
    {
      "min": "75"
    },
    [
      "Difference: 5 percentage points.",
      "width:12%",
      "width:24%"
    ]
  ],
  [
    "outlier-mean",
    {
      "v": 100000
    },
    [
      "R25,200",
      "R7,000"
    ]
  ],
  [
    "eda-scatter",
    {
      "dir": "Nonlinear",
      "n": 0
    },
    [
      "<div class=\"metric\">0</div>"
    ]
  ],
  [
    "iqr",
    {
      "v": 70
    },
    [
      "<td>13.5</td><td>20.5</td><td>7</td><td>3</td><td>31</td>",
      "Potential outlier"
    ]
  ],
  [
    "validator",
    {
      "id": "4",
      "a": "0x20",
      "p": "2"
    },
    [
      "<div class=\"metric\">Invalid</div>"
    ]
  ],
  [
    "tests",
    {
      "impl": "Defective"
    },
    [
      "<div class=\"metric\">3/5</div>"
    ]
  ],
  [
    "tests",
    {
      "impl": "Corrected"
    },
    [
      "<div class=\"metric\">5/5</div>"
    ]
  ],
  [
    "precision-compare",
    {
      "m": 5.234
    },
    [
      "5.234 g",
      "5.23 g",
      "5.2 g"
    ]
  ],
  [
    "type-predict",
    {
      "v": "False",
      "op": "Convert to bool"
    },
    [
      "<div class=\"metric\">True</div>"
    ]
  ],
  [
    "precedence",
    {
      "a": 2,
      "b": 3,
      "c": 4
    },
    [
      "<td>14</td>",
      "<td>20</td>"
    ]
  ],
  [
    "branch-order",
    {
      "cpu": 90,
      "order": "Warning first"
    },
    [
      "<div class=\"metric\">Warning</div>"
    ]
  ],
  [
    "set-operations",
    {
      "op": "Intersection"
    },
    [
      "Python",
      "Git",
      "<div class=\"metric\">2</div>"
    ]
  ],
  [
    "dict-lookup",
    {
      "k": "price",
      "method": "Brackets"
    },
    [
      "KeyError"
    ]
  ],
  [
    "loop-count",
    {
      "step": 5,
      "threshold": 75
    },
    [
      "<div class=\"metric\">3</div>",
      "<div class=\"metric\">245</div>"
    ]
  ],
  [
    "function-trace",
    {
      "m": 45,
      "v": 15
    },
    [
      "3 g/cm³",
      "6 g/cm³"
    ]
  ],
  [
    "shape-reshape",
    {
      "r": 2,
      "c": 2
    },
    [
      "ValueError"
    ]
  ],
  [
    "mask-trace",
    {
      "t": 150
    },
    [
      "<td>150</td><td>True</td><td>150</td>",
      "<td>220</td><td>True</td><td>220</td>"
    ]
  ],
  [
    "loc-iloc",
    {
      "mode": "iloc",
      "key": "205"
    },
    [
      "IndexError"
    ]
  ],
  [
    "weighted-groups",
    {
      "na": 2,
      "ma": 50,
      "nb": 8,
      "mb": 100
    },
    [
      "<div class=\"metric\">75</div>",
      "<div class=\"metric\">90</div>"
    ]
  ],
  [
    "cleaning-rules",
    {
      "raw": "3.5"
    },
    [
      "<div class=\"metric\">Missing</div>"
    ]
  ],
  [
    "stats-reinforce",
    {
      "last": 6
    },
    [
      "<td>Mean</td><td>4</td>",
      "<td>Mode</td><td>2 and 6</td>"
    ]
  ],
  [
    "test-boundary",
    {
      "mark": 50,
      "op": ">"
    },
    [
      "<td>Pass</td><td>Fail</td><td>Failed</td>"
    ]
  ],
  [
    "course-roadmap",
    {},
    [
      "0/10",
      "Integrated assessment"
    ]
  ]
];
test("every public-source simulation has an independent semantic fixture", () => {
 assert.deepEqual([...new Set(fixtures.map(r=>r[0]))].sort(),Object.keys(specs).sort());
});
for (const [id,override,expected] of fixtures) {
 test(id+" "+JSON.stringify(override),()=>{
  const spec=specs[id]; assert.ok(spec,id);
  const state={...Object.fromEntries(spec.controls.map(c=>[c.key,c.value])),...override};
  const actual=spec.fn(state);
  for(const token of expected) assert.ok(actual.includes(token),id+" expected "+token+"; got "+actual);
  const art=teachingVisual(id,state);
  assert.doesNotMatch(art,/="(?:NaN|Infinity|-Infinity)"/);
 });
}
