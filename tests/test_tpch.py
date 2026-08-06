from __future__ import annotations

import pytest

from r2t_repro.tpch import QUERY_DEFINITIONS, load_query_contributions


def test_q12_uses_orders_as_primary_private_relation() -> None:
    assert QUERY_DEFINITIONS["q12_count"].primary_private_relation == "orders"
    assert "GROUP BY orders.o_orderkey" in QUERY_DEFINITIONS["q12_count"].contributions_sql


def test_unknown_query_is_rejected_before_database_access() -> None:
    with pytest.raises(ValueError, match="Unsupported query"):
        load_query_contributions(None, 0.125, "unknown")  # type: ignore[arg-type]
