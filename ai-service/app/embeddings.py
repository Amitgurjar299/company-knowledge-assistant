import logging
import os
from typing import List

from dotenv import load_dotenv
from langchain_aws import BedrockEmbeddings

load_dotenv()

logger = logging.getLogger(__name__)

AWS_REGION = os.getenv("AWS_REGION", "ap-southeast-2")
EMBEDDING_MODEL = os.getenv("BEDROCK_EMBEDDING_MODEL", "amazon.titan-embed-text-v2:0")
EMBEDDING_DIMENSION = int(os.getenv("EMBEDDING_DIMENSION", "1024"))

embeddings = BedrockEmbeddings(
    model_id=EMBEDDING_MODEL,
    region_name=AWS_REGION,
)


def _clean(text: str) -> str:
    return text.replace("\n", " ").strip()


def generate_embedding(text: str) -> List[float]:
    """Generate one embedding using Amazon Bedrock Titan Embeddings."""
    try:
        vector = embeddings.embed_query(_clean(text))
        if len(vector) != EMBEDDING_DIMENSION:
            raise ValueError(
                f"Embedding dimension mismatch: expected {EMBEDDING_DIMENSION}, got {len(vector)}"
            )
        return vector
    except Exception as e:
        logger.error("Bedrock embedding generation failed: %s", e)
        raise


def generate_embeddings_batch(texts: List[str]) -> List[List[float]]:
    """Generate embeddings for document chunks using Bedrock."""
    if not texts:
        return []

    try:
        vectors = embeddings.embed_documents([_clean(t) for t in texts])
        for vector in vectors:
            if len(vector) != EMBEDDING_DIMENSION:
                raise ValueError(
                    f"Embedding dimension mismatch: expected {EMBEDDING_DIMENSION}, got {len(vector)}"
                )
        logger.info("Generated %d Bedrock embeddings", len(vectors))
        return vectors
    except Exception as e:
        logger.error("Bedrock batch embedding failed: %s", e)
        raise
