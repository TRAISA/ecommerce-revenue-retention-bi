-- Delivery performance by province, and how lateness affects review scores.
CREATE VIEW analytics.v_delivery_by_province AS
SELECT
    c.province,
    COUNT(*)                                          AS delivered_orders,
    ROUND(AVG(f.delivery_days), 1)                    AS avg_delivery_days,
    ROUND(100.0 * AVG(f.is_late::INT), 1)             AS late_pct,
    ROUND(AVG(f.review_score), 2)                     AS avg_review_score,
    SUM(f.net_revenue)                                AS revenue
FROM marts.fact_orders AS f
JOIN marts.dim_customer AS c USING (customer_key)
WHERE f.order_status = 'delivered'
GROUP BY c.province;

CREATE VIEW analytics.v_review_by_delivery AS
SELECT
    CASE WHEN f.is_late THEN 'Late' ELSE 'On time' END   AS delivery_status,
    COUNT(*)                                             AS delivered_orders,
    COUNT(f.review_score)                                AS reviews,
    ROUND(100.0 * COUNT(f.review_score) / COUNT(*), 1)   AS review_rate_pct,
    ROUND(AVG(f.review_score), 2)                        AS avg_review_score,
    ROUND(100.0 * AVG((f.review_score <= 2)::INT), 1)    AS pct_reviews_1_or_2_stars
FROM marts.fact_orders AS f
WHERE f.order_status = 'delivered'
GROUP BY 1;
