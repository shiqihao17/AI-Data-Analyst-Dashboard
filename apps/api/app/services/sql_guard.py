from dataclasses import dataclass
import re

import sqlglot
from sqlglot import exp


FORBIDDEN_KEYWORDS = {
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "CREATE",
    "COPY",
    "ATTACH",
    "INSTALL",
    "LOAD",
    "PRAGMA",
    "EXPORT",
    "IMPORT",
}


class UnsafeSQLError(ValueError):
    pass


@dataclass(frozen=True)
class GuardedSQL:
    sql: str


def _ensure_single_statement(sql: str) -> None:
    try:
        parsed = sqlglot.parse(sql, read="duckdb")
    except sqlglot.errors.ParseError as exc:
        raise UnsafeSQLError("SQL could not be parsed.") from exc
    if len(parsed) != 1:
        raise UnsafeSQLError("Only a single SQL statement is allowed.")


def _ensure_no_forbidden_keywords(sql: str) -> None:
    tokens = {token.upper() for token in re.findall(r"\b[A-Za-z_]+\b", sql)}
    blocked = sorted(tokens.intersection(FORBIDDEN_KEYWORDS))
    if blocked:
        raise UnsafeSQLError(f"Forbidden SQL keyword: {blocked[0]}.")


def _cte_names(tree: exp.Expression) -> set[str]:
    return {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE)}


def validate_and_limit_sql(sql: str, allowed_table: str, limit: int = 500) -> GuardedSQL:
    raw_sql = sql.strip()
    if not raw_sql:
        raise UnsafeSQLError("SQL cannot be empty.")

    _ensure_no_forbidden_keywords(raw_sql)
    _ensure_single_statement(raw_sql)

    try:
        tree = sqlglot.parse_one(raw_sql, read="duckdb")
    except sqlglot.errors.ParseError as exc:
        raise UnsafeSQLError("SQL could not be parsed.") from exc

    if not isinstance(tree, (exp.Select, exp.Union)):
        raise UnsafeSQLError("Only SELECT or WITH SELECT queries are allowed.")

    allowed_names = {allowed_table.lower(), *_cte_names(tree)}
    for table in tree.find_all(exp.Table):
        table_name = table.name.lower()
        if table_name not in allowed_names:
            raise UnsafeSQLError("Queries may only reference the uploaded dataset table.")
        if table.db or table.catalog:
            raise UnsafeSQLError("Qualified table references are not allowed.")

    existing_limit = tree.args.get("limit")
    if existing_limit is None:
        tree.set("limit", exp.Limit(expression=exp.Literal.number(limit)))
    else:
        expression = existing_limit.expression
        if isinstance(expression, exp.Literal) and expression.is_number:
            requested = int(expression.this)
            if requested > limit:
                existing_limit.set("expression", exp.Literal.number(limit))
        else:
            existing_limit.set("expression", exp.Literal.number(limit))

    return GuardedSQL(sql=tree.sql(dialect="duckdb"))
