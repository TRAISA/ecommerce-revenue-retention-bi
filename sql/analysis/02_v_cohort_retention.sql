-- Cohort retention matrix: of the customers who first bought in a month (the cohort), what share
-- bought again N months later? Month 0 is always 100%.
CREATE VIEW analytics.v_cohort_retention AS
WITH activity AS (
    -- Each month in which a customer placed at least one order that was not cancelled.
    SELECT DISTINCT
        c.customer_key,
        c.cohort_month,
        DATE_TRUNC('month', f.order_purchase_ts)::DATE AS active_month
    FROM marts.fact_orders AS f
    JOIN marts.dim_customer AS c USING (customer_key)
    WHERE f.order_status <> 'cancelled'
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS cohort_customers
    FROM marts.dim_customer
    WHERE cohort_month IS NOT NULL
    GROUP BY cohort_month
)
SELECT
    a.cohort_month,
    ((EXTRACT(YEAR FROM a.active_month) - EXTRACT(YEAR FROM a.cohort_month)) * 12
        + EXTRACT(MONTH FROM a.active_month) - EXTRACT(MONTH FROM a.cohort_month))::INT
                                                         AS months_since_first,
    s.cohort_customers,
    COUNT(*)                                             AS active_customers,
    ROUND(100.0 * COUNT(*) / s.cohort_customers, 1)      AS retention_pct
FROM activity AS a
JOIN cohort_size AS s USING (cohort_month)
GROUP BY a.cohort_month, months_since_first, s.cohort_customers;
