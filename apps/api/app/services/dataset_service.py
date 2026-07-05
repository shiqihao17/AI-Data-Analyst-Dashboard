from pathlib import Path
import re
from uuid import uuid4

import pandas as pd

from app.models.schemas import DatasetProfile
from app.services.duckdb_service import DuckDBService
from app.services.profiling import profile_dataframe
from app.storage.metadata import MetadataStore


class DatasetError(ValueError):
    pass


class DatasetService:
    def __init__(self, uploads_dir: Path, metadata_store: MetadataStore, duckdb_service: DuckDBService) -> None:
        self.uploads_dir = uploads_dir
        self.metadata_store = metadata_store
        self.duckdb_service = duckdb_service

    def load_csv(self, file_path: Path) -> pd.DataFrame:
        try:
            frame = pd.read_csv(file_path)
        except Exception as exc:
            raise DatasetError("Could not read CSV. Please upload a valid comma-separated file.") from exc
        if frame.empty:
            raise DatasetError("Uploaded CSV is empty.")
        frame.columns = [self._clean_column_name(column) for column in frame.columns]
        return frame

    def create_dataset(self, filename: str, content: bytes) -> DatasetProfile:
        if not filename.lower().endswith(".csv"):
            raise DatasetError("Only CSV files are supported in this MVP.")
        dataset_id = uuid4().hex
        safe_filename = re.sub(r"[^A-Za-z0-9_.-]+", "_", filename).strip("_") or "dataset.csv"
        file_path = self.uploads_dir / f"{dataset_id}_{safe_filename}"
        file_path.write_bytes(content)

        frame = self.load_csv(file_path)
        table_name = f"dataset_{dataset_id}"
        self.duckdb_service.create_table_from_frame(table_name, frame)

        profile = profile_dataframe(
            dataset_id=dataset_id,
            table_name=table_name,
            filename=safe_filename,
            frame=frame,
        )
        self.metadata_store.save_dataset(
            dataset_id,
            {
                "dataset_id": dataset_id,
                "table_name": table_name,
                "filename": safe_filename,
                "file_path": str(file_path),
                "profile": profile.model_dump(),
            },
        )
        return profile

    def get_dataset_profile(self, dataset_id: str) -> DatasetProfile:
        metadata = self.metadata_store.get_dataset(dataset_id)
        if metadata is None:
            raise DatasetError("Dataset not found.")
        return DatasetProfile(**metadata["profile"])

    def get_table_name(self, dataset_id: str) -> str:
        metadata = self.metadata_store.get_dataset(dataset_id)
        if metadata is None:
            raise DatasetError("Dataset not found.")
        return str(metadata["table_name"])

    @staticmethod
    def _clean_column_name(column: object) -> str:
        cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", str(column).strip()).strip("_").lower()
        return cleaned or "column"
