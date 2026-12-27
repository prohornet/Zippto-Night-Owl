-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT round(100.0*sum(period='night')/count(*),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4
SELECT period, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY period;
-- Q5
SELECT period, round(100.0*avg(on_time),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY period;
-- Q6
SELECT period, round((sum(net_revenue-rider_cost-packaging) - CASE period WHEN 'night' THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/count(*),2) AS cm_per_order
FROM orders WHERE since_launch GROUP BY period;
-- Q7
SELECT o.city, round((sum(o.net_revenue-o.rider_cost-o.packaging) - (SELECT sum(s.cost) FROM store_nights s WHERE s.city=o.city))/count(*),2) AS night_cm_per_order
FROM orders o WHERE o.since_launch AND o.period='night' GROUP BY o.city ORDER BY night_cm_per_order;
-- Q8
SELECT round(100.0*sum(n>=2)/count(*),2) AS night_repeat_pct FROM (SELECT customer_id,count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY customer_id);
-- Q9
SELECT period, round(100.0*sum(refund)/sum(gmv),2) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY period;
-- Q10
SELECT count(*)-count(DISTINCT order_id) AS duplicate_rows_removed FROM std;
-- Q11
SELECT count(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT e.customer_id,e.experiment_group g,count(o.order_id) n FROM experiment_assignment e
 LEFT JOIN orders o ON o.customer_id=e.customer_id AND o.since_launch AND o.period='night' GROUP BY 1,2),
a AS (SELECT g,avg(n) m,count(*) users,sum(n) night_orders FROM u GROUP BY g)
SELECT g,users,night_orders,round(m,4) AS per_user, round(100*(m/(SELECT m FROM a WHERE g='control')-1),2) AS lift_pct FROM a;
