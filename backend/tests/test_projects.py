import pytest
from unittest.mock import Mock
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.routers.projects import commit_or_rollback
def test_get_projects_empty(client):
    response = client.get("/projects")

    assert response.status_code == 200
    assert response.json()["total_projects"] == 0
    assert response.json()["projects"] == []


def test_create_project(client):
    response = client.post(
        "/projects",
        json={
            "name": "ModelCraft",
            "description": "ML Engineering Platform"
        }
    )

    assert response.status_code == 201
    assert response.json()["name"] == "ModelCraft"


def test_get_projects_with_pagination(client):
    for i in range(3):
        client.post(
            "/projects",
            json={
                "name": f"Project {i + 1}",
                "description": "Test project"
            }
        )

    response = client.get("/projects?skip=0&limit=2")

    assert response.status_code == 200
    assert response.json()["total_projects"] == 3
    assert len(response.json()["projects"]) == 2


def test_search_projects(client):
    client.post(
        "/projects",
        json={
            "name": "ModelCraft",
            "description": "ML platform"
        }
    )

    response = client.get("/projects?search=model")

    assert response.status_code == 200
    assert response.json()["total_projects"] == 1


def test_invalid_pagination(client):
    response = client.get("/projects?limit=200")

    assert response.status_code == 422








def test_get_project_by_id(client):
    create_response = client.post(
        "/projects",
        json={
            "name": "ModelCraft",
            "description": "ML Platform"
        }
    )

    project_id = create_response.json()["id"]

    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "ModelCraft"


def test_update_project(client):
    create_response = client.post(
        "/projects",
        json={
            "name": "Old Project",
            "description": "Old description"
        }
    )

    project_id = create_response.json()["id"]

    response = client.put(
        f"/projects/{project_id}",
        json={
            "name": "Updated Project",
            "description": "Updated description"
        }
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Project"
    assert response.json()["description"] == "Updated description"


def test_delete_project(client):
    create_response = client.post(
        "/projects",
        json={
            "name": "Delete Me",
            "description": "Temporary project"
        }
    )

    project_id = create_response.json()["id"]

    response = client.delete(f"/projects/{project_id}")

    assert response.status_code == 200

    get_response = client.get(f"/projects/{project_id}")

    assert get_response.status_code == 404


def test_project_not_found(client):
    response = client.get("/projects/9999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found"


def test_invalid_project_creation(client):
    response = client.post(
        "/projects",
        json={
            "name": "AB",
            "description": "Invalid project"
        }
    )

    assert response.status_code == 422



def test_project_name_with_spaces(client):
    response = client.post(
        "/projects",
        json={
            "name": "   ModelCraft   ",
            "description": "ML Platform"
        }
    )

    assert response.status_code == 201
    assert response.json()["name"] == "ModelCraft"


def test_project_name_only_spaces(client):
    response = client.post(
        "/projects",
        json={
            "name": "     ",
            "description": "Invalid project"
        }
    )

    assert response.status_code == 422


def test_database_commit_failure():
    db = Mock()

    db.commit.side_effect = SQLAlchemyError(
        "Simulated database failure"
    )

    with pytest.raises(HTTPException) as exc_info:
        commit_or_rollback(db)

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "Database operation failed"

    db.rollback.assert_called_once()






def test_get_project_datasets_empty(client):
    project_response = client.post(
        "/projects",
        json={
            "name": "Dataset Project",
            "description": "Testing datasets"
        }
    )

    project_id = project_response.json()["id"]

    response = client.get(
        f"/projects/{project_id}/datasets"
    )

    assert response.status_code == 200
    assert response.json()["total_datasets"] == 0
    assert response.json()["datasets"] == []


def test_get_datasets_for_nonexistent_project(client):
    response = client.get("/projects/9999/datasets")

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found"




def test_upload_csv_dataset(client, monkeypatch, tmp_path):
    from app.routers import datasets as datasets_router

    monkeypatch.setattr(
        datasets_router,
        "STORAGE_DIR",
        tmp_path
    )

    project_response = client.post(
        "/projects",
        json={
            "name": "CSV Project",
            "description": "Dataset upload testing"
        }
    )

    project_id = project_response.json()["id"]

    response = client.post(
        f"/projects/{project_id}/datasets",
        files={
            "file": (
                "students.csv",
                b"name,marks\nAditya,90\nRahul,85\n",
                "text/csv"
            )
        }
    )

    assert response.status_code == 201
    assert response.json()["filename"] == "students.csv"
    assert response.json()["row_count"] == 2
    assert response.json()["column_count"] == 2

    assert len(list(tmp_path.glob("*.csv"))) == 1


def test_upload_invalid_file_type(client):
    project_response = client.post(
        "/projects",
        json={
            "name": "Invalid File Project",
            "description": "Testing"
        }
    )

    project_id = project_response.json()["id"]

    response = client.post(
        f"/projects/{project_id}/datasets",
        files={
            "file": (
                "document.txt",
                b"Hello World",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400


def test_upload_invalid_csv(client):
    project_response = client.post(
        "/projects",
        json={
            "name": "Malformed CSV Project",
            "description": "Testing"
        }
    )

    project_id = project_response.json()["id"]

    response = client.post(
        f"/projects/{project_id}/datasets",
        files={
            "file": (
                "invalid.csv",
                b"name,marks\nAditya,90,extra\n",
                "text/csv"
            )
        }
    )

    assert response.status_code == 400


def test_upload_dataset_for_nonexistent_project(client):
    response = client.post(
        "/projects/9999/datasets",
        files={
            "file": (
                "test.csv",
                b"name,marks\nAditya,90\n",
                "text/csv"
            )
        }
    )

    assert response.status_code == 404




def test_dataset_profiling(client, monkeypatch, tmp_path):
    from app.routers import datasets as datasets_router

    monkeypatch.setattr(
        datasets_router,
        "STORAGE_DIR",
        tmp_path
    )

    project_response = client.post(
        "/projects",
        json={
            "name": "Profiling Project",
            "description": "Testing dataset profiling"
        }
    )

    project_id = project_response.json()["id"]

    upload_response = client.post(
        f"/projects/{project_id}/datasets",
        files={
            "file": (
                "students.csv",
                b"name,marks,attendance\nAditya,90,95\nRahul,85,88\nAman,,82\nAditya,90,95\n",
                "text/csv"
            )
        }
    )

    dataset_id = upload_response.json()["id"]

    response = client.get(
        f"/projects/{project_id}/datasets/{dataset_id}/profile"
    )
    print("PROFILE RESPONSE:", response.status_code, response.text)
    assert response.status_code == 200

    result = response.json()

    assert result["total_rows"] == 4
    assert result["total_columns"] == 3
    assert result["duplicate_rows"] == 1
    assert result["missing_values"]["marks"] == 1
    assert result["columns"][1]["name"] == "marks"
    assert result["columns"][1]["data_type"] == "float64"
    assert result["columns"][1]["numeric_summary"]["mean"] == pytest.approx(88.3333333333)

def test_profile_nonexistent_dataset(client):
    project_response = client.post(
        "/projects",
        json={
            "name": "Profile Test",
            "description": "Testing"
        }
    )

    project_id = project_response.json()["id"]

    response = client.get(
        f"/projects/{project_id}/datasets/9999/profile"
    )

    assert response.status_code == 404
