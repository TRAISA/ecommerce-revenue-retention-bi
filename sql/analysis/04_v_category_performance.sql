-- Category performance. Return rate only counts lines from delivered orders, because only
-- delivered items can be returned.
CREATE VIEW analytics.v_category_performance AS
SELECT
    c.category_name                                                         AS category,
    SUM(i.net_revenue)                                                      AS revenue,
    ROUND(100.0 * SUM(i.net_revenue - i.net_cost) / NULLIF(SUM(i.net_revenue), 0), 1)
                                                                            AS gross_margin_pct,
    SUM(i.quantity) FILTER (WHERE NOT i.is_cancelled)                       AS units,
    COUNT(DISTINCT i.order_id) FILTER (WHERE NOT i.is_cancelled)            AS orders,
    ROUND(100.0 * AVG(i.is_returned::INT) FILTER (WHERE o.order_status = 'delivered'), 1)
                                                                            AS return_rate_pct
FROM marts.fact_order_items AS i
JOIN marts.fact_orders AS o USING (order_id)
JOIN marts.dim_product AS p USING (product_key)
JOIN marts.dim_product_category AS c USING (category_key)
GROUP BY c.category_name;

-- Monthly revenue by category, to show seasonality (Outdoor peaks in summer).
CREATE VIEW analytics.v_category_monthly AS
SELECT
    d.month_start,
    c.category_name   AS category,
    SUM(i.net_revenue) AS revenue
FROM marts.fact_order_items AS i
JOIN marts.dim_date AS d ON d.date_key = i.order_date_key
JOIN marts.dim_product AS p USING (product_key)
JOIN marts.dim_product_category AS c USING (category_key)
GROUP BY d.month_start, c.category_name;
