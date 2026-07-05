from __future__ import annotations

from typing import Any, Optional

import pandas as pd

from app.models.schemas import ColumnProfile, DatasetProfile


def _json_safe(value: Any) -> Any:
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        try:
            return value.item()
        except ValueError:
            return str(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def dataframe_to_rows(frame: pd.DataFrame, limit: Optional[int] = None) -> list[dict[str, Any]]:
    sliced = frame.head(limit) if limit else frame
    return [
        {str(key): _json_safe(value) for key, value in row.items()}
        for row in sliced.to_dict(orient="records")
    ]


def profile_dataframe(
    *,
    dataset_id: str,
    table_name: str,
    filename: str,
    frame: pd.DataFrame,
) -> DatasetProfile:
    columns: list[ColumnProfile] = []
    for column_name in frame.columns:
        series = frame[column_name]
        samples = [_json_safe(value) for value in series.dropna().head(5).tolist()]
        columns.append(
            ColumnProfile(
                name=str(column_name),
                dtype=str(series.dtype),
                missing_count=int(series.isna().sum()),
                unique_count=int(series.nunique(dropna=True)),
                sample_values=samples,
            )
        )

    return DatasetProfile(
        dataset_id=dataset_id,
        table_name=table_name,
        filename=filename,
        row_count=int(len(frame)),
        columns=columns,
        preview_rows=dataframe_to_rows(frame, limit=100),
    )
