TEXT_CONTENT = ("向量检索会返回最相关的片段。" * 100).encode("utf-8")


def _upload(client, kb_id, headers, filename="note.txt"):
    return client.post(
        f"/api/v1/knowledge-bases/{kb_id}/documents",
        files={"file": (filename, TEXT_CONTENT, "text/plain")},
        headers=headers,
    )


def test_search_returns_hits_with_source_info(client, auth_headers, kb_id):
    _upload(client, kb_id, auth_headers)

    response = client.post(
        f"/api/v1/knowledge-bases/{kb_id}/search",
        json={"query": "向量检索", "top_k": 3},
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["query"] == "向量检索"
    assert 0 < len(body["hits"]) <= 3

    hit = body["hits"][0]
    assert hit["filename"] == "note.txt"
    assert hit["content"]
    assert isinstance(hit["score"], float)


def test_search_on_empty_knowledge_base_returns_no_hits(client, auth_headers, kb_id):
    response = client.post(
        f"/api/v1/knowledge-bases/{kb_id}/search",
        json={"query": "任何问题"},
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["hits"] == []


def test_search_does_not_leak_other_knowledge_bases(client, auth_headers, kb_id):
    _upload(client, kb_id, auth_headers)
    empty_kb_id = client.post(
        "/api/v1/knowledge-bases", json={"name": "空库"}, headers=auth_headers
    ).json()["id"]

    response = client.post(
        f"/api/v1/knowledge-bases/{empty_kb_id}/search",
        json={"query": "向量检索"},
        headers=auth_headers,
    )

    assert response.json()["hits"] == []


def test_search_requires_ownership(client, other_auth_headers, kb_id):
    response = client.post(
        f"/api/v1/knowledge-bases/{kb_id}/search",
        json={"query": "偷看别人的知识库"},
        headers=other_auth_headers,
    )

    assert response.status_code == 404


def test_search_requires_login(client, kb_id):
    response = client.post(
        f"/api/v1/knowledge-bases/{kb_id}/search", json={"query": "没有 token"}
    )

    assert response.status_code == 401


def test_empty_query_is_rejected(client, auth_headers, kb_id):
    response = client.post(
        f"/api/v1/knowledge-bases/{kb_id}/search",
        json={"query": ""},
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_top_k_upper_bound_is_enforced(client, auth_headers, kb_id):
    response = client.post(
        f"/api/v1/knowledge-bases/{kb_id}/search",
        json={"query": "测试", "top_k": 999},
        headers=auth_headers,
    )

    assert response.status_code == 422
