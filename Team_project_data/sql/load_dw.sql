INSERT INTO star_schema.dim_product (product_id, title, category, brand, price)
SELECT s.product_id, s.title, s.category, s.brand, s.price
FROM staging.products s
WHERE NOT EXISTS (SELECT 1 FROM star_schema.dim_product d WHERE d.product_id = s.product_id);

INSERT INTO star_schema.dim_customer (customer_id, first_name, last_name, email, phone, city, country, signup_date, valid_from, valid_to, is_current)
SELECT s.customer_id, s.first_name, s.last_name, s.email, s.phone, s.city, s.country, s.signup_date, CAST('1900-01-01' AS date), NULL, 1
FROM staging.customers s
WHERE NOT EXISTS (SELECT 1 FROM star_schema.dim_customer d WHERE d.customer_id = s.customer_id);

UPDATE d
SET d.valid_to = u.updated_at, d.is_current = 0
FROM star_schema.dim_customer d
JOIN staging.customer_updates u ON u.customer_id = d.customer_id
WHERE d.is_current = 1 AND d.city <> u.city;

INSERT INTO star_schema.dim_customer (customer_id, first_name, last_name, email, phone, city, country, signup_date, valid_from, valid_to, is_current)
SELECT u.customer_id, u.first_name, u.last_name, u.email, u.phone, u.city, u.country, u.signup_date, u.updated_at, NULL, 1
FROM staging.customer_updates u
JOIN star_schema.dim_customer d ON d.customer_id = u.customer_id AND d.is_current = 0 AND d.valid_to = u.updated_at
WHERE NOT EXISTS (SELECT 1 FROM star_schema.dim_customer n WHERE n.customer_id = u.customer_id AND n.is_current = 1);

INSERT INTO star_schema.Fact_table (order_id, order_line, date_key, customer_key, product_key, quantity, unit_price, discount, total_amount, order_status, payment_method)
SELECT i.order_id, i.order_line,
       CONVERT(int, CONVERT(char(8), o.order_date, 112)),
       c.customer_key, p.product_key,
       i.quantity, i.unit_price, i.discount, i.total_amount, o.status, o.payment_method
FROM staging.Order_items i
JOIN staging.Orders o ON o.order_id = i.order_id
JOIN star_schema.dim_product p ON p.product_id = i.product_id
JOIN star_schema.dim_customer c ON c.customer_id = o.customer_id
     AND o.order_date >= c.valid_from
     AND (c.valid_to IS NULL OR o.order_date < c.valid_to)
WHERE NOT EXISTS (SELECT 1 FROM star_schema.Fact_table f WHERE f.order_id = i.order_id AND f.order_line = i.order_line);
