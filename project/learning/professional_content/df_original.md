# DF001 — Relational databases and SQL

## 1. Introduction to databases

A database is an organised collection of data that can be stored, accessed, updated and managed electronically.

Imagine a university with 20,000 students. It needs to store student names, registration details, academic results and course information.

Instead of keeping thousands of separate documents, the university can use a database.

[[visual:database-examples]]

### Types of databases

| Database type | Description | Examples |
|---|---|---|
| Relational | Stores data in related tables | PostgreSQL, MySQL, SQLite |
| Document | Stores document-like records | MongoDB |
| Key-value | Stores values associated with unique keys | Redis |
| Graph | Stores entities and their relationships | Neo4j |
| Column-oriented | Organises storage around columns for efficient analytical workloads | ClickHouse |

## 2. Relational database structure

A relational database organises information into tables consisting of rows and columns.

[[visual:relations]]

A **primary key** uniquely identifies a record in a table.

A **foreign key** references a key in another table, creating a relationship between the tables.

Other concepts to be introduced include database schemas, constraints, indexes, normalisation (1NF–3NF), cardinality and entity relationship diagrams.

## 3. Introduction to SQL

SQL stands for Structured Query Language. It is used to interact with relational databases.

| Command | Purpose |
|---|---|
| SELECT | Retrieve information |
| INSERT | Add information |
| UPDATE | Modify information |
| DELETE | Remove records |
| CREATE | Create database objects |
| WHERE | Filter records |
| GROUP BY | Group related records |
| ORDER BY | Sort results |
| JOIN | Combine related tables |

### Interactive simulation — SQL Query Explorer

[[visual:sql]]

### 4. Connecting Python to databases

~~~python
import sqlite3
import pandas as pd

connection = sqlite3.connect("students.db")

df = pd.read_sql_query(
    "SELECT * FROM students",
    connection
)

print(df.head())

connection.close()
~~~

This connects the student's existing Python and Pandas knowledge to relational databases.

### Proposed practical laboratories

| Lab | Practical activity |
|---|---|
| DF001-L01 | Create a relational student database |
| DF001-L02 | Filter, aggregate and join tables using SQL |
| DF001-L03 | Connect Python and Pandas to SQLite |

**Career applications:** Data Analyst, Database Administrator, Data Engineer and Data Scientist.

# DF002 — Data governance

## 1. What is data governance?

Data governance is the collection of policies, responsibilities, standards and processes that determine how an organisation manages its data.

It ensures that data is reliable, secure, available to authorised users and used responsibly.

For example, at BIH, participants should be able to access their own assessment results, but they should not be able to change their grades or access another participant's confidential information.

## 2. Data governance roles

| Role | Responsibility |
|---|---|
| Data owner | Accountable for a particular collection of data |
| Data steward | Maintains data quality and standards |
| Data custodian | Maintains technical storage and protection |
| Data producer | Creates or collects data |
| Data consumer | Uses data for analysis or decision-making |

## 3. The data life cycle

[[visual:lifecycle]]

| Stage | Example |
|---|---|
| Collection | A learner submits a registration form |
| Storage | Their information is saved in a database |
| Processing | Their assessment average is calculated |
| Use | A tutor reviews their academic progress |
| Archiving | Inactive records are retained according to policy |
| Disposal | Records are securely removed when no longer required |

## 4. Metadata and data dictionaries

Metadata is information that describes other data.

For example, a photograph may contain metadata describing its creation date, dimensions and file size.

A data dictionary documents the meaning and permitted structure of fields in a dataset.

| Field | Data type | Description | Validation |
|---|---|---|---|
| student_id | Integer | Unique identifier | Required and unique |
| mark | Float | Assessment percentage | 0–100 |
| department | String | Academic department | Approved categories |
| date_joined | Date | Registration date | Valid date |

Additional lessons will cover data catalogues, lineage, ownership, retention policies, audit trails and master data management.

### Proposed practical laboratories

| Lab | Practical activity |
|---|---|
| DF002-L01 | Develop a data dictionary |
| DF002-L02 | Design a data life cycle policy |
| DF002-L03 | Assign data governance responsibilities |

**Career applications:** Data Steward, Data Engineer, Data Governance Analyst and Database Administrator.

# DF003 — Data security, privacy and POPIA

## 1. Data security

Data security refers to protecting information against unauthorised access, modification, disclosure, destruction or loss.

Three fundamental principles of information security are confidentiality, integrity and availability.

[[visual:cia]]

| Principle | Real-life example |
|---|---|
| Confidentiality | Only authorised personnel access student records |
| Integrity | Unauthorised users cannot alter examination marks |
| Availability | Students can access learning resources when required |

## 2. Data protection techniques

| Technique | Purpose |
|---|---|
| Encryption | Protects data by making it unreadable without the appropriate key |
| Hashing | Produces a digest for purposes such as integrity verification |
| Data masking | Conceals sensitive portions of information |
| Anonymisation | Removes identification capability |
| Pseudonymisation | Replaces identifying information with alternative identifiers |
| Access control | Restricts information according to permissions |
| Backups | Supports recovery following data loss |

## 3. Interactive simulation — Role-based access control

[[visual:access]]

## 4. Protection of Personal Information Act (POPIA)

POPIA is South African legislation regulating the processing of personal information.

The course will introduce its eight conditions for lawful processing in plain English.

| Condition | Practical meaning |
|---|---|
| Accountability | Take responsibility for compliance |
| Processing limitation | Collect and process information lawfully and proportionately |
| Purpose specification | Establish a clear purpose for collection |
| Further processing limitation | Restrict incompatible secondary uses |
| Information quality | Maintain accurate information |
| Openness | Be transparent about processing |
| Security safeguards | Protect personal information |
| Data subject participation | Respect individuals' information rights |

Students will also learn about sensitive information, lawful grounds for processing, ethical data collection, GDPR awareness and incident reporting.

### Proposed practical laboratories

| Lab | Practical activity |
|---|---|
| DF003-L01 | Mask sensitive information using Python |
| DF003-L02 | Design role-based access permissions |
| DF003-L03 | Conduct a simulated POPIA compliance review |

All practical exercises will use synthetic or appropriately anonymised data.

# DF004 — Data quality management

## 1. What is data quality?

Data quality describes how suitable and reliable a dataset is for its intended purpose.

Incorrect data can produce incorrect conclusions, even when the analyst uses the correct mathematical techniques.

### Dimensions of data quality

| Dimension | Question |
|---|---|
| Accuracy | Is the information correct? |
| Completeness | Is required information missing? |
| Consistency | Does information agree across sources? |
| Timeliness | Is the information up to date? |
| Validity | Does it follow the required rules? |
| Uniqueness | Are there unnecessary duplicates? |

## 2. Common data quality problems

Consider the following dataset:

| ID | Name | Mark | Department |
|---|---|---:|---|
| 101 | Thando | 85 | Data Science |
| 102 | Musa | — | Data Engineering |
| 103 | Ayanda | 150 | Data Analytics |
| 101 | Thando | 85 | Data Science |
| 104 | Lerato | 65 | data science |

This dataset contains missing values, duplicates, inconsistent naming and an invalid mark.

### Interactive simulation — Data Cleaning Laboratory

[[visual:cleaning]]

## 3. Data cleaning using Pandas

~~~python
import pandas as pd

df = pd.read_csv("students.csv")

# Remove exact duplicate rows
df = df.drop_duplicates()

# Identify missing values
print(df.isnull().sum())

# Standardise department names
df["department"] = (
    df["department"].str.strip().str.title()
)

# Identify invalid marks
invalid = df["mark"].notna() & (
    (df["mark"] < 0) | (df["mark"] > 100)
)

print(df[invalid])
~~~

Students will learn why missing values should not automatically be replaced with zero, and why outliers should be investigated rather than automatically deleted.

Additional content will include data profiling, validation rules, missing-data mechanisms, imputation, sampling bias and quality monitoring.

### Proposed practical laboratories

| Lab | Practical activity |
|---|---|
| DF004-L01 | Profile a dataset containing quality problems |
| DF004-L02 | Clean and validate a CSV dataset using Pandas |
| DF004-L03 | Generate a data quality report |

# DF005 — Inferential statistics

## 1. Descriptive versus inferential statistics

Descriptive statistics summarises the data that has already been collected.

Inferential statistics uses sample data to draw conclusions about a larger population while accounting for uncertainty.

[[visual:population]]

For example, instead of asking every student at a university about internet accessibility, a researcher may select a representative sample of 400 students.

## 2. Statistical concepts

| Concept | Description |
|---|---|
| Population | Entire group being investigated |
| Sample | Subset of the population |
| Parameter | Numerical characteristic of a population |
| Statistic | Numerical characteristic calculated from a sample |
| Standard error | Measures sampling variability of an estimator |
| Confidence interval | An interval estimated using a method with a stated long-run coverage rate |
| Hypothesis testing | Evaluates evidence against a statistical claim |

### Standard error of the mean

\[
SE=\frac{\sigma}{\sqrt{n}}
\]

Where:

- \(\sigma\) is the population standard deviation.
- \(n\) is the sample size.

When the population standard deviation is known, an approximate 95% confidence interval for the mean is:

\[
\bar{x}\pm1.96\frac{\sigma}{\sqrt{n}}
\]

## 3. Interactive simulation — Sample size and uncertainty

[[visual:confidence]]

## 4. Hypothesis testing

Suppose BIH introduces interactive simulations and wants to investigate whether they improve assessment performance.

The research hypotheses could be:

\[
H_0:\mu_{\text{new}}=\mu_{\text{old}}
\]

\[
H_1:\mu_{\text{new}}\ne\mu_{\text{old}}
\]

Students will be introduced to significance levels, p-values, Type I and Type II errors, t-tests, chi-square tests, ANOVA, correlation and regression.

~~~python
from scipy.stats import ttest_ind

traditional = [65, 70, 58, 72, 68]
interactive = [78, 82, 75, 86, 80]

statistic, p_value = ttest_ind(
    traditional,
    interactive,
    equal_var=False
)

print("Test statistic:", statistic)
print("P-value:", p_value)
~~~

The students must also evaluate whether the experimental design supports the conclusion, instead of relying solely on the p-value.

### Proposed practical laboratories

| Lab | Practical activity |
|---|---|
| DF005-L01 | Sampling and confidence intervals |
| DF005-L02 | Hypothesis testing using SciPy |
| DF005-L03 | Correlation, regression and interpretation |

# DF006 — ETL processes and data pipelines

## 1. Introduction to ETL

ETL stands for Extract, Transform and Load. It describes a process used to move data from different sources into a destination where it can be stored and analysed.

[[visual:etl-diagram]]

### Real-life example

A supermarket has a sales CSV file, an inventory database and a JSON file containing supplier information.

An ETL pipeline combines and prepares this information so management can analyse sales and stock availability.

## 2. ETL versus ELT

| ETL | ELT |
|---|---|
| Extract, Transform, Load | Extract, Load, Transform |
| Transformation occurs before loading into the target | Transformation occurs within the target environment |
| Useful when data requires preparation before storage | Common in modern analytical data platforms |

Students will also learn about batch processing, streaming data, APIs, incremental loading, scheduling and pipeline monitoring.

## 3. Interactive simulation — Pipeline Operations

[[visual:pipeline]]

## 4. Building an ETL pipeline using Python

~~~python
import pandas as pd
import sqlite3

# Extract
df = pd.read_csv("sales.csv")

# Transform
df = df.drop_duplicates()

df["revenue"] = (
    df["quantity"] * df["unit_price"]
)

df = df[df["quantity"] > 0]

# Load
with sqlite3.connect("analytics.db") as connection:
    df.to_sql(
        "sales",
        connection,
        if_exists="append",
        index=False
    )
~~~

This is an introductory example. Production pipelines will additionally require transaction handling, logging, unique identifiers and safeguards against duplicate loading when a job is repeated.

### Proposed practical laboratories

| Lab | Practical activity |
|---|---|
| DF006-L01 | Extract information from CSV, JSON and XML |
| DF006-L02 | Build a Python data transformation pipeline |
| DF006-L03 | Develop a logged ETL pipeline with a database destination |

# DF007 — Business intelligence and dashboards

## 1. Business intelligence

Business intelligence (BI) involves collecting, processing and presenting data to help organisations make informed decisions.

A dashboard is a visual interface that brings together important measurements and indicators.

A key performance indicator (KPI) is a measurable value used to evaluate progress towards a specific objective.

| Organisation | Example KPI |
|---|---|
| University | Graduation rate |
| Retail store | Monthly revenue |
| Hospital | Average patient waiting time |
| Online learning platform | Course completion rate |
| Software company | System availability |

## 2. Interactive simulation — BIH Business Dashboard

[[visual:dashboard]]

## 3. Dashboard design principles

Dashboards must prioritise clarity, relevance, readability and accurate interpretation. Students will learn how to select appropriate visualisations, apply filters, create calculated metrics and design reports for different audiences.

| Visualisation | Suitable application |
|---|---|
| Bar chart | Comparing categories |
| Line chart | Examining trends over time |
| Histogram | Understanding distributions |
| Scatter plot | Investigating relationships |
| Box plot | Comparing distributions and identifying potential outliers |
| Heat map | Identifying patterns across two dimensions |
| KPI card | Displaying an important measurement |

## 4. Business intelligence tools

The course will introduce Microsoft Power BI, Tableau, Excel pivot tables, Apache Superset, Plotly and Python-based dashboard development.

### Proposed practical laboratories

| Lab | Practical activity |
|---|---|
| DF007-L01 | Calculate business KPIs using Python |
| DF007-L02 | Build an interactive analytical dashboard |
| DF007-L03 | Create a management performance report |

# DF008 — Cloud data environments

## 1. Introduction to cloud computing

Cloud computing refers to the delivery of computing resources such as servers, storage, databases, networking and software over a network, commonly the internet.

Instead of purchasing and maintaining all its own physical servers, an organisation can obtain computing resources from a cloud provider.

[[visual:cloud]]

## 2. Cloud service models

| Model | Description | Example |
|---|---|---|
| IaaS | Access to virtual computing infrastructure | Virtual machines |
| PaaS | Managed platform for developing applications | Managed application hosting |
| SaaS | Complete software delivered as a service | Online business applications |

Students will also explore public, private and hybrid clouds, together with the shared responsibility model.

## 3. Modern data storage architectures

| Architecture | Purpose |
|---|---|
| Operational database | Supports everyday transactions |
| Data warehouse | Supports structured analytical workloads |
| Data lake | Stores large volumes of data in varied formats |
| Data lakehouse | Combines lake-style storage with warehouse-like management and analytics |
| Data mart | Supports a particular business unit or analytical function |

[[visual:storage-architectures]]

## 4. Interactive simulation — Cloud Storage Selector

[[visual:cloud-selector]]

## 5. Cloud technologies

The additional lessons will introduce AWS, Microsoft Azure, Google Cloud, managed databases, object storage, file and block storage, containers, scalability, redundancy, cloud costs and data residency.

Practical work should begin with free local environments and simulated cloud resources so that students are not required to purchase cloud subscriptions.

### Proposed practical laboratories

| Lab | Practical activity |
|---|---|
| DF008-L01 | Design a cloud data architecture |
| DF008-L02 | Simulate uploading and retrieving objects |
| DF008-L03 | Compare storage solutions, reliability and costs |

# DF009 — Business reporting and data storytelling

## 1. What is data storytelling?

Data storytelling is the process of communicating insights through a combination of data, visualisations and explanations.

A good data professional must not only analyse information but also communicate what the results mean and what actions should be considered.

[[visual:storytelling]]

## 2. The four types of analytics

| Type | Question answered | Example |
|---|---|---|
| Descriptive | What happened? | 400 students registered |
| Diagnostic | Why did it happen? | Investigate factors associated with increased registrations |
| Predictive | What might happen next? | Forecast future registrations |
| Prescriptive | What should we do? | Recommend resource allocation based on evidence |

## 3. Worked example — Educational performance

Suppose a learning platform records the following average assessment marks after introducing additional educational resources.

[[visual:marks-trend]]

### Calculating the improvement

Absolute change:

\[
82-58=24\text{ percentage points}
\]

Relative improvement:

\[
\frac{82-58}{58}\times100=41.38\%
\]

**Observation:** Average assessment marks increased over the six-month period.

**Interpretation:** The improvement coincided with the introduction of additional learning resources, although this alone does not prove that the resources caused the improvement.

**Recommendation:** Conduct a controlled evaluation to determine their effectiveness.

## 4. Interactive simulation — Misleading visualisations

[[visual:misleading]]

Additional lessons will cover executive summaries, audience selection, report automation, accessible visualisations, avoiding misleading statistics, communicating uncertainty and responsible use of AI-generated insights.

### Proposed practical laboratories

| Lab | Practical activity |
|---|---|
| DF009-L01 | Identify and correct misleading visualisations |
| DF009-L02 | Produce an evidence-based business report |
| DF009-L03 | Present analytical findings to management |

# DF010 — Professional Data+ assessment preparation

This competency will complement the existing BIH capstone assessment rather than replace it.

## 1. Professional examination domains

The assessment preparation will follow the five broad domains of CompTIA Data+ V2 (DA0-002), which also introduces updated cloud and AI-related competencies.

[[visual:domains]]

## 2. Proposed professional practice infrastructure

| Assessment resource | Proposed quantity |
|---|---:|
| Conceptual questions | 200 |
| Scenario-based questions | 150 |
| Performance-based questions | 50 |
| Mock examinations | 5 |
| Additional applied competency projects | 3 |
| Total reusable question bank | 400 |

All questions will be independently written rather than copied from actual CompTIA examinations.

## 3. Interactive assessment preview

[[visual:quiz]]

## 4. Additional professional competency projects

**Project 01 — Retail Intelligence System**

Analyse sales, clean customer datasets, construct a relational database, calculate KPIs and create a business dashboard.

Data Analytics emphasis

**Project 02 — Educational Performance Research**

Investigate student performance, conduct hypothesis testing, build a basic predictive model and communicate findings responsibly.

Data Science emphasis

**Project 03 — Integrated Data Pipeline**

Extract information from multiple sources, validate records, transform information and load it into a database with monitoring.

Data Engineering emphasis

### Proposed practical laboratories

| Lab | Practical activity |
|---|---|
| DF010-L01 | Integrated data preparation challenge |
| DF010-L02 | Professional analytical investigation |
| DF010-L03 | End-to-end professional competency assessment |
