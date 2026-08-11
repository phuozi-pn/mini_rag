from app.domain.answering import NO_CONTENT_ANSWER

TEXT_CONTENT = (
    "FastAPI 通过 Depends 声明依赖。"
    "依赖注入可以把当前用户和数据库会话注入到路由函数中。"
    "这样做的好处是解耦、可测试、可复用。" * 20
).encode("utf-8")


def _upload(client, kb_id, headers, filename="note.txt", content=TEXT_CONTENT):
    return client.post(
        f"/api/v1/knowledge-bases/{kb_id}/documents",
        files={"file": (filename, content, "text/plain")},
        headers=headers,
    )


def test_ask_returns_answer_with_citations(client, auth_headers, kb_id, fake_chat):
    _upload(client, kb_id, auth_headers)

    response = client.post(
        f"/api/v1/knowledge-bases/{kb_id}/ask",
        json={"question": "Depends 依赖注入", "top_k": 3},
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["question"] == "Depends 依赖注入"
    assert body["answer"] == "这是测试答案 [1]"
    assert 0 < len(body["citations"]) <= 3
    assert body["citations"][0]["filename"] == "note.txt"
    assert body["citations"][0]["content"]
    assert fake_chat.call_count == 1
    assert "参考资料：" in fake_chat.last_user_prompt
    assert "Depends" in fake_chat.last_user_prompt


def test_ask_skips_llm_when_knowledge_base_is_empty(
    client, auth_headers, kb_id, fake_chat
):
    response = client.post(
        f"/api/v1/knowledge-bases/{kb_id}/ask",
        json={"question": "任何问题"},
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == NO_CONTENT_ANSWER
    assert body["citations"] == []
    assert fake_chat.call_count == 0


def test_ask_requires_login(client, kb_id):
    response = client.post(
        f"/api/v1/knowledge-bases/{kb_id}/ask",
        json={"question": "没有 token"},
    )

    assert response.status_code == 401


def test_ask_requires_ownership(client, other_auth_headers, kb_id, fake_chat):
    response = client.post(
        f"/api/v1/knowledge-bases/{kb_id}/ask",
        json={"question": "偷看别人的知识库"},
        headers=other_auth_headers,
    )

    assert response.status_code == 404
    assert fake_chat.call_count == 0


def test_empty_question_is_rejected(client, auth_headers, kb_id):
    response = client.post(
        f"/api/v1/knowledge-bases/{kb_id}/ask",
        json={"question": ""},
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_top_k_upper_bound_is_enforced(client, auth_headers, kb_id):
    response = client.post(
        f"/api/v1/knowledge-bases/{kb_id}/ask",
        json={"question": "测试", "top_k": 999},
        headers=auth_headers,
    )

    assert response.status_code == 422
