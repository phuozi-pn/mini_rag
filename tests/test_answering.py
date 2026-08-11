from app.domain.answering import build_user_prompt
from app.domain.retrieval import RetrievedChunk


def _chunk(seq: int, content: str, filename: str = "note.txt") -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=f"chunk-{seq}",
        document_id="doc-1",
        filename=filename,
        seq=seq,
        content=content,
        score=1.0 - seq * 0.1,
    )


def test_prompt_includes_numbered_sources_and_question():
    chunks = [
        _chunk(0, "第一段内容"),
        _chunk(1, "第二段内容"),
    ]

    prompt, used = build_user_prompt("依赖注入怎么用？", chunks, max_context_chars=2000)

    assert used == chunks
    assert "[1] 来源：note.txt" in prompt
    assert "第一段内容" in prompt
    assert "[2] 来源：note.txt" in prompt
    assert "第二段内容" in prompt
    assert prompt.endswith("问题：依赖注入怎么用？")


def test_budget_keeps_multiple_chunks_when_space_allows():
    chunks = [
        _chunk(0, "A" * 40),
        _chunk(1, "B" * 40),
        _chunk(2, "C" * 40),
    ]

    prompt, used = build_user_prompt("问题", chunks, max_context_chars=300)

    assert len(used) >= 2
    assert "[1]" in prompt
    assert "[2]" in prompt


def test_budget_drops_later_chunks_instead_of_returning_early():
    """盯住缩进 bug：不能在第一轮循环就 return，否则永远只用第一条。"""
    chunks = [
        _chunk(0, "短内容一"),
        _chunk(1, "短内容二"),
        _chunk(2, "短内容三"),
    ]

    prompt, used = build_user_prompt("问题", chunks, max_context_chars=80)

    assert len(used) >= 2
    assert "短内容一" in prompt
    assert "短内容二" in prompt


def test_first_oversized_chunk_is_still_included_truncated():
    chunks = [_chunk(0, "X" * 500), _chunk(1, "Y" * 50)]

    prompt, used = build_user_prompt("问题", chunks, max_context_chars=100)

    assert len(used) == 1
    assert used[0].content.startswith("X")
    assert "Y" not in prompt


def test_empty_chunk_list_still_builds_prompt():
    prompt, used = build_user_prompt("空库问题", [], max_context_chars=1000)

    assert used == []
    assert "参考资料：" in prompt
    assert "问题：空库问题" in prompt
