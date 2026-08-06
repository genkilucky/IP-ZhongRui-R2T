from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

import duckdb
import numpy as np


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


@dataclass(frozen=True)
class TpchLoadResult:
    contributions: np.ndarray
    true_answer: int
    generated: bool
    generation_seconds: float
    query_seconds: float
    customer_rows: int
    orders_rows: int
    lineitem_rows: int


def _extension_directory() -> Path:
    path = Path("/private/tmp/r2t_duckdb_extensions")
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_q3_contributions(database: Path, scale_factor: float) -> TpchLoadResult:
    database.parent.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect(str(database))
    connection.execute(f"SET extension_directory='{_extension_directory()}'")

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
    rows = connection.execute(Q3_CONTRIBUTIONS_SQL).fetchall()
    true_answer = int(connection.execute(Q3_COUNT_SQL).fetchone()[0])
    query_seconds = perf_counter() - started
    connection.close()

    contributions = np.asarray([row[1] for row in rows], dtype=np.int64)
    contribution_sum = int(contributions.sum())
    if contribution_sum != true_answer:
        raise RuntimeError(
            "Q3 contribution extraction mismatch: "
            f"sum={contribution_sum}, direct_count={true_answer}"
        )

    return TpchLoadResult(
        contributions=contributions,
        true_answer=true_answer,
        generated=generated,
        generation_seconds=generation_seconds,
        query_seconds=query_seconds,
        customer_rows=counts["customer"],
        orders_rows=counts["orders"],
        lineitem_rows=counts["lineitem"],
    )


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
