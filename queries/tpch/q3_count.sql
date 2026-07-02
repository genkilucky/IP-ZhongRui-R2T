-- TPC-H Q3-inspired count query.
-- GROUP BY and SUM revenue aggregation are removed for the lightweight R2T reproduction.
-- Primary private relation candidate: customer.

SELECT COUNT(*) AS q3_count
FROM customer
JOIN orders
  ON customer.c_custkey = orders.o_custkey
JOIN lineitem
  ON orders.o_orderkey = lineitem.l_orderkey
WHERE customer.c_mktsegment = 'BUILDING'
  AND orders.o_orderdate < DATE '1995-03-15'
  AND lineitem.l_shipdate > DATE '1995-03-15';

