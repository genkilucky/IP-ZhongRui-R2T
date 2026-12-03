-- Customer-private full lineitem count, reconstructed from the Shifted
-- Inverse Q12 description. This is not verified as the SIGMOD 2022 SQL.
WITH matched AS (
    SELECT c.c_custkey
    FROM lineitem l
    JOIN orders o ON l.l_orderkey = o.o_orderkey
    JOIN customer c ON o.o_custkey = c.c_custkey
), contributions AS (
    SELECT c_custkey, count(*) AS contribution
    FROM matched
    GROUP BY c_custkey
)
SELECT (SELECT count(*) FROM lineitem) AS lineitem_rows,
       (SELECT count(*) FROM matched) AS direct_count,
       sum(contribution) AS contribution_sum,
       count(*) AS contributing_customers,
       max(contribution) AS max_contribution
FROM contributions;
