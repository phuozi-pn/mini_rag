import pytest

from app.domain.chunking import split_text


def test_blank_text_produces_no_chunks():
    assert split_text("   \n\n  ", chunk_size=100, overlap=10) == []


def test_short_text_stays_in_one_chunk():
    chunks = split_text("很短的一段话", chunk_size=500, overlap=80)

    assert len(chunks) == 1
    assert chunks[0].content == "很短的一段话"


def test_sequence_numbers_are_continuous():
    chunks = split_text("A" * 1000, chunk_size=200, overlap=50)

    assert len(chunks) > 1
    assert [chunk.seq for chunk in chunks] == list(range(len(chunks)))


def test_consecutive_chunks_overlap():
    text = "".join(str(index % 10) for index in range(600))

    chunks = split_text(text, chunk_size=200, overlap=50)

    assert chunks[0].content[-50:] == chunks[1].content[:50]


def test_blank_lines_are_collapsed():
    chunks = split_text("第一行\n\n\n   \n第二行", chunk_size=500, overlap=0)

    assert len(chunks) == 1
    assert chunks[0].content == "第一行\n第二行"


@pytest.mark.parametrize(
    ("chunk_size", "overlap"),
    [(0, 0), (-1, 0), (100, 100), (100, 150), (100, -1)],
)
def test_invalid_parameters_are_rejected(chunk_size: int, overlap: int):
    with pytest.raises(ValueError):
        split_text("hello", chunk_size=chunk_size, overlap=overlap)
