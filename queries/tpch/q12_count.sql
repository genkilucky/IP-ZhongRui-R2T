-- TPC-H Q12-inspired count query.
-- GROUP BY and conditional SUM aggregations are removed for the lightweight R2T reproduction.
-- Primary private relation candidate: orders.

SELECT COUNT(*) AS q12_count
FROM orders
JOIN lineitem
  ON orders.o_orderkey = lineitem.l_orderkey
WHERE lineitem.l_shipmode IN ('MAIL', 'SHIP')
  AND lineitem.l_commitdate < lineitem.l_receiptdate
  AND lineitem.l_shipdate < lineitem.l_commitdate
  AND lineitem.l_receiptdate >= DATE '1994-01-01'
  AND lineitem.l_receiptdate < DATE '1995-01-01';

