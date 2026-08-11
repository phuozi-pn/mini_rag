TEXT_CONTENT = ("FastAPI 依赖注入通过 Depends 声明。" * 100).encode("utf-8")


def _upload(client, kb_id, headers, filename="note.txt", content=TEXT_CONTENT):
    return client.post(
        f"/api/v1/knowledge-bases/{kb_id}/documents",
        files={"file": (filename, content, "text/plain")},
        headers=headers,
    )


def test_uploaded_document_becomes_ready_with_chunks(client, auth_headers, kb_id):
    response = _upload(client, kb_id, auth_headers)

    assert response.status_code == 202
    document_id = response.json()["id"]

    detail = client.get(f"/api/v1/documents/{document_id}", headers=auth_headers).json()
    assert detail["status"] == "ready"
    assert detail["error_message"] is None
    assert detail["chunk_count"] > 0
    assert detail["size_bytes"] == len(TEXT_CONTENT)


def test_chunks_are_returned_in_order(client, auth_headers, kb_id):
    document_id = _upload(client, kb_id, auth_headers).json()["id"]

    response = client.get(
        f"/api/v1/documents/{document_id}/chunks", headers=auth_headers
    )

    assert response.status_code == 200
    chunks = response.json()
    assert chunks
    assert [chunk["seq"] for chunk in chunks] == list(range(len(chunks)))
    assert all(chunk["char_count"] == len(chunk["content"]) for chunk in chunks)


def test_unsupported_file_type_is_rejected(client, auth_headers, kb_id):
    response = _upload(
        client, kb_id, auth_headers, filename="photo.png", content=b"fake-image"
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_empty_file_is_rejected(client, auth_headers, kb_id):
    response = _upload(client, kb_id, auth_headers, filename="empty.txt", content=b"")

    assert response.status_code == 422


def test_upload_to_unknown_knowledge_base_returns_404(client, auth_headers):
    response = _upload(client, "does-not-exist", auth_headers)

    assert response.status_code == 404


def test_list_documents_in_knowledge_base(client, auth_headers, kb_id):
    _upload(client, kb_id, auth_headers, filename="a.txt")
    _upload(client, kb_id, auth_headers, filename="b.txt")

    response = client.get(
        f"/api/v1/knowledge-bases/{kb_id}/documents", headers=auth_headers
    )

    assert response.status_code == 200
    assert {doc["filename"] for doc in response.json()} == {"a.txt", "b.txt"}


def test_other_user_cannot_read_document(
    client, auth_headers, other_auth_headers, kb_id
):
    document_id = _upload(client, kb_id, auth_headers).json()["id"]

    response = client.get(
        f"/api/v1/documents/{document_id}", headers=other_auth_headers
    )

    assert response.status_code == 404


def test_other_user_cannot_delete_document(
    client, auth_headers, other_auth_headers, kb_id
):
    document_id = _upload(client, kb_id, auth_headers).json()["id"]

    response = client.delete(
        f"/api/v1/documents/{document_id}", headers=other_auth_headers
    )

    assert response.status_code == 404
    assert (
        client.get(f"/api/v1/documents/{document_id}", headers=auth_headers).status_code
        == 200
    )


def test_retry_produces_the_same_result(client, auth_headers, kb_id):
    document_id = _upload(client, kb_id, auth_headers).json()["id"]
    before = client.get(f"/api/v1/documents/{document_id}", headers=auth_headers).json()

    retry = client.post(f"/api/v1/documents/{document_id}/retry", headers=auth_headers)

    assert retry.status_code == 202
    after = client.get(f"/api/v1/documents/{document_id}", headers=auth_headers).json()
    assert after["status"] == "ready"
    assert after["chunk_count"] == before["chunk_count"]


def test_delete_removes_document_and_its_chunks(client, auth_headers, kb_id):
    document_id = _upload(client, kb_id, auth_headers).json()["id"]

    response = client.delete(f"/api/v1/documents/{document_id}", headers=auth_headers)

    assert response.status_code == 204
    assert (
        client.get(f"/api/v1/documents/{document_id}", headers=auth_headers).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/documents/{document_id}/chunks", headers=auth_headers
        ).status_code
        == 404
    )
