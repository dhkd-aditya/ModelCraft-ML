from fastapi import FastAPI
from fastapi import Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Project
from sqlalchemy import select
from fastapi import Depends, HTTPException
from app.schemas import ProjectCreate, ProjectResponse,ProjectListResponse
from app.routers.projects import router as projects_router

app = FastAPI(
    title="ModelCraft-ML",
    description="An end-to-end Machine Learning Engineering and MLOps Platform",
    version="1.0.0"
)
app.include_router(projects_router)


@app.post("/projects/validate")
def validate_project(project: ProjectCreate):
    return {
        "message": "Project data validated successfully",
        "project": project
    }

