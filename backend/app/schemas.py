from pydantic import BaseModel, Field , ConfigDict,field_validator
from datetime import datetime


class ProjectCreate(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    description: str = Field(default="", max_length=500)

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value):
        if isinstance(value, str):
            value = value.strip()
        return value



class ProjectResponse(BaseModel):
    id: int
    name: str
    description: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)



class ProjectListResponse(BaseModel):
    total_projects: int
    projects: list[ProjectResponse]





class DatasetResponse(BaseModel):
    id: int
    project_id: int
    filename: str
    file_size_bytes: int
    row_count: int | None
    column_count: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DatasetListResponse(BaseModel):
    total_datasets: int
    datasets: list[DatasetResponse]




class ColumnProfile(BaseModel):
    name: str
    data_type: str
    missing_count: int
    unique_values: int
    numeric_summary: dict[str, float | None] | None = None


class DatasetProfileResponse(BaseModel):
    dataset_id: int
    filename: str
    total_rows: int
    total_columns: int
    duplicate_rows: int
    missing_values: dict[str, int]
    columns: list[ColumnProfile]
