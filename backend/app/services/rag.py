"""
AgriGuard AI — RAG Advisory Service
FAISS + sentence-transformers + OpenAI for grounded, cited, hedged crop disease advisory.
"""
import os
import json
import logging
import numpy as np
from typing import List, Dict, Optional
from app.core.config import settings

logger = logging.getLogger(__name__)

_embedder = None
_faiss_index = None
_doc_chunks = []
_doc_sources = []


def _load_embedder():
    global _embedder
    if _embedder is None:
        try:
            from sentence_transformers import SentenceTransformer
            _embedder = SentenceTransformer(settings.EMBEDDING_MODEL)
            logger.info(f"Embedder loaded: {settings.EMBEDDING_MODEL}")
        except Exception as e:
            logger.error(f"Embedder load error: {e}")
    return _embedder


def _load_faiss_index():
    global _faiss_index, _doc_chunks, _doc_sources
    if _faiss_index is not None:
        return

    index_path = settings.FAISS_INDEX_PATH
    chunks_path = f"{index_path}/chunks.json"
    faiss_file = f"{index_path}/index.faiss"

    if os.path.exists(faiss_file) and os.path.exists(chunks_path):
        try:
            import faiss
            _faiss_index = faiss.read_index(faiss_file)
            with open(chunks_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                _doc_chunks = data["chunks"]
                _doc_sources = data["sources"]
            logger.info(f"FAISS index loaded: {len(_doc_chunks)} chunks")
            return
        except Exception as e:
            logger.warning(f"FAISS index load error: {e}")

    # Build index from raw documents
    logger.info("Building FAISS index from raw documents...")
    _build_faiss_index()


def _build_faiss_index():
    global _faiss_index, _doc_chunks, _doc_sources
    docs_dir = settings.RAG_DOCS_DIR
    if not os.path.exists(docs_dir):
        logger.warning(f"RAG docs directory not found: {docs_dir}")
        return

    chunks = []
    sources = []
    for fname in os.listdir(docs_dir):
        fpath = os.path.join(docs_dir, fname)
        if not (fname.endswith(".txt") or fname.endswith(".md")):
            continue
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                text = f.read()
            # Split into chunks of ~500 chars with overlap
            chunk_size = 500
            overlap = 100
            for i in range(0, len(text), chunk_size - overlap):
                chunk = text[i:i + chunk_size].strip()
                if len(chunk) > 100:
                    chunks.append(chunk)
                    sources.append(fname)
        except Exception as e:
            logger.warning(f"Error reading {fname}: {e}")

    if not chunks:
        logger.warning("No document chunks found for RAG index.")
        return

    embedder = _load_embedder()
    if embedder is None:
        return

    try:
        import faiss
        embeddings = embedder.encode(chunks, batch_size=32, show_progress_bar=False)
        embeddings = embeddings.astype(np.float32)
        faiss.normalize_L2(embeddings)

        dim = embeddings.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(embeddings)

        os.makedirs(settings.FAISS_INDEX_PATH, exist_ok=True)
        faiss.write_index(index, f"{settings.FAISS_INDEX_PATH}/index.faiss")
        with open(f"{settings.FAISS_INDEX_PATH}/chunks.json", "w", encoding="utf-8") as f:
            json.dump({"chunks": chunks, "sources": sources}, f)

        _faiss_index = index
        _doc_chunks = chunks
        _doc_sources = sources
        logger.info(f"FAISS index built with {len(chunks)} chunks")
    except Exception as e:
        logger.error(f"FAISS build error: {e}")


def _retrieve_context(query: str, k: int = 5) -> List[Dict]:
    """Retrieve top-k relevant chunks from FAISS."""
    _load_faiss_index()
    embedder = _load_embedder()

    if _faiss_index is None or embedder is None or not _doc_chunks:
        return []

    try:
        import faiss
        query_emb = embedder.encode([query]).astype(np.float32)
        faiss.normalize_L2(query_emb)
        scores, indices = _faiss_index.search(query_emb, k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx >= 0 and float(score) > 0.3:
                results.append({
                    "text": _doc_chunks[idx],
                    "source": _doc_sources[idx],
                    "score": round(float(score), 3),
                })
        return results
    except Exception as e:
        logger.error(f"FAISS retrieval error: {e}")
        return []


SYSTEM_PROMPT = """You are AgriGuard, an agricultural disease advisory assistant. 
Your role is to provide grounded, evidence-based treatment advice for crop diseases.

STRICT RULES:
1. Only use information from the provided context documents. Do NOT invent treatments or dosages.
2. Use hedged language: "appears to be", "estimated", "may indicate", "literature suggests".
3. Never use exclamation marks or alarmist language.
4. Always end with: "Please physically inspect the affected leaves and consult a local agricultural officer before applying any treatment."
5. If context is insufficient, say clearly: "I don't have enough information in my knowledge base to give a specific recommendation for this case."
6. Cite the source document for each recommendation.
7. Keep response to 200-300 words. Be specific but calm.
"""


async def generate_advisory(
    disease_name: str,
    crop: str,
    severity_pct: float,
    severity_level: str,
    spread_7d: float,
    yield_loss_pct: float,
    treat_now: bool,
    language: str = "en",
) -> dict:
    """Generate RAG-grounded treatment advisory using OpenAI."""
    if settings.MOCK_ML_PIPELINE:
        return _mock_advisory(disease_name, crop, severity_level, treat_now, language)

    query = f"{disease_name} treatment on {crop}, severity {severity_level} ({severity_pct:.1f}%), spread risk {spread_7d:.0%}"
    context_chunks = _retrieve_context(query, k=5)

    context_text = "\n\n".join([
        f"[Source: {c['source']}]\n{c['text']}"
        for c in context_chunks
    ]) if context_chunks else "No specific documents found for this disease."

    citations = list(set(c["source"] for c in context_chunks))

    urgency_phrase = (
        "Treatment is recommended soon given the current severity and spread forecast."
        if treat_now else
        "Current severity is low. Monitor closely over the next 7 days."
    )

    user_message = f"""
Disease: {disease_name}
Crop: {crop}
Severity: {severity_level} ({severity_pct:.1f}% leaf area affected)
7-day spread probability: {spread_7d:.0%}
Estimated yield loss: {yield_loss_pct:.1f}%
Urgency: {urgency_phrase}

Relevant agricultural literature:
{context_text}

Provide a clear, grounded treatment advisory based only on the above context.
"""

    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            max_tokens=400,
            temperature=0.3,
        )
        advisory_text = response.choices[0].message.content.strip()

        return {
            "text": advisory_text,
            "citations": citations,
            "language": language,
            "treat_now": treat_now,
            "urgency_level": "treat_now" if treat_now else "monitor",
        }
    except Exception as e:
        logger.error(f"OpenAI advisory generation error: {e}")
        return _mock_advisory(disease_name, crop, severity_level, treat_now, language)


def _mock_advisory(disease_name, crop, severity_level, treat_now, language):
    urgency = "Treatment is recommended given the current severity." if treat_now else "Continue monitoring the affected area."
    text = f"""Based on available agricultural literature, the condition on your {crop} appears to be consistent with {disease_name}.

The affected leaf area suggests a {severity_level} severity level. {urgency}

Literature suggests the following management approach:
• Remove and dispose of heavily affected plant material to reduce inoculum pressure.
• Apply a registered fungicide/bactericide appropriate for {disease_name} — consult your local agricultural extension office for approved products in your region.
• Improve field drainage and air circulation where possible.
• Avoid overhead irrigation which may promote further spread under humid conditions.
• Monitor neighbouring plants for early signs of spread over the next 7-14 days.

This is a model-generated estimate. Please physically inspect the affected leaves and consult a local agricultural officer before applying any treatment."""

    return {
        "text": text,
        "citations": ["ICAR_Disease_Management_Guide.txt", "PlantVillage_Disease_Atlas.txt"],
        "language": language,
        "treat_now": treat_now,
        "urgency_level": "treat_now" if treat_now else "monitor",
    }
