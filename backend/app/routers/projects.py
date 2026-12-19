from fastapi import APIRouter, Depends, HTTPException,Query
from sqlalchemy import select , func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Project
from app.schemas import ProjectCreate, ProjectResponse, ProjectListResponse
from sqlalchemy.exc import SQLAlchemyError
import logging


router = APIRouter(prefix="/projects", tags=["Projects"])

logger = logging.getLogger(__name__)

def commit_or_rollback(db: Session):
    try:
        db.commit()

    except SQLAlchemyError:
        db.rollback()

        logger.exception("Database transaction failed")

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )

    
@router.post("",response_model=ProjectResponse, status_code=201)
def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db)
):
    new_project = Project(
        name=project.name,
        description=project.description
    )

    db.add(new_project)
    commit_or_rollback(db)
    db.refresh(new_project)

    return new_project




@router.get("", response_model=ProjectListResponse)
def get_projects(
    search: str | None = Query(default=None, min_length=1, max_length=100),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    query = select(Project)

    if search:
        query = query.where(Project.name.ilike(f"%{search}%"))

    total_projects = db.scalar(
        select(func.count()).select_from(query.subquery())
    )

    projects = db.scalars(
        query
        .order_by(Project.id)
        .offset(skip)
        .limit(limit)
    ).all()

    return {
        "total_projects": total_projects,
        "projects": projects
    }





@router.get("/{project_id}",response_model=ProjectResponse)
def get_project(
    project_id: int,
    db: Session = Depends(get_db)
):
    project = db.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return project





@router.put("/{project_id}",response_model=ProjectResponse)
def update_project(
    project_id: int,
    project: ProjectCreate,
    db: Session = Depends(get_db)
):
    existing_project = db.get(Project, project_id)

    if existing_project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    existing_project.name = project.name
    existing_project.description = project.description

    commit_or_rollback(db)
    db.refresh(existing_project)

    return existing_project




@router.delete("/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db)
):
    project = db.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    db.delete(project)
    commit_or_rollback(db)

    return {"message": "Project deleted successfully"}