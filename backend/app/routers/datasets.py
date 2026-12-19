
import csv
import io
import logging
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Project, Dataset
from app.schemas import DatasetListResponse, DatasetResponse
import pandas as pd
from app.schemas import DatasetProfileResponse

router = APIRouter(
    prefix="/projects/{project_id}/datasets",
    tags=["Datasets"]
)

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BACKEND_DIR / "storage" / "datasets"

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@router.get("", response_model=DatasetListResponse)
def get_project_datasets(
    project_id: int,
    db: Session = Depends(get_db)
):
    project = db.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    datasets = db.scalars(
        select(Dataset)
        .where(Dataset.project_id == project_id)
        .order_by(Dataset.id)
    ).all()

    return {
        "total_datasets": len(datasets),
        "datasets": datasets
    }


@router.post("", response_model=DatasetResponse, status_code=201)
async def upload_dataset(
    project_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    project = db.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    if not file.filename or Path(file.filename).suffix.lower() != ".csv":
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are allowed"
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 10 MB limit"
        )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    try:
        text = content.decode("utf-8-sig")

        reader = csv.reader(
            io.StringIO(text, newline=""),
            strict=True
        )

        header = next(reader, None)

        if not header or not any(column.strip() for column in header):
            raise HTTPException(
                status_code=400,
                detail="CSV must contain a valid header"
            )

        column_count = len(header)
        row_count = 0

        for row in reader:
            if not row:
                continue

            if len(row) != column_count:
                raise HTTPException(
                    status_code=400,
                    detail="CSV contains inconsistent column counts"
                )

            row_count += 1

    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="CSV must use UTF-8 encoding"
        )

    except csv.Error:
        raise HTTPException(
            status_code=400,
            detail="Invalid CSV format"
        )

    original_filename = Path(file.filename).name

    STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    generated_filename = f"{uuid4().hex}.csv"
    file_path = STORAGE_DIR / generated_filename

    file_path.write_bytes(content)

    dataset = Dataset(
        project_id=project_id,
        filename=original_filename,
        storage_path=str(
            Path("storage") / "datasets" / generated_filename
        ),
        file_size_bytes=len(content),
        row_count=row_count,
        column_count=column_count
    )

    try:
        db.add(dataset)
        db.commit()
        db.refresh(dataset)

    except SQLAlchemyError:
        db.rollback()

        file_path.unlink(missing_ok=True)

        logger.exception("Dataset database transaction failed")

        raise HTTPException(
            status_code=500,
            detail="Could not save dataset metadata"
        )

    return dataset




@router.get(
    "/{dataset_id}/profile",
    response_model=DatasetProfileResponse
)
def profile_dataset(
    project_id: int,
    dataset_id: int,
    db: Session = Depends(get_db)
):
    project = db.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    dataset = db.get(Dataset, dataset_id)

    if dataset is None or dataset.project_id != project_id:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    stored_path = Path(dataset.storage_path)

# Prevent absolute paths and directory traversal
    if stored_path.is_absolute() or ".." in stored_path.parts:
      raise HTTPException(
        status_code=400,
        detail="Invalid dataset storage path"
     )

# Resolve the file inside the configured storage directory
    storage_root = STORAGE_DIR.resolve()
    file_path = (storage_root / stored_path.name).resolve()

    if not file_path.is_relative_to(storage_root):
      raise HTTPException(
        status_code=400,
        detail="Invalid dataset storage path"
    )

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Dataset file not found on storage"
        )

    try:
        df = pd.read_csv(file_path)

    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError):
        raise HTTPException(
            status_code=400,
            detail="Could not parse dataset CSV"
        )

    columns = []

    for column in df.columns:
        series = df[column]

        numeric_summary = None

        if pd.api.types.is_numeric_dtype(series):
            numeric_summary = {}

            for key, value in series.describe().items():
                numeric_summary[key] = (
                    float(value) if pd.notna(value) else None
                )

        columns.append({
            "name": str(column),
            "data_type": str(series.dtype),
            "missing_count": int(series.isna().sum()),
            "unique_values": int(series.nunique()),
            "numeric_summary": numeric_summary
        })

    missing_values = {
        str(column): int(df[column].isna().sum())
        for column in df.columns
    }

    return {
        "dataset_id": dataset.id,
        "filename": dataset.filename,
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "duplicate_rows": int(df.duplicated().sum()),
        "missing_values": missing_values,
        "columns": columns
    }
