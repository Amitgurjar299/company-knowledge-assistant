import os
import logging
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional

from .database import get_db, DocumentChunkModel, DocumentModel, init_db
from .document_processor import process_document_to_chunks
from .embeddings import generate_embeddings_batch, generate_embedding
from .rag import run_rag_pipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Company Knowledge Assistant - AI Service",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    try:
        init_db()
        logger.info("AI Service started successfully")
    except Exception as e:
        logger.error(f"Startup failed: {e}")


# ─── Request / Response Models ────────────────────────────────────────────────

class ProcessDocumentRequest(BaseModel):
    document_id: int = Field(..., description="Document ID from PostgreSQL")
    file_path: str = Field(..., description="Path to the document file")


class ProcessDocumentResponse(BaseModel):
    document_id: int
    chunks_created: int
    message: str


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    user_role: str = Field(..., description="User role: ADMIN, HR, EMPLOYEE")
    user_id: Optional[int] = None


class AskResponse(BaseModel):
    answer: str
    sources: list


# ─── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "ai-service"}


@app.post("/process-document", response_model=ProcessDocumentResponse)
async def process_document(
    request: ProcessDocumentRequest,
    db: Session = Depends(get_db)
):
    """
    Process a document:
    1. Extract text
    2. Split into chunks
    3. Generate embeddings
    4. Store chunks + embeddings in pgvector
    """
    logger.info(f"Processing document {request.document_id} at {request.file_path}")

    if not os.path.exists(request.file_path):
        raise HTTPException(
            status_code=404,
            detail=f"File not found: {request.file_path}"
        )

    try:
        # Extract and chunk
        chunks = process_document_to_chunks(request.file_path)
        if not chunks:
            raise HTTPException(
                status_code=422,
                detail="No text could be extracted from the document"
            )

        # Delete existing chunks for this document (re-processing)
        db.query(DocumentChunkModel).filter(
            DocumentChunkModel.document_id == request.document_id
        ).delete()
        db.commit()

        # Generate embeddings in batch
        texts = [chunk["content"] for chunk in chunks]
        embeddings = generate_embeddings_batch(texts)

        # Store chunks with embeddings
        db_chunks = []
        for chunk, embedding in zip(chunks, embeddings):
            db_chunk = DocumentChunkModel(
                document_id=request.document_id,
                chunk_index=chunk["chunk_index"],
                content=chunk["content"],
                page_number=chunk.get("page_number"),
                embedding=embedding,
                token_count=chunk.get("token_count")
            )
            db_chunks.append(db_chunk)

        db.bulk_save_objects(db_chunks)
        db.commit()

        logger.info(
            f"Document {request.document_id}: stored {len(db_chunks)} chunks"
        )

        return ProcessDocumentResponse(
            document_id=request.document_id,
            chunks_created=len(db_chunks),
            message="Document processed successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Processing failed for document {request.document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ask", response_model=AskResponse)
async def ask_question(
    request: AskRequest,
    db: Session = Depends(get_db)
):
    """
    RAG pipeline:
    1. Embed the question
    2. Retrieve relevant chunks (role-based)
    3. Generate answer with LLM
    4. Return answer + sources
    """
    logger.info(f"Question from role={request.user_role}: {request.question[:80]}")

    try:
        result = run_rag_pipeline(
            question=request.question,
            user_role=request.user_role,
            db=db
        )
        return AskResponse(
            answer=result["answer"],
            sources=result["sources"]
        )

    except Exception as e:
        logger.error(f"RAG pipeline failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate answer: {str(e)}"
        )


@app.delete("/documents/{document_id}")
async def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Delete all chunks for a document."""
    deleted = db.query(DocumentChunkModel).filter(
        DocumentChunkModel.document_id == document_id
    ).delete()
    db.commit()
    logger.info(f"Deleted {deleted} chunks for document {document_id}")
    return {"message": f"Deleted {deleted} chunks for document {document_id}"}


@app.get("/documents/{document_id}/chunks")
async def get_document_chunks(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Get chunk info for a document (for debugging)."""
    chunks = db.query(DocumentChunkModel).filter(
        DocumentChunkModel.document_id == document_id
    ).all()
    return {
        "document_id": document_id,
        "chunk_count": len(chunks),
        "chunks": [
            {
                "id": c.id,
                "chunk_index": c.chunk_index,
                "page_number": c.page_number,
                "token_count": c.token_count,
                "has_embedding": c.embedding is not None
            }
            for c in chunks
        ]
    }
