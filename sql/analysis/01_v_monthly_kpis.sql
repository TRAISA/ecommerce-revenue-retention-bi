-- Monthly headline KPIs for the Executive Overview page.
-- revenue = net revenue (after cancellations and returns, before freight and tax)
-- AOV     = revenue / orders that were not cancelled
CREATE VIEW analytics.v_monthly_kpis AS
WITH monthly AS (
    SELECT
        d.month_start,
        SUM(f.net_revenue)                                                   AS revenue,
        SUM(f.net_revenue - f.net_cost)                                      AS gross_margin,
        COUNT(*) FILTER (WHERE f.order_status <> 'cancelled')                AS orders,
        COUNT(DISTINCT f.customer_key) FILTER (WHERE f.order_status <> 'cancelled')
                                                                             AS active_customers,
        COUNT(*) FILTER (WHERE f.customer_order_number = 1)                  AS new_customers,
        COUNT(*) FILTER (WHERE f.customer_order_number > 1)                  AS repeat_orders
    FROM marts.fact_orders AS f
    JOIN marts.dim_date AS d ON d.date_key = f.order_date_key
    GROUP BY d.month_start
)
SELECT
    month_start,
    revenue,
    gross_margin,
    ROUND(100.0 * gross_margin / NULLIF(revenue, 0), 1)                      AS gross_margin_pct,
    orders,
    ROUND(revenue / NULLIF(orders, 0), 2)                                    AS aov,
    active_customers,
    new_customers,
    ROUND(100.0 * repeat_orders / NULLIF(orders, 0), 1)                      AS repeat_order_pct,
    ROUND(100.0 * (revenue / NULLIF(LAG(revenue) OVER w, 0) - 1), 1)         AS revenue_mom_pct,
    ROUND(100.0 * (revenue / NULLIF(LAG(revenue, 12) OVER w, 0) - 1), 1)     AS revenue_yoy_pct
FROM monthly
WINDOW w AS (ORDER BY month_start);
