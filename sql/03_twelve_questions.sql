-- 03_twelve_questions.sql   (each query is separated by "-- Qn")
-- Q1
SELECT count(*) AS delivered_orders FROM delivered;
-- Q2
SELECT city, round(sum(gmv) - sum(refund_amt),2) AS net_gmv,
       RANK() OVER (ORDER BY sum(gmv)-sum(refund_amt) DESC) AS rnk
FROM delivered WHERE since_launch=1 GROUP BY city ORDER BY rnk;
-- Q3
SELECT round(100.0*sum(day_night='night')/count(*),2) AS night_share_pct FROM delivered WHERE since_launch=1;
-- Q4
SELECT day_night, round(avg(gmv),2) AS aov FROM delivered WHERE since_launch=1 GROUP BY day_night;
-- Q5
SELECT day_night, round(100.0*avg(delivered_minutes <= promised_minutes),2) AS on_time_pct
FROM delivered WHERE since_launch=1 GROUP BY day_night;
-- Q6
SELECT day_night, round(avg(net_revenue - rider_cost - packaging_cost - store_cost_alloc_overall),2) AS cm_per_order
FROM order_margin WHERE since_launch=1 GROUP BY day_night;
-- Q7
SELECT city, round(avg(net_revenue - rider_cost - packaging_cost - store_cost_alloc_city),2) AS cm_per_night_order
FROM order_margin WHERE since_launch=1 AND day_night='night' GROUP BY city ORDER BY cm_per_night_order ASC;
-- Q8
SELECT round(100.0*sum(n>=2)/count(*),2) AS night_repeat_pct, count(*) AS night_customers FROM
 (SELECT customer_id, count(*) n FROM delivered WHERE since_launch=1 AND day_night='night' GROUP BY customer_id);
-- Q9
SELECT day_night, round(100.0*sum(refund_amt)/sum(gmv),2) AS refund_rate_pct FROM delivered WHERE since_launch=1 GROUP BY day_night;
-- Q10
SELECT (SELECT count(*) FROM orders_std) - (SELECT count(*) FROM orders_dedup) AS duplicate_rows_removed;
-- Q11
SELECT count(*) AS utc_rows FROM orders_raw WHERE created_at LIKE '%Z';
-- Q12
SELECT e.experiment_group, count(DISTINCT e.customer_id) AS users, count(d.order_id) AS night_orders,
       round(1.0*count(d.order_id)/count(DISTINCT e.customer_id),4) AS night_orders_per_user
FROM experiment e LEFT JOIN delivered d ON d.customer_id=e.customer_id AND d.since_launch=1 AND d.day_night='night'
GROUP BY e.experiment_group;
