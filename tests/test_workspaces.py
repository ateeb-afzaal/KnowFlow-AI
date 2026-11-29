import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.modules.users.models import User
from app.modules.workspaces.crud import (
    create_workspace,
    delete_workspace,
    get_workspace_by_id,
    get_workspaces,
    update_workspace,
)
from app.modules.workspaces.schemas import WorkspaceCreate, WorkspaceUpdate


@pytest.mark.parametrize(
    "invalid_name",
    ["", "   ", None, "A" * 151]
)
def test_invalid_workspace_names(client: TestClient, auth_headers, invalid_name):
    response = client.post(
        "/workspaces",
        headers=auth_headers,
        json={"name": invalid_name}
    )

    assert response.status_code == 422


def test_get_workspace_invalid_id(client: TestClient, auth_headers):
    response = client.get("/workspaces/abc", headers=auth_headers)

    assert response.status_code == 422



def test_get_nonexistent_workspace(client: TestClient, auth_headers):
    response = client.get("/workspaces/999999", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Workspace not found"


def test_create_workspace_blank_name(client: TestClient, auth_headers):
    payload = {
        "name": "   ",
        "description": "Invalid workspace name"
    }

    response = client.post("/workspaces", headers=auth_headers, json=payload)

    assert response.status_code == 422


def test_update_nonexistent_workspace(client: TestClient, auth_headers):
    payload = {
        "description": "Updated description"
    }

    response = client.patch(
        "/workspaces/999999",
        headers=auth_headers,
        json=payload
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Workspace not found"


def test_delete_nonexistent_workspace(client: TestClient, auth_headers):
    response = client.delete("/workspaces/999999", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Workspace not found"


def test_update_workspace_null_name(client: TestClient, auth_headers):
    payload = {
        "name": None
    }

    response = client.patch(
        "/workspaces/999999",
        headers=auth_headers,
        json=payload
    )

    assert response.status_code == 422



def test_update_workspace_blank_name(client: TestClient, auth_headers):
    create_response = client.post(
        "/workspaces",
        headers=auth_headers,
        json={
            "name": "AI Research",
            "description": "Original description"
        }
    )

    assert create_response.status_code == 201

    workspace_id = create_response.json()["id"]

    response = client.patch(
        f"/workspaces/{workspace_id}",
        headers=auth_headers,
        json={"name": "   "}
    )

    assert response.status_code == 422


def test_create_workspace(client: TestClient, db_session: Session, auth_headers):
    payload = {
        "name": "AI Research Test",
        "description": "Created by pytest"
    }

    response = client.post("/workspaces", headers=auth_headers, json=payload)

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "AI Research Test"
    assert data["description"] == "Created by pytest"
    assert isinstance(data["id"], int)
    assert "created_at" in data
    assert set(data) == {"id", "name", "description", "created_at"}


def test_get_workspaces(client: TestClient, auth_headers):
    payload = {
        "name": "Python Learning",
        "description": "Testing workspace retrieval"
    }

    create_response = client.post(
        "/workspaces",
        headers=auth_headers,
        json=payload
    )

    assert create_response.status_code == 201

    get_response = client.get("/workspaces", headers=auth_headers)

    assert get_response.status_code == 200

    workspaces = get_response.json()

    assert isinstance(workspaces, list)

    created_id = create_response.json()["id"]

    assert any(
        workspace["id"] == created_id
        for workspace in workspaces
    )



def test_get_workspace_by_id(client: TestClient, auth_headers):
    payload = {
        "name": "Computer Vision",
        "description": "Testing GET Workspace by ID"
    }

    create_response = client.post(
        "/workspaces",
        headers=auth_headers,
        json=payload
    )

    assert create_response.status_code == 201

    workspace_id = create_response.json()["id"]

    get_response = client.get(
        f"/workspaces/{workspace_id}",
        headers=auth_headers
    )

    assert get_response.status_code == 200

    data = get_response.json()

    assert data["id"] == workspace_id
    assert data["name"] == payload["name"]
    assert data["description"] == payload["description"]



def test_update_workspace(client: TestClient, auth_headers):
    payload = {
        "name": "AI Research",
        "description": "Original description"
    }

    create_response = client.post(
        "/workspaces",
        headers=auth_headers,
        json=payload
    )

    assert create_response.status_code == 201

    workspace_id = create_response.json()["id"]

    update_payload = {
        "description": "Updated description"
    }

    patch_response = client.patch(
        f"/workspaces/{workspace_id}",
        headers=auth_headers,
        json=update_payload
    )

    assert patch_response.status_code == 200

    data = patch_response.json()

    assert data["id"] == workspace_id
    assert data["name"] == payload["name"]
    assert data["description"] == update_payload["description"]

    get_response = client.get(
        f"/workspaces/{workspace_id}",
        headers=auth_headers
    )

    assert get_response.status_code == 200

    saved_data = get_response.json()

    assert saved_data["name"] == payload["name"]
    assert saved_data["description"] == update_payload["description"]



def test_delete_workspace(client: TestClient, auth_headers):
    payload = {
        "name": "Temporary Workspace",
        "description": "Created for DELETE testing"
    }

    create_response = client.post(
        "/workspaces",
        headers=auth_headers,
        json=payload
    )

    assert create_response.status_code == 201

    workspace_id = create_response.json()["id"]

    delete_response = client.delete(
        f"/workspaces/{workspace_id}",
        headers=auth_headers
    )

    assert delete_response.status_code == 204
    assert delete_response.content == b""

    get_response = client.get(
        f"/workspaces/{workspace_id}",
        headers=auth_headers
    )

    assert get_response.status_code == 404
    assert get_response.json()["detail"] == "Workspace not found"


def test_workspace_routes_require_authentication(client: TestClient):
    assert client.post("/workspaces", json={"name": "Nope"}).status_code == 401
    assert client.get("/workspaces").status_code == 401
    assert client.get("/workspaces/1").status_code == 401
    assert client.patch(
        "/workspaces/1",
        json={"description": "x"}
    ).status_code == 401
    assert client.delete("/workspaces/1").status_code == 401


def test_user_cannot_access_another_users_workspace(
    client: TestClient,
    auth_headers,
    other_auth_headers,
):
    create_response = client.post(
        "/workspaces",
        headers=auth_headers,
        json={"name": "Private Workspace", "description": "Owner only"},
    )
    assert create_response.status_code == 201
    workspace_id = create_response.json()["id"]

    list_response = client.get("/workspaces", headers=other_auth_headers)
    assert list_response.status_code == 200
    assert all(item["id"] != workspace_id for item in list_response.json())

    get_response = client.get(
        f"/workspaces/{workspace_id}",
        headers=other_auth_headers,
    )
    assert get_response.status_code == 404
    assert get_response.json()["detail"] == "Workspace not found"

    patch_response = client.patch(
        f"/workspaces/{workspace_id}",
        headers=other_auth_headers,
        json={"description": "Changed"},
    )
    assert patch_response.status_code == 404

    delete_response = client.delete(
        f"/workspaces/{workspace_id}",
        headers=other_auth_headers,
    )
    assert delete_response.status_code == 404

    owner_response = client.get(
        f"/workspaces/{workspace_id}",
        headers=auth_headers,
    )
    assert owner_response.status_code == 200
    assert owner_response.json()["description"] == "Owner only"


def test_crud_scopes_workspaces_to_owner(db_session: Session):
    owner = User(
        name="Owner",
        username="crud_owner",
        email="crud-owner@example.com",
        hashed_password=hash_password("Password123"),
    )
    other = User(
        name="Other",
        username="crud_other",
        email="crud-other@example.com",
        hashed_password=hash_password("Password123"),
    )
    db_session.add_all([owner, other])
    db_session.commit()

    created = create_workspace(
        db_session,
        WorkspaceCreate(name="Owned", description="mine"),
        owner.id,
    )

    assert get_workspaces(db_session, other.id) == []
    assert get_workspace_by_id(db_session, created.id, other.id) is None
    assert update_workspace(
        db_session,
        created.id,
        WorkspaceUpdate(description="stolen"),
        other.id,
    ) is None
    assert delete_workspace(db_session, created.id, other.id) is False

    saved = get_workspace_by_id(db_session, created.id, owner.id)
    assert saved is not None
    assert saved.description == "mine"

    updated = update_workspace(
        db_session,
        created.id,
        WorkspaceUpdate(description="updated"),
        owner.id,
    )
    assert updated is not None
    assert updated.description == "updated"
    assert delete_workspace(db_session, created.id, owner.id) is True
    assert get_workspace_by_id(db_session, created.id, owner.id) is None
