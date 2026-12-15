from fastapi import FastAPI
from app.schemas import ProjectCreate

app = FastAPI(
    title="ModelCraft-ML",
    description="An end-to-end Machine Learning Engineering and MLOps Platform",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to ModelCraft-ML",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }




@app.post("/projects/validate")
def validate_project(project: ProjectCreate):
    return {
        "message": "Project data validated successfully",
        "project": project
    }
