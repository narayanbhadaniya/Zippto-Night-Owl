-- 01_load_and_clean.sql  (SQLite)  raw tables are loaded by run_analysis.py from data/*.csv
-- Step 1: standardise timestamp to IST and city spelling
DROP TABLE IF EXISTS orders_std;
CREATE TABLE orders_std AS
SELECT o.*,
  CASE WHEN created_at LIKE '%Z'                       -- legacy_pos rows are stamped in UTC
       THEN datetime(replace(replace(created_at,'T',' '),'Z',''), '+330 minutes')
       ELSE created_at END                                  AS ts_ist,
  CASE lower(trim(city))
       WHEN 'bombay' THEN 'Mumbai'   WHEN 'mumbai' THEN 'Mumbai'
       WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
       WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
       WHEN 'hyd' THEN 'Hyderabad'  WHEN 'hyderabad' THEN 'Hyderabad' END AS city_clean
FROM orders_raw o;

-- Step 2: de-duplicate on order_id (same order logged twice, often once by app in IST and once by legacy_pos in UTC)
DROP TABLE IF EXISTS orders_dedup;
CREATE TABLE orders_dedup AS
SELECT * FROM (
  SELECT s.*, ROW_NUMBER() OVER (PARTITION BY order_id
                ORDER BY CASE source_system WHEN 'app' THEN 0 ELSE 1 END) AS rn
  FROM orders_std s) WHERE rn = 1;

-- Step 3: drop test orders, add derived fields
DROP TABLE IF EXISTS orders_clean;
CREATE TABLE orders_clean AS
SELECT d.order_id, d.customer_id, d.store_id, d.rider_id, d.city_clean AS city, d.ts_ist,
       d.source_system, d.status, d.gmv, d.discount, d.delivery_fee, d.promo_code,
       d.promised_minutes, d.delivered_minutes,
       CAST(strftime('%H', d.ts_ist) AS INT)                        AS hour_ist,
       CASE WHEN CAST(strftime('%H', d.ts_ist) AS INT) < 4 THEN 'night' ELSE 'day' END AS day_night,
       CASE WHEN d.ts_ist >= '2026-09-28 00:00:00' THEN 1 ELSE 0 END AS since_launch,
       date(d.ts_ist)                                               AS order_date,
       CAST((julianday(date(d.ts_ist)) - julianday('2026-08-03'))/7 AS INT) + 1 AS week_no,
       CASE WHEN d.status='REFUNDED' THEN substr(d.order_id,1,length(d.order_id)-2) END AS parent_order_id
FROM orders_dedup d
WHERE d.is_test = 'False' AND d.customer_id NOT LIKE 'C_TEST%';

-- Delivered orders with refunds attached (refunds are separate negative rows linked by order_id)
DROP TABLE IF EXISTS delivered;
CREATE TABLE delivered AS
SELECT o.*, COALESCE(-r.gmv, 0) AS refund_amt,
       CASE WHEN o.hour_ist BETWEEN 0 AND 3 THEN '00-04 night'
            WHEN o.hour_ist BETWEEN 4 AND 5 THEN '04-06 early'
            WHEN o.hour_ist BETWEEN 6 AND 11 THEN '06-12 morning'
            WHEN o.hour_ist BETWEEN 12 AND 17 THEN '12-18 afternoon'
            WHEN o.hour_ist BETWEEN 18 AND 21 THEN '18-22 evening'
            ELSE '22-24 late' END AS hour_band
FROM orders_clean o
LEFT JOIN orders_clean r ON r.parent_order_id = o.order_id AND r.status='REFUNDED'
WHERE o.status = 'DELIVERED';
