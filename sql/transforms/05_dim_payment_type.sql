-- dim_payment_type: readable names for the payment methods in the gateway export.
CREATE TABLE marts.dim_payment_type AS
SELECT
    ROW_NUMBER() OVER (ORDER BY payment_type)::INT AS payment_type_key,
    payment_type,
    INITCAP(REPLACE(payment_type, '_', ' '))      AS payment_type_name
FROM (SELECT DISTINCT payment_type FROM staging.payments) AS types;

ALTER TABLE marts.dim_payment_type ADD PRIMARY KEY (payment_type_key);
