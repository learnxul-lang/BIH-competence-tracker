# DF001 — Relational databases and SQL

### Visual 01 — How databases work in a supermarket

[[visual:supermarket]]

### Visual 02 — Understanding SQL JOIN operations

[[visual:joins]]

### Real-life application — Inventory management

A supermarket sells 2,400 units of milk during a 30-day month.

\[
\text{Average daily demand}=\frac{2400}{30}=80
\]

If suppliers require three days to deliver new stock:

\[
\text{Expected demand during delivery}=80(3)=240
\]

With a safety stock of 40 units:

\[
\text{Reorder point}=240+40=280
\]

An SQL query could identify products whose remaining stock is below their estimated reorder point.

~~~sql
SELECT product_name, stock_quantity
FROM products
WHERE stock_quantity <= reorder_point;
~~~

This connects database operations to forecasting, supply chain management and business decisions.

# DF002 — Data governance

### Visual 03 — Data lineage

Data lineage describes where information originates, how it changes and where it is eventually used.

[[visual:lineage]]

### Visual 04 — Data classification

[[visual:classification]]

**Real-life applications:** academic institutions, banks, hospitals, government departments and scientific research organisations.

# DF003 — Data security and privacy

### Visual 05 — Encryption and decryption

[[visual:encryption]]

### Visual 06 — Interactive data masking

[[visual:masking]]

### Real-life application

A hospital may need to study the relationship between patients' ages and recovery periods without exposing their names or telephone numbers.

This introduces learners to:

- Privacy-preserving analysis.
- Data minimisation.
- Re-identification risks.
- Ethical use of sensitive datasets.
- Balancing analytical usefulness with privacy.

# DF004 — Data quality management

### Visual 07 — Data profiling report

A data engineer receives 10,000 customer records.

[[visual:profiling]]

The completeness of the required field being evaluated can be calculated as:

\[
\text{Completeness}=
\frac{10000-420}{10000}\times100
\]

\[
=95.8\%
\]

The exact overall percentage of problematic records cannot be calculated by simply adding every category, because a single record may contain multiple problems.

### Visual 08 — Before and after data cleaning

[[visual:before-after]]

### Visual 09 — Identifying measurement errors

[[visual:temperature]]

A weather station records temperatures between 22°C and 28°C, but suddenly reports 95°C.

Is this an actual event, a malfunctioning sensor or a recording error?

Learners should investigate the measurement before deciding whether to remove, correct or retain it. This is particularly relevant to scientific experiments, manufacturing and Internet of Things (IoT) systems.

# DF005 — Applied and inferential statistics

This should receive the largest expansion because statistics is central to all three data specialisations. I would develop it as a complete introductory applied statistics component, rather than a brief overview.

## 5.1 Understanding distributions

A distribution describes how the values in a dataset are spread.

Different real-world phenomena produce different distributions.

[[visual:distributions]]

### Real-life applications

| Field | Variable studied | Possible distribution |
|---|---|---|
| Chemistry | Repeated instrumental measurements | Approximately normal |
| Economics | Household income | Right-skewed |
| Education | Marks in an easy examination | Left-skewed |
| Transport | Traffic volume across a day | Bimodal |
| Computing | Fairly generated random numbers | Uniform |

Students must learn to inspect real observations rather than assume that every dataset follows a normal distribution.

## 5.2 Histograms and frequency distributions

A histogram displays the frequency of numerical observations within intervals.

Suppose a manufacturing company measures the mass of 100 products.

[[visual:histogram]]

The original individual measurements are unavailable. However, we can approximate the mean using the midpoint of each interval.

| Mass interval (g) | Midpoint | Frequency |
|---|---:|---:|
| 90–94 | 92 | 3 |
| 94–98 | 96 | 19 |
| 98–102 | 100 | 54 |
| 102–106 | 104 | 19 |
| 106–110 | 108 | 5 |

\[
\bar{x}\approx\frac{\sum f_ix_i}{\sum f_i}
\]

\[
\bar{x}\approx\frac{10016}{100}
\]

\[
\boxed{\bar{x}\approx100.16\text{ g}}
\]

This is an approximation because we have used class midpoints instead of the original measurements.

**Real-life use:** quality control in manufacturing, pharmaceutical production, food packaging and analytical chemistry.

## 5.3 Understanding variance and standard deviation

Two datasets may have the same mean but very different levels of variability.

[[visual:variance]]

Both machines produce an average mass of 100 g, but Machine A is much more consistent.

For a complete population of measurements:

\[
\sigma=\sqrt{\frac{\sum(x_i-\mu)^2}{N}}
\]

For a sample used to estimate population variance:

\[
s=\sqrt{\frac{\sum(x_i-\bar{x})^2}{n-1}}
\]

The distinction between accuracy and precision should also be taught visually.

[[visual:precision]]

This is especially important for chemistry, laboratory instrumentation, engineering and sensor calibration.

## 5.4 Normal distributions and the empirical rule

The normal distribution is a continuous probability distribution that is symmetric around its mean.

Its probability density function is:

\[
f(x)=\frac{1}{\sigma\sqrt{2\pi}}
e^{-\frac{(x-\mu)^2}{2\sigma^2}}
\]

### Visual 10 — Interactive normal distribution laboratory

[[visual:normal]]

### Real-life application — Manufacturing tolerances

Suppose a bottling machine produces bottles with an average volume of 500 mL and a standard deviation of 5 mL, following an approximately normal distribution.

| Interval | Approximate proportion |
|---|---:|
| 495–505 mL | 68.27% |
| 490–510 mL | 95.45% |
| 485–515 mL | 99.73% |

For 10,000 bottles:

\[
10000(0.9545)=9545
\]

Approximately 9,545 bottles are expected to contain between 490 mL and 510 mL.

Approximately 455 bottles would fall outside this interval.

This allows a manufacturer to estimate the number of products that may fail a specified tolerance.

## 5.5 Z-scores and standardisation

A Z-score describes how far an observation lies from the mean, measured in standard deviations.

\[
z=\frac{x-\mu}{\sigma}
\]

### Visual 11 — Comparing learners fairly

[[visual:zscore]]

Consider two learners:

| Learner | Mark | Class mean | SD | Z-score |
|---|---:|---:|---:|---:|
| A | 80% | 65% | 10 | 1.50 |
| B | 85% | 80% | 5 | 1.00 |

Learner A scored lower in absolute marks but performed better relative to the variability and mean of their own class.

**Other applications:** financial risk assessment, anomaly detection, scientific measurement comparisons and feature standardisation for machine learning.

## 5.6 Box plots and outlier detection

A box plot represents the median, quartiles and spread of a dataset.

[[visual:boxplot]]

The interquartile range is:

\[
IQR=Q_3-Q_1
\]

\[
IQR=80-60=20
\]

A common rule for identifying potential outliers uses:

\[
\text{Lower fence}=Q_1-1.5(IQR)=30
\]

\[
\text{Upper fence}=Q_3+1.5(IQR)=110
\]

A mark of 10% is therefore a potential outlier in this example.

An outlier is not necessarily incorrect. It may represent a genuine observation that requires investigation.

## 5.7 Sampling and the central limit theorem

The central limit theorem explains why sample means often become approximately normally distributed as sample size increases, under suitable conditions, even when the underlying population is not normally distributed.

[[visual:clt]]

### Visual 12 — Interactive sample-size approximation

[[visual:sample-size]]

### Why this matters in industry

A large hospital wants to estimate the average waiting time for patients. Increasing the number of independently sampled patients reduces uncertainty about the mean.

| Sample size | Standard error |
|---:|---:|
| 4 | 6.00 min |
| 16 | 3.00 min |
| 36 | 2.00 min |
| 64 | 1.50 min |
| 100 | 1.20 min |
| 400 | 0.60 min |

Notice that quadrupling the sample size halves the standard error.

## 5.8 Confidence intervals and survey approximations

Suppose an organisation surveys 500 students and discovers that 40 do not have reliable internet access.

The estimated population proportion is:

\[
\hat p=\frac{40}{500}=0.08
\]

An approximate 95% confidence interval is:

\[
\hat p\pm1.96\sqrt{\frac{\hat p(1-\hat p)}{n}}
\]

\[
0.08\pm0.0238
\]

\[
\boxed{5.62\%\text{ to }10.38\%}
\]

[[visual:survey]]

If the university has 20,000 students, an approximate planning estimate would be:

\[
20000(0.08)=1600
\]

An estimated 1,600 students may need internet support. The corresponding interval is approximately 1,124 to 2,076 students.

This is how statistics can assist universities with resource allocation rather than relying on assumptions.

## 5.9 Probability distributions and approximations

Probability distributions allow analysts to model uncertain events and estimate how frequently they may occur.

### Binomial distribution

The binomial distribution models the number of successes in a fixed number of independent trials with the same success probability.

\[
P(X=k)=\binom nkp^k(1-p)^{n-k}
\]

### Visual 13 — Interactive manufacturing defect simulator

[[visual:binomial]]

### Poisson approximation to the binomial distribution

When there are many independent trials and each event has a small probability, the binomial distribution can often be approximated using a Poisson distribution.

\[
\lambda=np
\]

\[
P(X=k)\approx\frac{e^{-\lambda}\lambda^k}{k!}
\]

Suppose a factory produces 1,000 electronic components and the probability of a defective component is 0.002.

\[
\lambda=1000(0.002)=2
\]

The probability of producing no defective components can be estimated as:

\[
P(X=0)\approx e^{-2}=0.13534
\]

The exact binomial probability is:

\[
P(X=0)=(0.998)^{1000}\approx0.13506
\]

| Method | Probability |
|---|---:|
| Exact binomial | 13.506% |
| Poisson approximation | 13.534% |
| Absolute difference | 0.028 percentage points |

[[visual:poisson]]

The nearly overlapping bars demonstrate why approximations can be useful for simplifying calculations.

Other applications include rare insurance claims, equipment failures, network errors and arrivals at service centres, provided the relevant modelling assumptions are reasonable.

## 5.10 Correlation and relationships between variables

Correlation describes the strength and direction of association between variables.

[[visual:correlation]]

| Relationship | Real-life example |
|---|---|
| Positive | Study time and examination marks may increase together |
| Negative | Product price and demand may move in opposite directions |
| Little correlation | Shoe size and examination marks |
| Nonlinear | Enzyme activity and temperature |

A weak linear correlation does not necessarily mean that there is no relationship.

## 5.11 Linear regression and prediction

Regression estimates the relationship between a dependent variable and one or more independent variables.

For simple linear regression:

\[
\hat y=a+bx
\]

Suppose the following synthetic dataset represents daily study time and student marks.

| Study hours | Mark |
|---:|---:|
| 1 | 48% |
| 2 | 52% |
| 3 | 59% |
| 4 | 62% |
| 5 | 70% |
| 6 | 72% |
| 7 | 79% |
| 8 | 86% |

### Visual 14 — Interactive regression laboratory

[[visual:regression]]

For a student studying 6 hours:

\[
\hat y=42+5.333(6)
\]

\[
\hat y\approx74\%
\]

The observed mark is 72%, giving a residual of:

\[
e=y-\hat y=72-74=-2
\]

### Industrial and scientific applications

| Industry | Independent variable | Predicted variable |
|---|---|---|
| Chemistry | Solution concentration | Absorbance |
| Energy | Electrical current | Voltage under ohmic conditions |
| Retail | Advertising expenditure | Sales |
| Agriculture | Rainfall | Crop yield |
| Education | Study time | Assessment performance |
| Cloud computing | Number of active users | Server resource consumption |

### Scientific application — Calibration curves

Using the Beer–Lambert relationship, a chemist can estimate an unknown concentration from measured absorbance within an appropriate linear calibration range.

[[visual:calibration]]

For the illustrative calibration equation:

\[
A=0.07C
\]

If the absorbance of an unknown sample is 0.35:

\[
C=\frac{0.35}{0.07}
\]

\[
\boxed{C\approx5.00\text{ mg/L}}
\]

This makes regression directly applicable to analytical chemistry and materials science.

## 5.12 Hypothesis testing

Hypothesis testing evaluates whether observed data provides sufficient statistical evidence against a stated null hypothesis.

### Visual 15 — Interactive industrial hypothesis test

A production line is designed to manufacture components with a mean mass of 100 g.

Assume the population standard deviation is known to be 12 g, and an independent random sample of 36 components is collected.

\[
H_0:\mu=100
\]

\[
H_1:\mu\ne100
\]

[[visual:hypothesis]]

Students must understand that statistical significance is not necessarily the same as practical importance.

A statistically significant difference of 0.1 g may be irrelevant for some industrial applications, while a difference of 5 g could be costly.

Additional visual lessons should explain:

- Type I and Type II errors.
- Statistical power.
- Effect sizes.
- Independent and paired t-tests.
- Chi-square distributions and independence testing.
- ANOVA and variation between groups.

## 5.13 Time series analysis and forecasting

A time series is a collection of observations recorded in chronological order.

### Visual 16 — Actual observations and moving averages

[[visual:moving-average]]

A simple forecast of January sales using the previous three months is:

\[
\hat y_{\text{Jan}}=\frac{230+220+270}{3}
\]

\[
\boxed{\hat y_{\text{Jan}}\approx240\text{ units}}
\]

This approximation may underestimate future sales when there is an increasing trend.

### Understanding time series components

[[visual:time-components]]

Applications include electricity demand forecasting, stock management, website traffic, weather analysis and server capacity planning.

## 5.14 Python implementation of applied statistics

Learners should reproduce the mathematical calculations in Python using their existing NumPy, Pandas and Matplotlib knowledge, alongside introductory SciPy.

~~~python
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import norm

# Illustrative normal population
mean = 500
standard_deviation = 5

x = np.linspace(480, 520, 400)

density = norm.pdf(
    x,
    loc=mean,
    scale=standard_deviation
)

plt.plot(x, density)

plt.fill_between(
    x, density,
    where=(x >= 490) & (x <= 510),
    alpha=0.4
)

plt.xlabel("Bottle volume (mL)")
plt.ylabel("Probability density")
plt.title("Manufacturing volume distribution")
plt.show()
~~~

The code should be executable inside a laboratory, with the resulting graph rendered immediately and the variables editable.

### Proposed expansion of statistics laboratories

| Laboratory | Practical investigation |
|---|---|
| DF005-L01 | Sampling and confidence intervals |
| DF005-L02 | Hypothesis testing |
| DF005-L03 | Correlation and regression |
| DF005-L04 | Histograms and probability distributions |
| DF005-L05 | Accuracy, precision and uncertainty |
| DF005-L06 | Manufacturing quality control |
| DF005-L07 | Binomial and Poisson approximations |
| DF005-L08 | Z-scores and feature standardisation |
| DF005-L09 | Outlier detection and box plots |
| DF005-L10 | Central limit theorem simulations |
| DF005-L11 | Scientific calibration curves |
| DF005-L12 | Time series forecasting |
| DF005-L13 | Survey analysis and population estimation |
| DF005-L14 | Comparing multiple groups |
| DF005-L15 | Applied statistics competency project |

# DF006 — ETL and data engineering

### Visual 17 — Extracting data from real-world sources

[[visual:ingestion]]

### Visual 18 — Batch versus stream processing

[[visual:batch-stream]]

### Real-life approximation — Sensor data volumes

A manufacturing plant has 200 temperature sensors. Each sensor sends one 100-byte measurement every second.

\[
200\times100=20000\text{ bytes/s}
\]

\[
20000\times86400=1.728\times10^9
\]

The system generates approximately **1.728 GB of raw payload data per day**, using decimal storage units.

[[visual:sensors]]

This links Data Engineering with networking, IoT, DevOps and infrastructure planning.

# DF007 — Business intelligence

### Visual 19 — Retail business performance dashboard

[[visual:retail]]

### Visual 20 — Customer conversion funnel

[[visual:funnel]]

\[
\text{Conversion rate}=
\frac{500}{10000}\times100=5\%
\]

Learners can investigate where potential customers leave the purchasing process. The same technique can be applied to BIH registrations, online course enrolment and laboratory completion.

# DF008 — Cloud data infrastructure

### Visual 21 — Understanding scalable infrastructure

[[visual:scalability]]

### Visual 22 — Estimating infrastructure costs

[[visual:cloud-cost]]

This teaches learners to calculate storage requirements, compare infrastructure alternatives and understand the cost implications of technical decisions.

# DF009 — Data storytelling and communication

### Visual 23 — Correlation does not imply causation

[[visual:confounding-scatter]]

It may appear that buying ice cream causes people to visit swimming pools. However, there is another variable influencing both activities.

[[visual:confounding-diagram]]

Hot weather is a possible common cause, also called a confounding variable in an appropriate causal analysis.

Students should learn how to distinguish evidence, assumptions, interpretations and conclusions.

### Visual 24 — Communicating forecasts responsibly

[[visual:forecast]]

Instead of communicating that March demand **will be 400 units**, a responsible analyst explains that 400 is the central forecast and that other outcomes are possible.

The bounds in this example are illustrative planning scenarios, not statistically calculated prediction intervals. A later laboratory should teach learners how to estimate genuine prediction intervals and evaluate forecasting errors.

# DF010 — Professional competency assessment

The assessment environment should also include visual and interactive problems, not only multiple-choice questions.

### Example — Performance-based statistical assessment

[[visual:stats-assessment]]

Other assessments should require learners to interpret database diagrams, correct data pipelines, investigate unusual measurements, identify misleading graphs, calculate confidence intervals and evaluate business decisions.
