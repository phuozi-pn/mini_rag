def test_create_knowledge_base(client, auth_headers):
    response = client.post(
        "/api/v1/knowledge-bases",
        json={"name": "我的知识库", "description": "随便写点"},
        headers=auth_headers,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "我的知识库"
    assert body["description"] == "随便写点"
    assert body["id"]


def test_empty_name_is_rejected(client, auth_headers):
    response = client.post(
        "/api/v1/knowledge-bases", json={"name": ""}, headers=auth_headers
    )

    assert response.status_code == 422


def test_create_requires_login(client):
    response = client.post("/api/v1/knowledge-bases", json={"name": "无 token"})

    assert response.status_code == 401


def test_list_only_returns_own_knowledge_bases(
    client, auth_headers, other_auth_headers
):
    client.post("/api/v1/knowledge-bases", json={"name": "我的"}, headers=auth_headers)
    client.post(
        "/api/v1/knowledge-bases", json={"name": "别人的"}, headers=other_auth_headers
    )

    response = client.get("/api/v1/knowledge-bases", headers=auth_headers)

    assert response.status_code == 200
    assert [kb["name"] for kb in response.json()] == ["我的"]


def test_other_user_cannot_read_knowledge_base(client, other_auth_headers, kb_id):
    response = client.get(
        f"/api/v1/knowledge-bases/{kb_id}", headers=other_auth_headers
    )

    assert response.status_code == 404


def test_unknown_knowledge_base_returns_404(client, auth_headers):
    response = client.get(
        "/api/v1/knowledge-bases/does-not-exist", headers=auth_headers
    )

    assert response.status_code == 404
