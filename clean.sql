-- Inputs: raw_orders, stores, experiment_assignment (loaded as tables by build.py)
-- 1. One timezone first: legacy_pos is UTC (ends in Z), app is IST. Then fix city spellings.
CREATE TABLE std AS
SELECT order_id, customer_id, store_id, rider_id,
 CASE lower(trim(city)) WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
   WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai' WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
   WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
 CASE WHEN created_at LIKE '%Z' THEN datetime(replace(replace(created_at,'T',' '),'Z',''),'+330 minutes')
      ELSE datetime(created_at) END AS ist,
 status, gmv, discount, delivery_fee, promised_minutes, delivered_minutes, is_test
FROM raw_orders;
-- 2. Keep one row per order_id, then remove test orders (refunds have their own id ending -R).
CREATE TABLE dedup AS SELECT * FROM (
 SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY ist) AS rn FROM std) WHERE rn=1 AND upper(is_test)<>'TRUE';
CREATE INDEX i1 ON dedup(order_id);
-- 3. Delivered orders, with the refund attached to its original order.
CREATE TABLE orders AS
SELECT o.order_id,o.customer_id,o.store_id,o.city,o.ist,date(o.ist) AS d,
 CAST(strftime('%H',o.ist) AS INT) AS hr,
 CASE WHEN CAST(strftime('%H',o.ist) AS INT)<4 THEN 'night' ELSE 'day' END AS period,
 o.ist>='2026-09-28 00:00:00' AS since_launch,
 o.gmv,o.discount,o.delivery_fee,
 COALESCE(-r.gmv,0) AS refund,
 (o.delivered_minutes<=o.promised_minutes) AS on_time,
 0.22*(o.gmv-o.discount)+o.delivery_fee AS net_revenue,
 c.rider_cost_per_order AS rider_cost, 7.0 AS packaging
FROM dedup o
JOIN rider_cost c ON c.hour=CAST(strftime('%H',o.ist) AS INT)
LEFT JOIN dedup r ON r.order_id=o.order_id||'-R' AND r.status='REFUNDED'
WHERE o.status='DELIVERED';
CREATE INDEX i2 ON orders(customer_id);
-- 4. Every night-enabled store x every night since launch, including nights with no orders.
CREATE TABLE store_nights AS
WITH RECURSIVE n(d) AS (SELECT '2026-09-28' UNION ALL SELECT date(d,'+1 day') FROM n WHERE d<(SELECT max(d) FROM orders))
SELECT s.store_id,s.city,n.d,2300.0 AS cost,
 (SELECT 0) AS orders FROM stores s CROSS JOIN n WHERE upper(s.night_enabled)='TRUE';
UPDATE store_nights SET orders=x.c FROM (SELECT store_id,d,count(*) c FROM orders WHERE period='night' GROUP BY 1,2) x
 WHERE x.store_id=store_nights.store_id AND x.d=store_nights.d;
