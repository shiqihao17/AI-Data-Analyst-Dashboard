from __future__ import annotations

import json
from typing import Optional, Protocol

from app.models.schemas import AnalysisPlan, ChartSpec, DatasetProfile


class LLMService(Protocol):
    async def create_plan(self, question: str, profile: DatasetProfile) -> AnalysisPlan:
        ...


def _has_column(profile: DatasetProfile, *candidates: str) -> Optional[str]:
    available = {column.name.lower(): column.name for column in profile.columns}
    for candidate in candidates:
        if candidate.lower() in available:
            return available[candidate.lower()]
    return None


class MockLLMService:
    async def create_plan(self, question: str, profile: DatasetProfile) -> AnalysisPlan:
        lowered = question.lower()
        table = profile.table_name
        product = _has_column(profile, "product", "product_name", "sku")
        revenue = _has_column(profile, "revenue", "sales", "total", "amount")
        region = _has_column(profile, "region", "market")
        order_date = _has_column(profile, "order_date", "date", "created_at")
        order_id = _has_column(profile, "order_id", "id")

        if "top" in lowered and product and revenue:
            return AnalysisPlan(
                intent="comparison",
                question=question,
                sql=(
                    f'SELECT "{product}" AS product, SUM("{revenue}") AS revenue '
                    f'FROM "{table}" GROUP BY "{product}" ORDER BY revenue DESC LIMIT 10'
                ),
                chart=ChartSpec(type="bar", title="Top products by revenue", x="product", y="revenue"),
                explanation="Products are ranked by total revenue across the uploaded dataset.",
                assumptions=[f'"{revenue}" represents revenue or sales amount.'],
                warnings=[],
            )

        if "monthly" in lowered and revenue and order_date:
            return AnalysisPlan(
                intent="trend",
                question=question,
                sql=(
                    f"SELECT strftime(CAST(\"{order_date}\" AS DATE), '%Y-%m') AS month, "
                    f'SUM("{revenue}") AS revenue FROM "{table}" '
                    "GROUP BY month ORDER BY month LIMIT 500"
                ),
                chart=ChartSpec(type="line", title="Monthly revenue trend", x="month", y="revenue"),
                explanation="Revenue is aggregated by calendar month and ordered chronologically.",
                assumptions=[f'"{order_date}" can be parsed as a date.'],
                warnings=[],
            )

        if "region" in lowered and revenue and region:
            divisor = f'COUNT(DISTINCT "{order_id}")' if order_id else "COUNT(*)"
            return AnalysisPlan(
                intent="comparison",
                question=question,
                sql=(
                    f'SELECT "{region}" AS region, SUM("{revenue}") / NULLIF({divisor}, 0) AS average_order_value '
                    f'FROM "{table}" GROUP BY "{region}" ORDER BY average_order_value DESC LIMIT 50'
                ),
                chart=ChartSpec(type="bar", title="Average order value by region", x="region", y="average_order_value"),
                explanation="Average order value is estimated as revenue divided by order count for each region.",
                assumptions=["Each row represents an order or order line."],
                warnings=[],
            )

        numeric = next((column.name for column in profile.columns if column.dtype.startswith(("int", "float"))), None)
        if numeric:
            return AnalysisPlan(
                intent="summary",
                question=question,
                sql=f'SELECT COUNT(*) AS rows, AVG("{numeric}") AS avg_{numeric}, MIN("{numeric}") AS min_{numeric}, MAX("{numeric}") AS max_{numeric} FROM "{table}"',
                chart=ChartSpec(type="table", title="Numeric summary", x=None, y=None),
                explanation=f"A compact summary of row count and basic statistics for {numeric}.",
                assumptions=[],
                warnings=["Mock LLM mode used a generic numeric summary because the question did not match a built-in pattern."],
            )

        return AnalysisPlan(
            intent="summary",
            question=question,
            sql=f'SELECT * FROM "{table}" LIMIT 100',
            chart=ChartSpec(type="table", title="Dataset preview", x=None, y=None),
            explanation="A preview of the uploaded dataset.",
            assumptions=[],
            warnings=["Mock LLM mode could not infer a more specific analysis plan."],
        )


class OpenAILLMService:
    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    async def create_plan(self, question: str, profile: DatasetProfile) -> AnalysisPlan:
        try:
            from openai import AsyncOpenAI
        except ImportError as exc:
            raise RuntimeError("Install the openai package to use LLM_PROVIDER=openai.") from exc

        schema = AnalysisPlan.model_json_schema()
        client = AsyncOpenAI(api_key=self.api_key)
        system = (
            "You generate safe DuckDB SELECT SQL for a single uploaded dataset. "
            "Return only an AnalysisPlan matching the JSON schema. Use only the provided table and columns."
        )
        user = {
            "question": question,
            "table_name": profile.table_name,
            "columns": [column.model_dump() for column in profile.columns],
        }
        response = await client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(user)},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "analysis_plan",
                    "schema": schema,
                    "strict": True,
                },
            },
        )
        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("OpenAI returned an empty analysis plan.")
        return AnalysisPlan.model_validate_json(content)


def get_llm_service(provider: str, api_key: Optional[str], model: str) -> LLMService:
    if provider == "openai":
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is required when LLM_PROVIDER=openai.")
        return OpenAILLMService(api_key=api_key, model=model)
    return MockLLMService()
