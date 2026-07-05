from pathlib import Path
from time import perf_counter
from typing import Any

import duckdb
import pandas as pd

from app.services.profiling import dataframe_to_rows
from app.services.sql_guard import validate_and_limit_sql


class DuckDBService:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> duckdb.DuckDBPyConnection:
        return duckdb.connect(str(self.database_path))

    def create_table_from_frame(self, table_name: str, frame: pd.DataFrame) -> None:
        with self._connect() as connection:
            connection.register("uploaded_frame", frame)
            connection.execute(f'CREATE OR REPLACE TABLE "{table_name}" AS SELECT * FROM uploaded_frame')
            connection.unregister("uploaded_frame")

    def execute_guarded_query(self, sql: str, table_name: str) -> tuple[str, list[dict[str, Any]], list[str], float]:
        guarded = validate_and_limit_sql(sql, allowed_table=table_name)
        start = perf_counter()
        with self._connect() as connection:
            result_frame = connection.execute(guarded.sql).fetch_df()
        elapsed_ms = (perf_counter() - start) * 1000
        return guarded.sql, dataframe_to_rows(result_frame), [str(column) for column in result_frame.columns], elapsed_ms
