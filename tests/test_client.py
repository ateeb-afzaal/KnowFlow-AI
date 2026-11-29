def test_home_with_client(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"

