from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from tempfile import gettempdir
from time import perf_counter

import duckdb
import numpy as np


@dataclass(frozen=True)
class QueryDefinition:
    primary_private_relation: str
    contributions_sql: str
    count_sql: str


Q3_CONTRIBUTIONS_SQL = """
SELECT
    customer.c_custkey AS private_id,
    COUNT(*)::BIGINT AS contribution
FROM customer
JOIN orders
  ON customer.c_custkey = orders.o_custkey
JOIN lineitem
  ON orders.o_orderkey = lineitem.l_orderkey
WHERE customer.c_mktsegment = 'BUILDING'
  AND orders.o_orderdate < DATE '1995-03-15'
  AND lineitem.l_shipdate > DATE '1995-03-15'
GROUP BY customer.c_custkey
ORDER BY customer.c_custkey
"""

Q3_COUNT_SQL = """
SELECT COUNT(*)::BIGINT
FROM customer
JOIN orders
  ON customer.c_custkey = orders.o_custkey
JOIN lineitem
  ON orders.o_orderkey = lineitem.l_orderkey
WHERE customer.c_mktsegment = 'BUILDING'
  AND orders.o_orderdate < DATE '1995-03-15'
  AND lineitem.l_shipdate > DATE '1995-03-15'
"""

Q12_CONTRIBUTIONS_SQL = """
SELECT
    orders.o_orderkey AS private_id,
    COUNT(*)::BIGINT AS contribution
FROM orders
JOIN lineitem
  ON orders.o_orderkey = lineitem.l_orderkey
WHERE lineitem.l_shipmode IN ('MAIL', 'SHIP')
  AND lineitem.l_commitdate < lineitem.l_receiptdate
  AND lineitem.l_shipdate < lineitem.l_commitdate
  AND lineitem.l_receiptdate >= DATE '1994-01-01'
  AND lineitem.l_receiptdate < DATE '1995-01-01'
GROUP BY orders.o_orderkey
ORDER BY orders.o_orderkey
"""

Q12_COUNT_SQL = """
SELECT COUNT(*)::BIGINT
FROM orders
JOIN lineitem
  ON orders.o_orderkey = lineitem.l_orderkey
WHERE lineitem.l_shipmode IN ('MAIL', 'SHIP')
  AND lineitem.l_commitdate < lineitem.l_receiptdate
  AND lineitem.l_shipdate < lineitem.l_commitdate
  AND lineitem.l_receiptdate >= DATE '1994-01-01'
  AND lineitem.l_receiptdate < DATE '1995-01-01'
"""

Q12_CUSTOMER_FROM = """
FROM lineitem l
JOIN orders o ON l.l_orderkey = o.o_orderkey
JOIN customer c ON o.o_custkey = c.c_custkey
"""

QUERY_DEFINITIONS = {
    "q12_paper_orders": QueryDefinition(
        primary_private_relation="orders",
        contributions_sql="""
            SELECT o.o_orderkey, COUNT(*)
            FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey
            GROUP BY o.o_orderkey ORDER BY o.o_orderkey
        """,
        count_sql="""
            SELECT COUNT(*)
            FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey
        """,
    ),
    "q12_customer_reconstructed": QueryDefinition(
        primary_private_relation="customer",
        contributions_sql=(
            "SELECT c.c_custkey, COUNT(*) " + Q12_CUSTOMER_FROM
            + " GROUP BY c.c_custkey ORDER BY c.c_custkey"
        ),
        count_sql="SELECT COUNT(*) " + Q12_CUSTOMER_FROM,
    ),
    "q3_count": QueryDefinition(
        primary_private_relation="customer",
        contributions_sql=Q3_CONTRIBUTIONS_SQL,
        count_sql=Q3_COUNT_SQL,
    ),
    "q12_count": QueryDefinition(
        primary_private_relation="orders",
        contributions_sql=Q12_CONTRIBUTIONS_SQL,
        count_sql=Q12_COUNT_SQL,
    ),
}


@dataclass(frozen=True)
class TpchLoadResult:
    contributions: np.ndarray
    true_answer: int
    primary_private_relation: str
    generated: bool
    generation_seconds: float
    query_seconds: float
    customer_rows: int
    orders_rows: int
    lineitem_rows: int


def _extension_directory() -> Path:
    path = Path(gettempdir()) / "r2t_duckdb_extensions"
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_query_contributions(
    database: Path, scale_factor: float, query_name: str
) -> TpchLoadResult:
    try:
        query = QUERY_DEFINITIONS[query_name]
    except KeyError as error:
        supported = ", ".join(sorted(QUERY_DEFINITIONS))
        raise ValueError(
            f"Unsupported query {query_name!r}; supported queries: {supported}"
        ) from error

    database.parent.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect(str(database))
    connection.execute("SET extension_directory = ?", [str(_extension_directory())])

    generated = not _has_tpch_tables(connection)
    generation_seconds = 0.0
    if generated:
        started = perf_counter()
        connection.execute("INSTALL tpch")
        connection.execute("LOAD tpch")
        connection.execute("CALL dbgen(sf = ?)", [scale_factor])
        generation_seconds = perf_counter() - started

    counts = {
        table: int(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
        for table in ("customer", "orders", "lineitem")
    }

    started = perf_counter()
    rows = connection.execute(query.contributions_sql).fetchall()
    true_answer = int(connection.execute(query.count_sql).fetchone()[0])
    query_seconds = perf_counter() - started
    connection.close()

    contributions = np.asarray([row[1] for row in rows], dtype=np.int64)
    contribution_sum = int(contributions.sum())
    if contribution_sum != true_answer:
        raise RuntimeError(
            f"{query_name} contribution extraction mismatch: "
            f"sum={contribution_sum}, direct_count={true_answer}"
        )

    return TpchLoadResult(
        contributions=contributions,
        true_answer=true_answer,
        primary_private_relation=query.primary_private_relation,
        generated=generated,
        generation_seconds=generation_seconds,
        query_seconds=query_seconds,
        customer_rows=counts["customer"],
        orders_rows=counts["orders"],
        lineitem_rows=counts["lineitem"],
    )


def save_contribution_cache(path: Path, contributions: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, contributions.astype(np.int64, copy=False), allow_pickle=False)


def load_contribution_cache(path: Path) -> np.ndarray:
    return np.load(path, allow_pickle=False)


def _has_tpch_tables(connection: duckdb.DuckDBPyConnection) -> bool:
    found = connection.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.tables
        WHERE table_schema = 'main'
          AND table_name IN ('customer', 'orders', 'lineitem')
        """
    ).fetchone()[0]
    return found == 3
