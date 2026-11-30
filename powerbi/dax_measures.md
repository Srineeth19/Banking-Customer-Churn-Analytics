# Power BI DAX Measures

> Banking Customer Churn & Risk Analytics Dashboard
> Data model: single fact table `fCustomers` (imported from
> `outputs/powerbi/customer_fact_table.csv` or the MySQL `banking_analytics.customers`
> table enriched with the risk columns) plus a `dimGeography` helper table.
>
> Every measure below is written to respond correctly to report slicers and
> filter context (they use the fact table columns directly, so any visual,
> slicer or page-level filter on the model automatically recalculates them).
>
> The expected values produced by these measures on the full dataset were
> recomputed from the data and validated in
> `outputs/logs/dashboard_validation_log.txt` (CHECK 6).

## Naming convention

All measures use the prefix `m_` so they sort together in the Measures pane.

## 1. Core customer KPIs

### m_TotalCustomers
```dax
m_TotalCustomers := DISTINCTCOUNT(fCustomers[CustomerId])
```
Counts distinct customers in the current filter context. Uses `DISTINCTCOUNT`
so CustomerId (the business key) is never double-counted even if the model is
extended with related tables.

**Expected value:** 10,000

### m_ChurnedCustomers
```dax
m_ChurnedCustomers := CALCULATE(
    [m_TotalCustomers],
    fCustomers[Exited] = 1
)
```
Counts customers whose churn flag is 1 inside the current filter context.

**Expected value:** 2,037

### m_RetainedCustomers
```dax
m_RetainedCustomers := CALCULATE(
    [m_TotalCustomers],
    fCustomers[Exited] = 0
)
```
Counts customers who stayed with the bank (Exited = 0).

**Expected value:** 7,963

### m_ChurnRate
```dax
m_ChurnRate := DIVIDE([m_ChurnedCustomers], [m_TotalCustomers], 0)
```
Churn rate as a percentage (format as *Percentage*, 1 decimal). The third
argument `0` prevents divide-by-zero errors when filters remove all customers.

**Expected value:** 20.37%

### m_RetentionRate
```dax
m_RetentionRate := DIVIDE([m_RetainedCustomers], [m_TotalCustomers], 0)
```
Retention rate, formatted as *Percentage*.

**Expected value:** 79.63%

## 2. Activity KPIs

### m_ActiveCustomers
```dax
m_ActiveCustomers := CALCULATE(
    [m_TotalCustomers],
    fCustomers[CustomerStatus] = "Active"
)
```
Counts customers with `CustomerStatus = "Active"` (derived from
`IsActiveMember = 1`).

**Expected value:** 5,151

### m_InactiveCustomers
```dax
m_InactiveCustomers := CALCULATE(
    [m_TotalCustomers],
    fCustomers[CustomerStatus] = "Inactive"
)
```
Counts inactive customers — the key early-warning churn population.

**Expected value:** 4,849

## 3. Financial KPIs

### m_AverageCustomerAge
```dax
m_AverageCustomerAge := AVERAGE(fCustomers[Age])
```
Mean age of customers in the current filter context.

**Expected value:** 38.92

### m_AverageCreditScore
```dax
m_AverageCreditScore := AVERAGE(fCustomers[CreditScore])
```
Mean credit score in the current filter context.

**Expected value:** 650.53

### m_AverageCustomerBalance
```dax
m_AverageCustomerBalance := AVERAGE(fCustomers[Balance])
```
Mean account balance in the current filter context.

**Expected value:** 76,485.89

### m_TotalCustomerBalance
```dax
m_TotalCustomerBalance := SUM(fCustomers[Balance])
```
Total balance held by all customers in the filter context.

**Expected value:** 764,858,892.88

### m_ChurnedCustomerBalance
```dax
m_ChurnedCustomerBalance := CALCULATE(
    SUM(fCustomers[Balance]),
    fCustomers[Exited] = 1
)
```
**Financial exposure**: total balance that left the bank with churned
customers. This is the headline risk-value measure on Page 3.

**Expected value:** 185,588,094.63

### m_AverageBalanceChurnedCustomers
```dax
m_AverageBalanceChurnedCustomers := CALCULATE(
    AVERAGE(fCustomers[Balance]),
    fCustomers[Exited] = 1
)
```
Average balance of churned customers — useful on the retention KPI card to
quantify the average value lost per churn event.

## 4. Risk KPIs

### m_HighRiskCustomers
```dax
m_HighRiskCustomers := CALCULATE(
    [m_TotalCustomers],
    fCustomers[RiskCategory] = "High Risk"
)
```
Counts customers in the **High Risk** heuristic category (score >= 60).

**Expected value:** 2,876

### m_MediumRiskCustomers
```dax
m_MediumRiskCustomers := CALCULATE(
    [m_TotalCustomers],
    fCustomers[RiskCategory] = "Medium Risk"
)
```
Counts customers in the **Medium Risk** category (35 <= score < 60).

**Expected value:** 5,222

### m_LowRiskCustomers
```dax
m_LowRiskCustomers := CALCULATE(
    [m_TotalCustomers],
    fCustomers[RiskCategory] = "Low Risk"
)
```
Counts customers in the **Low Risk** category (score < 35).

**Expected value:** 1,902

### m_HighRiskCustomerPercentage
```dax
m_HighRiskCustomerPercentage := DIVIDE([m_HighRiskCustomers], [m_TotalCustomers], 0)
```
Share of the customer base that is high risk. Format as *Percentage*.

**Expected value:** 28.76%

### m_HighRiskChurnedBalance
```dax
m_HighRiskChurnedBalance := CALCULATE(
    SUM(fCustomers[Balance]),
    fCustomers[RiskCategory] = "High Risk",
    fCustomers[Exited] = 1
)
```
Balance exposure of high-risk customers who actually churned — the most
actionable retention-value figure on Page 3.

**Expected value:** 118,448,449.62

### m_AverageRiskScore
```dax
m_AverageRiskScore := AVERAGE(fCustomers[CustomerRiskScore])
```
Mean heuristic risk score (0-100) across customers in the filter context.

## 5. Segment churn measures (for matrix visuals)

The measures above can be combined into a reusable pattern. For any segment
column `SegmentColumn` (e.g. `AgeGroup`, `Geography`, `BalanceSegment`),
define two measures:

```dax
m_ChurnRateBySegment :=
    VAR SegmentCustomers = CALCULATE([m_TotalCustomers], fCustomers[SegmentColumn] = SELECTEDVALUE(fCustomers[SegmentColumn]))
    VAR SegmentChurned = CALCULATE([m_ChurnedCustomers], fCustomers[SegmentColumn] = SELECTEDVALUE(fCustomers[SegmentColumn]))
    RETURN DIVIDE(SegmentChurned, SegmentCustomers, 0)
```

In practice, the report uses a **Churn Rate matrix** (rows = segments, values
= `m_ChurnRate`) instead of per-segment measures, because matrix rows set the
filter context automatically. Per-segment measures are needed only when a
segment value must be captured independently of row context (e.g. in a KPI
card that summarises the currently filtered segment).

## Measure usage summary

| Measure | Dashboard use |
|---|---|
| `m_TotalCustomers`, `m_ChurnedCustomers`, `m_RetainedCustomers`, `m_ChurnRate`, `m_RetentionRate`, `m_TotalCustomerBalance` | Page 1 - Executive Overview KPI cards |
| `m_ActiveCustomers`, `m_InactiveCustomers` | Page 1 activity distribution + Page 2 |
| `m_AverageCustomerAge`, `m_AverageCreditScore`, `m_AverageCustomerBalance` | Page 1/2 context KPIs |
| `m_ChurnedCustomerBalance`, `m_AverageBalanceChurnedCustomers` | Page 3 financial exposure KPI |
| `m_HighRiskCustomers`, `m_MediumRiskCustomers`, `m_LowRiskCustomers`, `m_HighRiskCustomerPercentage`, `m_AverageRiskScore` | Page 3 - Customer Risk Analytics KPI cards |
| `m_HighRiskChurnedBalance` | Page 3 financial exposure KPI |
