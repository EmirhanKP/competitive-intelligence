"""DedupAgent — deduplicates signals using pgvector similarity + LLM confirmation.

Single responsibility: Takes raw signals + existing DB signals → computes
embedding similarity → LLM confirmation for close matches → returns unique
+ duplicate pairs.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.messages import HumanMessage
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from agents.llm import get_mini_llm
from agents.state import ProcessingLogEntry, ScanState, SignalCandidate
from agents.tools import embed_texts_batch
from config.logging_config import get_logger
from models.signal import Signal

logger = get_logger("dedup_agent")

_PROMPTS_DIR = Path(__file__).parent / "prompts"

SIMILARITY_THRESHOLD = 0.85


def _load_prompt(name: str) -> str:
    return (_PROMPTS_DIR / name).read_text(encoding="utf-8")


async def _find_similar_signals(
    db: AsyncSession,
    embedding: list[float],
    threshold: float = SIMILARITY_THRESHOLD,
    limit: int = 10,
) -> list[dict]:
    """Query pgvector for signals with cosine similarity above threshold."""
    embedding_str = "[" + ",".join(str(x) for x in embedding) + "]"
    query = text("""
        SELECT id, title, description, category, source_urls,
               1 - (embedding <=> :embedding::vector) AS similarity
        FROM signals
        WHERE is_archived = false
          AND embedding IS NOT NULL
          AND 1 - (embedding <=> :embedding::vector) > :threshold
        ORDER BY similarity DESC
        LIMIT :limit
    """)
    result = await db.execute(
        query,
        {"embedding": embedding_str, "threshold": threshold, "limit": limit},
    )
    rows = result.mappings().all()
    return [dict(r) for r in rows]


async def _llm_confirm_duplicate(
    signal_a: SignalCandidate,
    signal_b: dict,
    similarity: float,
) -> tuple[bool, str, float]:
    """Use LLM to confirm whether two high-similarity signals are duplicates."""
    llm = get_mini_llm()
    prompt_template = _load_prompt("dedup_comparison.txt")

    prompt = prompt_template.format(
        signal_a_title=signal_a.get("title", ""),
        signal_a_description=signal_a.get("description", ""),
        signal_a_category=signal_a.get("category", ""),
        signal_a_sources=", ".join(signal_a.get("source_urls", [])),
        signal_b_title=signal_b.get("title", ""),
        signal_b_description=signal_b.get("description", ""),
        signal_b_category=signal_b.get("category", ""),
        signal_b_sources=", ".join(signal_b.get("source_urls", []) or []),
        similarity_score=f"{similarity:.3f}",
    )

    try:
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        result = json.loads(response.content)
        return (
            result.get("is_duplicate", False),
            result.get("reasoning", ""),
            result.get("confidence", 0.5),
        )
    except Exception as e:
        logger.warning("LLM dedup confirmation failed: %s", e)
        # If LLM fails, fall back to similarity threshold alone
        return similarity > 0.92, f"LLM failed, using threshold: {e}", 0.5


async def deduplicate_signals(state: ScanState, db: AsyncSession) -> ScanState:
    """Deduplicate parsed signals against existing DB signals using pgvector.

    Flow:
    1. Generate embeddings for all new signals
    2. For each new signal, query pgvector for similar existing signals
    3. If similarity > threshold, use LLM to confirm duplicate
    4. Split into unique signals and duplicate pairs
    """
    parsed = state.get("parsed_signals", [])
    if not parsed:
        state["deduplicated_signals"] = []
        state["duplicate_pairs"] = []
        return state

    # 1. Generate embeddings for all new signals
    texts_to_embed = [
        f"{s.get('title', '')} {s.get('description', '')}"
        for s in parsed
    ]
    try:
        embeddings = await embed_texts_batch(texts_to_embed)
    except Exception as e:
        logger.error("Embedding generation failed: %s", e)
        state["errors"] = state.get("errors", [])
        state["errors"].append(f"Embedding failed: {e}")
        # If embeddings fail, pass all signals through as unique
        state["deduplicated_signals"] = parsed
        state["duplicate_pairs"] = []
        return state

    unique_signals: list[SignalCandidate] = []
    duplicate_pairs: list[dict] = []

    # 2. Check each signal against existing DB
    for i, signal in enumerate(parsed):
        embedding = embeddings[i]
        similar = await _find_similar_signals(db, embedding)

        is_dup = False
        dup_of_id = None
        dup_reason = ""

        for match in similar:
            is_duplicate, reasoning, confidence = await _llm_confirm_duplicate(
                signal, match, match["similarity"],
            )
            if is_duplicate and confidence > 0.6:
                is_dup = True
                dup_of_id = str(match["id"])
                dup_reason = reasoning
                break

        if is_dup:
            duplicate_pairs.append({
                "new_signal_title": signal.get("title", ""),
                "existing_signal_id": dup_of_id,
                "reason": dup_reason,
                "embedding": embedding,
            })
            logger.info(
                "Duplicate found: '%s' matches existing signal %s",
                signal.get("title", ""),
                dup_of_id,
            )
        else:
            # Attach embedding for later DB storage
            signal["embedding"] = embedding
            unique_signals.append(signal)

    # 3. Also deduplicate within the new batch
    final_unique: list[SignalCandidate] = []
    for i, signal in enumerate(unique_signals):
        is_internal_dup = False
        for j, existing in enumerate(final_unique):
            # Simple cosine similarity between embeddings
            emb_a = signal.get("embedding", [])
            emb_b = existing.get("embedding", [])
            if emb_a and emb_b:
                dot = sum(a * b for a, b in zip(emb_a, emb_b))
                norm_a = sum(a * a for a in emb_a) ** 0.5
                norm_b = sum(b * b for b in emb_b) ** 0.5
                if norm_a > 0 and norm_b > 0:
                    similarity = dot / (norm_a * norm_b)
                    if similarity > SIMILARITY_THRESHOLD:
                        is_internal_dup = True
                        duplicate_pairs.append({
                            "new_signal_title": signal.get("title", ""),
                            "duplicate_of_title": existing.get("title", ""),
                            "reason": f"Internal batch duplicate (similarity: {similarity:.3f})",
                        })
                        break
        if not is_internal_dup:
            final_unique.append(signal)

    state["deduplicated_signals"] = final_unique
    state["duplicate_pairs"] = duplicate_pairs

    state["processing_log"] = state.get("processing_log", [])
    state["processing_log"].append(ProcessingLogEntry(
        step="deduplicate",
        agent="DedupAgent",
        timestamp=datetime.now(timezone.utc).isoformat(),
        details=(
            f"Input: {len(parsed)} signals. "
            f"Unique: {len(final_unique)}. "
            f"Duplicates: {len(duplicate_pairs)}."
        ),
    ))

    logger.info(
        "Dedup complete for %s: %d unique, %d duplicates",
        state.get("competitor_name", ""),
        len(final_unique),
        len(duplicate_pairs),
    )

    return state
