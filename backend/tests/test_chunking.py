from app.rag.chunking import chunk_transcript


def test_chunk_transcript_produces_ordered_indices():
    text = "\n\n".join([f"Paragraph {i} " + ("word " * 100) for i in range(10)])
    chunks = chunk_transcript(text, target_tokens=200, overlap_tokens=20)

    assert len(chunks) > 1
    for i, c in enumerate(chunks):
        assert c["chunk_index"] == i
        assert c["content"]


def test_chunk_transcript_single_short_paragraph():
    text = "Just one short paragraph."
    chunks = chunk_transcript(text)

    assert len(chunks) == 1
    assert chunks[0]["content"] == text


def test_chunk_transcript_empty_string():
    chunks = chunk_transcript("")
    assert chunks == []
