import os
from sqlalchemy import create_engine, Column, Integer, BigInteger, Text, String, Float, DateTime, ForeignKey, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pgvector.sqlalchemy import Vector
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://cka_user:cka_secure_password_123@localhost:5432/knowledge_assistant"
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=5, max_overflow=10)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class DocumentChunkModel(Base):
    """SQLAlchemy model matching the document_chunks table."""
    __tablename__ = "document_chunks"

    id = Column(BigInteger, primary_key=True, index=True)
    document_id = Column(BigInteger, ForeignKey("documents.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=True)
    embedding = Column(Vector(1024), nullable=True)
    token_count = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class DocumentModel(Base):
    """SQLAlchemy model matching the documents table."""
    __tablename__ = "documents"

    id = Column(BigInteger, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(20), nullable=False)
    category_id = Column(BigInteger, ForeignKey("document_categories.id"), nullable=True)
    status = Column(String(20), default="PENDING")
    total_chunks = Column(Integer, default=0)


class DocumentCategoryModel(Base):
    """SQLAlchemy model for document_categories."""
    __tablename__ = "document_categories"

    id = Column(BigInteger, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)
    accessible_roles = Column(Text, nullable=True)  # stored as comma-delimited in query


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Ensure pgvector extension is available."""
    with engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()
