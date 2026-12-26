-- 02_unit_economics.sql
-- Net revenue = 22% x (GMV - discount) + delivery fee          (cost_sheet.json)
-- Contribution margin = net revenue - rider cost (by IST hour) - packaging Rs 7 - night store cost
-- Night store cost = Rs 2,300 for EVERY night-enabled store x EVERY night since launch
--   (including store-nights with zero orders), spread over the night orders. City version spreads each city's cost over that city's night orders.
DROP TABLE IF EXISTS store_nights;
CREATE TABLE store_nights AS
WITH RECURSIVE nights(d) AS (SELECT '2026-09-28' UNION ALL SELECT date(d,'+1 day') FROM nights WHERE d < (SELECT max(order_date) FROM delivered)),
cnt AS (SELECT store_id, order_date, count(*) n FROM delivered WHERE day_night='night' AND since_launch=1 GROUP BY 1,2)
SELECT s.store_id, s.city, n.d AS night_date, 2300.0 AS store_cost, COALESCE(c.n,0) AS night_orders
FROM stores s CROSS JOIN nights n LEFT JOIN cnt c ON c.store_id=s.store_id AND c.order_date=n.d
WHERE s.night_enabled='True';

DROP TABLE IF EXISTS order_margin;
CREATE TABLE order_margin AS
WITH tot AS (SELECT sum(store_cost) cost, sum(night_orders) n FROM store_nights),
     cty AS (SELECT city, sum(store_cost) cost, sum(night_orders) n FROM store_nights GROUP BY city)
SELECT d.*,
       0.22*(d.gmv - d.discount) + d.delivery_fee AS net_revenue,
       rc.rider_cost_per_order AS rider_cost,
       7.0 AS packaging_cost,
       CASE WHEN d.day_night='night' AND d.since_launch=1 THEN tot.cost/tot.n ELSE 0 END AS store_cost_alloc_overall,
       CASE WHEN d.day_night='night' AND d.since_launch=1 THEN cty.cost/cty.n ELSE 0 END AS store_cost_alloc_city
FROM delivered d JOIN cost_rider rc ON rc.hour = d.hour_ist
CROSS JOIN tot LEFT JOIN cty ON cty.city=d.city;
