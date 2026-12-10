# DAX measures

Every measure for the MapleCart Power BI report. Create them in a measure table named `_Measures`
(see `powerbi/BUILD_GUIDE.md`, step 6). Table and column names match the CSV files in
`powerbi/data/star/`.

**Business rules.** These match the SQL in `sql/`, so Power BI and the warehouse always agree.

- **Revenue** means net revenue: order lines after cancellations and returns, before freight and sales tax.
- **An order** means an order that was not cancelled.
- **A repeat customer** has 2 or more orders that were not cancelled.

## Revenue

| Measure | DAX | Format | What it means |
|---|---|---|---|
| Total Revenue | `SUM ( fact_order_items[net_revenue] )` | $#,0 | Net revenue |
| Gross Margin | `[Total Revenue] - SUM ( fact_order_items[net_cost] )` | $#,0 | Revenue minus product cost |
| Gross Margin % | `DIVIDE ( [Gross Margin], [Total Revenue] )` | 0.0% | Share of revenue kept after product cost |
| Orders | `CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[order_status] <> "cancelled" )` | #,0 | Orders that were not cancelled |
| AOV | `DIVIDE ( [Total Revenue], [Orders] )` | $#,0.00 | Average order value |
| Revenue PM | `CALCULATE ( [Total Revenue], DATEADD ( dim_date[full_date], -1, MONTH ) )` | $#,0 | Revenue in the previous month |
| Revenue MoM % | `DIVIDE ( [Total Revenue] - [Revenue PM], [Revenue PM] )` | +0.0%;-0.0% | Change on the previous month |
| Revenue PY | `CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( dim_date[full_date] ) )` | $#,0 | Revenue in the same period last year |
| Revenue YoY % | `DIVIDE ( [Total Revenue] - [Revenue PY], [Revenue PY] )` | +0.0%;-0.0% | Change on the same period last year |

## Customers and retention

| Measure | Format | What it means |
|---|---|---|
| Active Customers | #,0 | Customers with at least one order in the period |
| New Customers | #,0 | Customers whose first order falls in the period |
| Repeat Customer Rate | 0.0% | Share of the period's customers with 2 or more orders in the period |
| Repeat Customer Revenue % | 0.0% | Share of revenue that comes from those repeat customers |
| Cohort Retention % | 0.0% | Share of a cohort still buying N months after their first order |

```DAX
Active Customers =
CALCULATE (
    DISTINCTCOUNT ( fact_orders[customer_key] ),
    fact_orders[order_status] <> "cancelled"
)

New Customers =
CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[customer_order_number] = 1 )

Repeat Customer Rate =
VAR Buyers =
    CALCULATETABLE (
        VALUES ( fact_orders[customer_key] ),
        fact_orders[order_status] <> "cancelled"
    )
VAR Repeaters =
    FILTER (
        Buyers,
        CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[order_status] <> "cancelled" ) >= 2
    )
RETURN
    DIVIDE ( COUNTROWS ( Repeaters ), COUNTROWS ( Buyers ) )

Repeat Customer Revenue % =
VAR Repeaters =
    FILTER (
        VALUES ( fact_orders[customer_key] ),
        CALCULATE ( COUNTROWS ( fact_orders ), fact_orders[order_status] <> "cancelled" ) >= 2
    )
RETURN
    DIVIDE ( CALCULATE ( [Total Revenue], Repeaters ), [Total Revenue] )

-- Uses the cohort_retention table imported from powerbi/data/kpi/cohort_retention.csv.
Cohort Retention % =
DIVIDE (
    SUM ( cohort_retention[active_customers] ),
    SUM ( cohort_retention[cohort_customers] )
)
```

## Operations

| Measure | Format | What it means |
|---|---|---|
| Avg Delivery Days | 0.0 | Days from order to delivery, delivered orders only |
| Late Delivery % | 0.0% | Delivered after the estimate shown at checkout |
| Avg Review Score | 0.00 | Average of 1 to 5 star reviews |
| Return Rate % | 0.0% | Share of delivered order lines that came back |

```DAX
Avg Delivery Days =
CALCULATE ( AVERAGE ( fact_orders[delivery_days] ), fact_orders[order_status] = "delivered" )

Late Delivery % =
CALCULATE (
    DIVIDE ( COUNTROWS ( FILTER ( fact_orders, fact_orders[is_late] = TRUE () ) ), COUNTROWS ( fact_orders ) ),
    fact_orders[order_status] = "delivered"
)

Avg Review Score =
AVERAGE ( fact_orders[review_score] )

Return Rate % =
CALCULATE (
    DIVIDE (
        COUNTROWS ( FILTER ( fact_order_items, fact_order_items[is_returned] = TRUE () ) ),
        COUNTROWS ( fact_order_items )
    ),
    fact_orders[order_status] = "delivered"
)
```

## Check your numbers

With the committed data, over the whole period, the report should show the same figures as the
SQL views in `powerbi/data/kpi/`:

- Total Revenue = the sum of `revenue` in `monthly_kpis.csv`
- Repeat Customer Rate and Repeat Customer Revenue % = the `Repeat` row of `repeat_customers.csv`
- Return Rate % per category = `return_rate_pct` in `category_performance.csv`

If a figure differs, check the relationships in BUILD_GUIDE step 4 first.
