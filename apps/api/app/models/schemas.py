from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


AnalysisIntent = Literal[
    "summary",
    "trend",
    "comparison",
    "distribution",
    "correlation",
    "anomaly",
    "custom",
]
ChartType = Literal["bar", "line", "pie", "scatter", "table", "none"]


class ChartSpec(BaseModel):
    type: ChartType
    title: str
    x: Optional[str] = None
    y: Optional[str] = None
    color: Optional[str] = None


class AnalysisPlan(BaseModel):
    intent: AnalysisIntent
    question: str
    sql: str
    chart: ChartSpec
    explanation: str
    assumptions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ColumnProfile(BaseModel):
    name: str
    dtype: str
    missing_count: int
    unique_count: int
    sample_values: list[Any]


class DatasetProfile(BaseModel):
    dataset_id: str
    table_name: str
    filename: str
    row_count: int
    columns: list[ColumnProfile]
    preview_rows: list[dict[str, Any]]


class UploadResponse(BaseModel):
    dataset: DatasetProfile


class QueryRequest(BaseModel):
    dataset_id: str
    question: str = Field(min_length=1, max_length=1000)


class QueryResponse(BaseModel):
    dataset_id: str
    question: str
    generated_sql: str
    rows: list[dict[str, Any]]
    columns: list[str]
    chart: ChartSpec
    explanation: str
    assumptions: list[str]
    warnings: list[str]
    execution_time_ms: float
