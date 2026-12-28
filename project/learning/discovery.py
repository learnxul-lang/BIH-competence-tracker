"""Public teaching metadata. Only link to URLs approved for this host."""
from functools import lru_cache
from django.urls import reverse

# Each caption explains a specific task. The final column connects concepts
# across modules instead of duplicating the existing Previous/Next controls.
COPY = """
data|topic/v4-00-data-and-information|Data and information|Turn raw observations into useful information by combining values with units, labels and context.|types workflow
types|topic/v4-00-quantitative-and-qualitative-data|Quantitative and qualitative data|Compare categories and numbers, then decide whether a measurement is discrete or continuous.|data discrete
formats|topic/v4-00-structure-sources-and-observations|CSV, JSON and XML data formats|Compare rows in CSV with nested JSON and XML. Identify structured, semi-structured and unstructured data and its sources.|15 s1
setup|topic/v4-01-setup-and-first-program|Your first Python program|Set up Python, run a short program and check the output before working with datasets.|1 7
project|topic/v4-09-integrated-data-investigation|Integrated data investigation|Bring data preparation, exploration and interpretation together in an investigation and explain your conclusions.|29 30
1|unit/lab-01|Python variables and data types|Choose strings, integers, floats and booleans for real data and check how Python interprets each value.|types 6
2|unit/lab-02|Python operators and calculations|Calculate totals and averages, compare numbers and trace how operator precedence changes the result.|1 11
3|unit/lab-03|Python conditional statements|Follow if, elif and else branches in Python and test how changing an input changes the result.|2 7
4|unit/lab-04|Python loops and iteration|Trace a loop one step at a time and use repeated operations to process a collection of observations.|5 search
5|unit/lab-05|Python lists, tuples and sets|Choose a collection based on order, mutability and whether repeated values should be kept.|22 structures
6|unit/lab-06|Python dictionaries and nested data|Look up values by key and work through nested records like those found in JSON data.|formats structures
7|unit/lab-07|Python functions and exceptions|Separate a calculation into reusable functions and handle invalid input without losing the rest of the work.|32 33
8|unit/lab-08|Python programming challenge|Combine decisions, loops, collections and functions to solve a data problem and check the result.|3 7
9|unit/lab-09|Creating NumPy arrays|Build arrays from Python values and inspect dimensions, shape and data type before calculating.|5 matrices
10|unit/lab-10|NumPy indexing, slicing and filtering|Extract rows, ranges and matching values from NumPy arrays using indices, slices and conditions.|9 17
11|unit/lab-11|NumPy operations and broadcasting|Predict which shapes can be combined and apply arithmetic across arrays without a Python loop.|9 vectors
12|unit/lab-12|Descriptive statistics with NumPy|Summarise numerical data with measures of centre and spread and interpret what they say about variation.|27 risk
13|unit/lab-13|NumPy performance analysis project|Apply array calculations and summary statistics to compare performance across a dataset.|11 12
14|unit/lab-14|pandas Series and DataFrames|Build labelled columns and tables and inspect how indexes connect observations to their values.|6 9
15|unit/lab-15|Importing and exporting data in pandas|Read datasets into pandas and check that columns, missing values and data types survive a file transfer.|formats s15
16|unit/lab-16|Inspecting a pandas DataFrame|Check dimensions, column types, missing values and summaries before drawing conclusions from a table.|14 20
17|unit/lab-17|Filtering and sorting in pandas|Select columns, combine conditions and order a DataFrame to answer a specific question.|10 s5
18|unit/lab-18|Grouping and aggregation in pandas|Group rows by category, calculate summaries and compare the result with a SQL GROUP BY query.|s7 grain
19|unit/lab-19|Transforming pandas columns|Create derived columns and transform existing values while preserving the meaning of each observation.|14 23
20|unit/lab-20|Detecting data quality problems|Identify inconsistent types, duplicate records and missing observations before analysis.|d4 quality
21|unit/lab-21|Handling missing data in pandas|Find missing values and weigh the consequences of filling them, dropping rows or keeping the gaps.|quality 31
22|unit/lab-22|Finding and removing duplicates|Choose which columns define a duplicate and check how removing repeated records changes totals.|grain 5
23|unit/lab-23|Standardising values and data types|Make labels, dates and numerical formats consistent so records can be compared and joined reliably.|19 31
24|unit/lab-24|Merging and joining pandas tables|Combine tables using common keys and check for unmatched rows or unexpected multiplication of records.|s8 joins
25|unit/lab-25|Building a data cleaning pipeline|Order cleaning steps into a repeatable process and validate the resulting dataset before analysis.|31 d6
26|unit/lab-26|Bar charts and line charts|Choose between comparing categories and showing change over time, then label the chart for a reader.|30 d7
27|unit/lab-27|Histograms and distributions|Group observations into bins and interpret the shape, spread and concentration of a numerical distribution.|12 continuous
28|unit/lab-28|Scatter plots and relationships|Use paired numerical observations to identify trends, outliers and possible relationships between variables.|29 least
29|unit/lab-29|Exploratory data analysis|Combine summaries and visual checks to find patterns, outliers and questions that need further investigation.|16 28
30|unit/lab-30|Communicating analytical findings|Explain what the evidence shows, what remains uncertain and which decision a finding can support.|d9 objectives
31|unit/lab-31|Data validation in Python|Check types, ranges and required fields to catch invalid records before they affect a report.|20 quality
32|unit/lab-32|Automated testing in Python|Write checks for expected outputs and edge cases so changes to an analysis can be tested repeatedly.|7 31
33|unit/lab-33|Reproducible Python code|Organise analysis into reusable modules so another analyst can reproduce the same steps and results.|7 sqlpy
34|unit/lab-34|Documenting a data project|Describe inputs, assumptions, processing steps and limitations so a reader can reproduce the analysis.|30 project
d1|professional/df001|Relational databases and SQL|Connect tables using keys and build a path from basic SQL queries to joins, grouping and analysis.|s1 grain
d2|professional/df002|Data governance|Identify who owns a dataset, who may use it and how responsibilities support trustworthy analysis.|ethics d4
d3|professional/df003|Data security, privacy and POPIA|Examine how access controls, careful handling and privacy considerations affect the use of personal data.|ethics d2
d4|professional/df004|Data quality management|Assess completeness, accuracy and consistency and decide which checks should run before reporting.|20 31
d5|professional/df005|Inferential statistics|Use sample evidence to reason about a wider population and explain the uncertainty in your conclusion.|samples simulation
d6|professional/df006|ETL and data pipelines|Follow data from extraction through transformation to loading and locate the checks that keep a pipeline reliable.|25 sqlpy
d7|professional/df007|Business intelligence dashboards|Choose useful indicators and visualisations so a dashboard helps its audience compare results and make decisions.|26 d9
d8|professional/df008|Cloud data environments|Consider how storage, processing and access work together when a team uses data in the cloud.|d3 d6
d9|professional/df009|Business reporting and data storytelling|Turn a technical finding into a clear business message supported by an appropriate chart and context.|30 26
d10|professional/df010|Professional Data+ preparation|Review data management, analysis and communication skills through the professional preparation material.|project d4
s1|sql/sql-01|Introduction to databases|Identify tables, fields and records and see why a database is useful for organising related observations.|d1 formats
s2|sql/sql-02|Relational database architecture|Connect tables with primary and foreign keys and explain what each row represents.|grain s8
s3|sql/sql-03|Database design and normalisation|Separate repeating information into related tables and reduce inconsistent updates with normalisation.|s2 22
s4|sql/sql-04|Creating and modifying SQL tables|Define columns, data types and constraints and examine how a schema changes when a table is altered.|31 s2
s5|sql/sql-05|SELECT and WHERE in SQL|Choose the columns to return and filter rows with conditions before analysing a result set.|17 s7
s6|sql/sql-06|SQL sorting and logical operators|Combine AND, OR and NOT conditions and control the order of query results with ORDER BY.|17 s5
s7|sql/sql-07|GROUP BY and aggregation in SQL|Summarise groups with counts, totals and averages and check the level of detail of each result.|18 grain
s8|sql/sql-08|SQL joins explained|Compare matching and unmatched rows when joining tables and check whether repeated keys inflate totals.|joins 24
s9|sql/sql-09|SQL UNION and set operations|Combine compatible result sets and compare how UNION and UNION ALL handle repeated records.|22 s8
s10|sql/sql-10|SQL subqueries and nested queries|Use one query inside another to filter or compare values against an intermediate result.|cte s12
s11|sql/sql-11|SQL string, number and date functions|Transform text, calculate numerical values and work with dates directly inside a query.|23 s5
s12|sql/sql-12|SQL views, temporary tables and CTEs|Compare ways to organise intermediate results and reuse the steps of a longer SQL analysis.|cte s10
s13|sql/sql-13|SQL indexes and query optimisation|Examine how indexes affect data retrieval and compare the cost of alternative query strategies.|complexity benchmark
s14|sql/sql-14|SQL troubleshooting|Trace incorrect results to filters, joins and grouping logic and verify the repair against expected totals.|quality s8
s15|sql/sql-15|Connecting Python and pandas to SQL|Bring query results into a DataFrame and check that row counts and data types match the database.|sqlpy 15
s16|sql/sql-16|SQL analysis project|Combine filtering, joins and summaries to answer a practical question and validate the result.|joins project
workflow|lesson/scientific-workflow|The data science workflow|Follow a research question from problem definition through data collection, analysis and communication.|project 29
problems|lesson/problem-types|Types of data science problems|Distinguish descriptive, diagnostic, predictive and prescriptive questions using the decision each one supports.|objectives decisions
samples|lesson/populations-and-samples|Populations, samples and units of analysis|Define the population, decide what each observation represents and recognise when a sample can introduce bias.|d5 grain
objectives|lesson/research-objectives|Research objectives and success criteria|Translate a broad question into a measurable objective and decide what evidence would count as success.|30 loss
ethics|lesson/responsible-data-science|Responsible data science and privacy|Identify risks to privacy, fairness and consent when collecting data and reporting results.|d2 d3
grain|lesson/sql-relational-grain|Relational data and SQL analysis grain|Define what one row means before combining data so totals remain meaningful after grouping and joining.|s2 18
joins|lesson/sql-multitable-joins|Multi-table SQL joins and cardinality|Predict how many rows a join will produce when keys repeat and compare inner and outer joins with worked examples.|s8 24
cte|lesson/sql-subqueries-cte|SQL subqueries, CTEs and aggregation|Build a query in stages and verify each intermediate total before combining the results.|s10 s12
windows|lesson/sql-window-functions|SQL window functions for time series|Use partitions and ordering to compare observations over time without collapsing rows into grouped totals.|s7 s6
quality|lesson/sql-quality|SQL data quality and reconciliation|Trace missing values, duplicate records and inconsistent totals before passing query results to a model.|21 31
sqlpy|lesson/sql-python-workflow|From SQL queries to Python analysis|Plan which calculations belong in SQL and which belong in Python, then check the data passed between them.|s15 33
structures|lesson/algorithm-structures|Choosing Python data structures|Compare the cost of storing, finding and updating observations with different Python collections.|5 6
queues|lesson/algorithm-stacks-queues|Stacks and queues in data processing|Trace first-in, first-out and last-in, first-out behaviour and see how order affects processing.|4 complexity
search|lesson/algorithm-search|Search algorithms for data science|Compare finding an observation in unsorted data with locating it in a sorted collection.|4 s13
sort|lesson/algorithm-sorting|Sorting algorithms and data ordering|Trace how observations change position during a sort and compare the work required for different inputs.|17 s6
complexity|lesson/algorithm-complexity|Big O and algorithmic complexity|Estimate how running time grows with input size and distinguish constant, logarithmic, linear and quadratic work.|search s13
benchmark|lesson/algorithm-benchmarking|Benchmarking Python algorithms|Design a fair timing comparison across input sizes and decide whether an optimisation helps in practice.|13 32
vectors|lesson/linear-vectors|Vectors, norms and similarity|Represent observations as vectors and use length, distance and similarity to compare them.|11 pca
matrices|lesson/linear-matrices|Matrices in business analytics|Organise quantities in rows and columns and interpret the results of matrix operations in a business setting.|9 systems
transform|lesson/linear-transformations|Linear transformations in computer vision|See how applying a matrix changes coordinates and how the same idea applies to image transformations.|matrices 9
systems|lesson/linear-systems|Linear systems, determinants and rank|Connect the rank and determinant of a matrix to whether a system has one, many or no solutions.|matrices least
least|lesson/linear-least-squares|Projections and least squares regression|Interpret a fitted value as a projection and examine why least squares minimises the sum of squared residuals.|28 loss
eigen|lesson/linear-eigen|Eigenvalues and customer retention|Use eigenvectors to identify stable directions in a changing system and interpret repeated customer transitions.|matrices pca
pca|lesson/linear-pca-svd|PCA, SVD and dimensionality reduction|Connect principal components to singular values and compare the variation retained as dimensions are reduced.|vectors eigen
functions|lesson/calculus-functions|Functions, limits and continuity|Trace how a model output changes as its input approaches a value and identify discontinuities.|28 gradients
derivatives|lesson/calculus-derivatives|Derivatives and rates of change|Compare average and instantaneous change and interpret the slope of a curve at a chosen point.|functions descent
gradients|lesson/calculus-gradients|Partial derivatives and the chain rule|Calculate how each input affects a multivariable function and follow changes through composed functions.|vectors descent
loss|lesson/calculus-loss|Loss functions and model evaluation|Compare predictions with observed values and see how a loss function changes the penalty for large errors.|least objectives
descent|lesson/calculus-descent|Gradient descent for model training|Trace a parameter update and explore how the learning rate affects progress towards a smaller loss.|gradients loss
optimisation|lesson/calculus-optimisation|Constrained optimisation in business|Express resource limits as constraints and compare feasible solutions against a business objective.|systems decisions
integration|lesson/calculus-integration|Integration and numerical methods|Interpret an integral as accumulation and compare numerical approximations to the area under a curve.|continuous 11
events|lesson/probability-events|Probability rules and events|Define a sample space and calculate the probability of complements, unions and intersections.|types bayes
bayes|lesson/probability-bayes|Conditional probability and Bayes’ theorem|Update a prior probability using new evidence and distinguish the probability of an event from its reverse condition.|events decisions
discrete|lesson/probability-discrete|Discrete probability distributions|Assign probabilities to countable outcomes and use a distribution to describe variation in counts.|types 27
continuous|lesson/probability-continuous|Continuous probability distributions|Interpret density curves and calculate probabilities over intervals using areas rather than individual heights.|27 integration
risk|lesson/probability-risk|Expected value, variance and risk|Compare decisions with similar expected outcomes but different levels of uncertainty and variability.|12 optimisation
simulation|lesson/probability-simulation|Sampling and Monte Carlo simulation|Use repeated random samples to approximate probabilities and explore how estimates vary across trials.|samples d5
decisions|lesson/probability-decisions|Probability thresholds and classification|Compare the consequences of false positives and false negatives as a classification threshold changes.|bayes problems
"""


@lru_cache(maxsize=1)
def pages():
    routes = {"lesson": "ds101_lesson", "topic": "guest_topic",
              "unit": "guest_unit", "professional": "guest_professional", "sql": "guest_sql"}
    result = {}
    for line in COPY.strip().splitlines():
        key, slug, title, summary, links = line.split("|")
        kind, name = slug.split("/")
        path = reverse("public_learning:" + routes[kind], args=[name])
        result[key] = (path, title, summary, links.split())
    return result


def metadata(path, approved):
    from .ds101 import TITLE
    overview = {
        reverse("public_learning:guest_home"): (
            "Common Data Foundations with Python and SQL",
            "Build practical skills in Python, NumPy, pandas, SQL and visualisation through 12 modules with worked examples and interactive lessons.",
            ["data", "setup", "d1"]),
        reverse("public_learning:ds101_home"): (
            TITLE, "Study research design, SQL, algorithms, linear algebra, calculus and probability through applied data science examples and simulations.",
            ["workflow", "grain", "vectors"]),
    }
    entries = pages()
    ds_root = reverse("public_learning:ds101_home")
    if path in overview:
        title, summary, related = overview[path]
    else:
        item = next((x for x in entries.values() if x[0] == path), None)
        if not item:
            return {}
        _, title, summary, related = item
        if path.startswith(ds_root):
            title += " | DS101"
    links = [{"url": url, "title": label} for key in related
             for url, label, _, _ in [entries[key]]
             if url in approved or url.startswith(ds_root)]
    return {"search_title": title + " | BIH Learning", "search_summary": summary,
            "related_lessons": links}
