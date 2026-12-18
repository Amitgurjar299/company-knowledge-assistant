import logging
import os
from typing import List

from dotenv import load_dotenv
from langchain_aws import ChatBedrockConverse
from langchain_core.messages import HumanMessage, SystemMessage
from sqlalchemy import text
from sqlalchemy.orm import Session

load_dotenv()

logger = logging.getLogger(__name__)

AWS_REGION = os.getenv("AWS_REGION", "ap-southeast-2")
LLM_MODEL = os.getenv("BEDROCK_LLM_MODEL", "au.anthropic.claude-sonnet-4-6")
TOP_K_CHUNKS = int(os.getenv("TOP_K_CHUNKS", "5"))
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.30"))

model = ChatBedrockConverse(
    model=LLM_MODEL,
    region_name=AWS_REGION,
    temperature=0,
    max_tokens=1000,
)

SYSTEM_PROMPT = """You are a Company Knowledge Assistant. Your role is to answer employee questions based strictly on the company documents provided to you.

IMPORTANT RULES:
1. Answer ONLY based on the provided context from company documents.
2. If the answer is not found in the provided context, say: "I could not find this information in the available company documents. Please contact HR or your manager for assistance."
3. Do NOT invent, assume, or add information not present in the documents.
4. Always be precise and factual.
5. When referencing policies, quote the relevant section when possible.
6. Be professional and helpful.
"""


def retrieve_relevant_chunks(
    query_embedding: List[float],
    user_role: str,
    db: Session,
    top_k: int = TOP_K_CHUNKS,
) -> List[dict]:
    """Retrieve top-k relevant chunks from pgvector for the user's role."""
    role_filter_sql = """
        SELECT
            dc.id,
            dc.content,
            dc.page_number,
            dc.document_id,
            dc.chunk_index,
            d.title AS document_title,
            d.original_filename,
            cat.name AS category_name,
            1 - (dc.embedding <=> CAST(:embedding AS vector)) AS similarity_score
        FROM document_chunks dc
        JOIN documents d ON dc.document_id = d.id
        JOIN document_categories cat ON d.category_id = cat.id
        WHERE
            d.status = 'PROCESSED'
            AND dc.embedding IS NOT NULL
            AND :user_role = ANY(cat.accessible_roles)
        ORDER BY dc.embedding <=> CAST(:embedding AS vector)
        LIMIT :top_k
    """

    try:
        result = db.execute(
            text(role_filter_sql),
            {
                "embedding": str(query_embedding),
                "user_role": user_role,
                "top_k": top_k,
            },
        )

        chunks = []
        for row in result:
            logger.info(
                f"Retrieved chunk: document={row.document_id}, "
                f"page={row.page_number}, "
                f"similarity={row.similarity_score}"
            )

            if row.similarity_score >= SIMILARITY_THRESHOLD:
                chunks.append({
                    "id": row.id,
                    "content": row.content,
                    "page_number": row.page_number,
                    "document_id": row.document_id,
                    "document_title": row.document_title,
                    "filename": row.original_filename,
                    "category": row.category_name,
                    "similarity_score": float(row.similarity_score)
                })

        logger.info("Retrieved %d relevant chunks for role %s", len(chunks), user_role)
        return chunks

    except Exception as e:
        logger.error("Vector search failed: %s", e)
        raise


def build_context(chunks: List[dict]) -> str:
    """Build a source-labelled context string for the LLM."""
    if not chunks:
        return ""

    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        source_info = f"[Source {i}: {chunk['document_title']}"
        if chunk.get("page_number"):
            source_info += f", Page {chunk['page_number']}"
        source_info += f", Category: {chunk['category']}]"
        context_parts.append(f"{source_info}\n{chunk['content']}")

    return "\n\n---\n\n".join(context_parts)


def _response_to_text(response) -> str:
    """Normalize ChatBedrockConverse content across response formats."""
    content = response.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and block.get("text"):
                parts.append(block["text"])
            elif hasattr(block, "get") and block.get("text"):
                parts.append(block.get("text"))
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(parts).strip()
    return str(content)


def generate_answer(question: str, context: str) -> str:
    """Generate an answer with Claude on Amazon Bedrock."""
    if not context:
        return (
            "I could not find this information in the available company documents. "
            "Please contact HR or your manager for assistance."
        )

    user_message = f"""Context from company documents:

{context}

---

Employee Question: {question}

Please answer the question based only on the context provided above."""

    try:
        response = model.invoke(
            [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=user_message),
            ]
        )
        answer = _response_to_text(response)
        if not answer:
            raise ValueError("Bedrock returned an empty response")
        return answer
    except Exception as e:
        logger.error("Bedrock LLM generation failed: %s", e)
        raise


def deduplicate_sources(chunks: List[dict]) -> List[dict]:
    """Remove duplicate document/page sources, keeping the highest score."""
    seen = {}
    for chunk in chunks:
        key = (chunk["document_id"], chunk.get("page_number"))
        if key not in seen or chunk["similarity_score"] > seen[key]["similarity_score"]:
            seen[key] = chunk
    return list(seen.values())


def run_rag_pipeline(question: str, user_role: str, db: Session) -> dict:
    """Run embedding -> pgvector retrieval -> Claude generation."""
    from .embeddings import generate_embedding

    logger.info("RAG pipeline for question: '%s...' | role: %s", question[:80], user_role)

    query_embedding = generate_embedding(question)
    chunks = retrieve_relevant_chunks(query_embedding, user_role, db)
    unique_chunks = deduplicate_sources(chunks)
    context = build_context(unique_chunks)
    answer = generate_answer(question, context)

    sources = [
        {
            "document_title": chunk["document_title"],
            "filename": chunk["filename"],
            "page_number": chunk.get("page_number"),
            "category": chunk["category"],
            "relevance_score": round(chunk["similarity_score"], 4),
        }
        for chunk in unique_chunks
    ]

    return {"answer": answer, "sources": sources}
