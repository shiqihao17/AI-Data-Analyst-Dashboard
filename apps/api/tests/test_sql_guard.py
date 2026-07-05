import pytest

from app.services.sql_guard import UnsafeSQLError, validate_and_limit_sql


def test_allows_select_and_adds_limit() -> None:
    guarded = validate_and_limit_sql("SELECT product, revenue FROM dataset_abc", "dataset_abc")

    assert "LIMIT 500" in guarded.sql


def test_caps_existing_limit() -> None:
    guarded = validate_and_limit_sql("SELECT * FROM dataset_abc LIMIT 900", "dataset_abc")

    assert "LIMIT 500" in guarded.sql


def test_rejects_destructive_keywords() -> None:
    with pytest.raises(UnsafeSQLError):
        validate_and_limit_sql("DROP TABLE dataset_abc", "dataset_abc")


def test_rejects_other_tables() -> None:
    with pytest.raises(UnsafeSQLError):
        validate_and_limit_sql("SELECT * FROM users", "dataset_abc")


def test_rejects_malformed_sql() -> None:
    with pytest.raises(UnsafeSQLError):
        validate_and_limit_sql("SELECT FROM", "dataset_abc")


def test_allows_cte_referencing_dataset() -> None:
    guarded = validate_and_limit_sql(
        "WITH totals AS (SELECT product, SUM(revenue) AS revenue FROM dataset_abc GROUP BY product) SELECT * FROM totals",
        "dataset_abc",
    )

    assert "WITH totals" in guarded.sql
    assert "LIMIT 500" in guarded.sql
