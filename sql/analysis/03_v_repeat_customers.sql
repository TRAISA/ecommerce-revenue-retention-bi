-- Repeat vs one-time customers: how many there are and what share of revenue they bring.
CREATE VIEW analytics.v_repeat_customers AS
WITH per_customer AS (
    SELECT customer_key, COUNT(*) AS orders, SUM(net_revenue) AS revenue
    FROM marts.fact_orders
    WHERE order_status <> 'cancelled'
    GROUP BY customer_key
)
SELECT
    CASE WHEN orders >= 2 THEN 'Repeat' ELSE 'One-time' END       AS customer_type,
    COUNT(*)                                                      AS customers,
    SUM(orders)                                                   AS orders,
    SUM(revenue)                                                  AS revenue,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)            AS pct_of_customers,
    ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 1)    AS pct_of_revenue,
    ROUND(SUM(revenue) / COUNT(*), 2)                             AS revenue_per_customer
FROM per_customer
GROUP BY 1;
