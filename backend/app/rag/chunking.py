"""
Transcript chunking. Splits on paragraph boundaries and groups into
~500-800 token windows with slight overlap, preserving order for citation
offsets.

Token counting uses a lightweight heuristic (chars / 4, the standard rough
English-text approximation) rather than a real tokenizer. This is a
deliberate trade-off: tiktoken's encoders require a network fetch of the
BPE file on first use, which is a fragile runtime dependency for a demo
that should work offline/behind restrictive egress. The heuristic is
accurate enough for chunk-sizing purposes (we're not billing on it).
"""
from __future__ import annotations


def _tokens(text: str) -> int:
    return max(1, len(text) // 4)


def chunk_transcript(
    text: str, target_tokens: int = 650, overlap_tokens: int = 80
) -> list[dict]:
    """
    Returns a list of {content, start_offset, end_offset, chunk_index} dicts.
    Offsets are paragraph indices into the source text (cheap, stable, and
    enough to reconstruct "roughly where in the episode" for citations).
    """
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[dict] = []
    current: list[str] = []
    current_tokens = 0
    start_para = 0

    for i, para in enumerate(paragraphs):
        para_tokens = _tokens(para)
        if current and current_tokens + para_tokens > target_tokens:
            chunks.append(
                {
                    "content": "\n\n".join(current),
                    "start_offset": str(start_para),
                    "end_offset": str(i - 1),
                }
            )
            # carry a small overlap from the tail of the previous chunk
            overlap_paras: list[str] = []
            overlap_count = 0
            for p in reversed(current):
                overlap_count += _tokens(p)
                overlap_paras.insert(0, p)
                if overlap_count >= overlap_tokens:
                    break
            current = overlap_paras
            current_tokens = overlap_count
            start_para = max(i - len(overlap_paras), 0)

        current.append(para)
        current_tokens += para_tokens

    if current:
        chunks.append(
            {
                "content": "\n\n".join(current),
                "start_offset": str(start_para),
                "end_offset": str(len(paragraphs) - 1),
            }
        )

    for idx, c in enumerate(chunks):
        c["chunk_index"] = idx

    return chunks
