from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.core.config import Settings, get_settings
from app.models.schemas import QueryRequest, QueryResponse, UploadResponse
from app.services.dataset_service import DatasetError, DatasetService
from app.services.duckdb_service import DuckDBService
from app.services.llm_service import get_llm_service
from app.services.sql_guard import UnsafeSQLError
from app.storage.metadata import MetadataStore

router = APIRouter()


def get_dataset_service(settings: Settings = Depends(get_settings)) -> DatasetService:
    metadata_store = MetadataStore(settings.metadata_path)
    duckdb_service = DuckDBService(settings.duckdb_path)
    return DatasetService(settings.uploads_dir, metadata_store, duckdb_service)


def get_query_service(settings: Settings = Depends(get_settings)) -> DuckDBService:
    return DuckDBService(settings.duckdb_path)


@router.get("/health")
def health(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name, "version": settings.app_version}


@router.post("/datasets/upload", response_model=UploadResponse)
async def upload_dataset(
    file: UploadFile = File(...),
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> UploadResponse:
    try:
        content = await file.read()
        profile = dataset_service.create_dataset(file.filename or "dataset.csv", content)
        return UploadResponse(dataset=profile)
    except DatasetError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/datasets/{dataset_id}", response_model=UploadResponse)
def get_dataset(
    dataset_id: str,
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> UploadResponse:
    try:
        return UploadResponse(dataset=dataset_service.get_dataset_profile(dataset_id))
    except DatasetError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/query", response_model=QueryResponse)
async def query_dataset(
    payload: QueryRequest,
    settings: Settings = Depends(get_settings),
    dataset_service: DatasetService = Depends(get_dataset_service),
    query_service: DuckDBService = Depends(get_query_service),
) -> QueryResponse:
    try:
        profile = dataset_service.get_dataset_profile(payload.dataset_id)
        llm = get_llm_service(settings.llm_provider, settings.openai_api_key, settings.openai_model)
        plan = await llm.create_plan(payload.question, profile)
        generated_sql, rows, columns, elapsed_ms = query_service.execute_guarded_query(plan.sql, profile.table_name)
        return QueryResponse(
            dataset_id=payload.dataset_id,
            question=payload.question,
            generated_sql=generated_sql,
            rows=rows,
            columns=columns,
            chart=plan.chart,
            explanation=plan.explanation,
            assumptions=plan.assumptions,
            warnings=plan.warnings,
            execution_time_ms=elapsed_ms,
        )
    except DatasetError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except UnsafeSQLError as exc:
        raise HTTPException(status_code=400, detail=f"Unsafe SQL rejected: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
