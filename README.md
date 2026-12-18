# Company Knowledge Assistant

A multi-service RAG application based on the supplied implementation: Spring Boot backend, Python FastAPI AI service, PostgreSQL + pgvector, Redis, and a Streamlit frontend.

## AWS Bedrock setup

This version does **not** use OpenAI. The AI service uses:

- Claude Sonnet 4.6 through Amazon Bedrock: `au.anthropic.claude-sonnet-4-6`
- Amazon Titan Text Embeddings V2: `amazon.titan-embed-text-v2:0`
- AWS region: `ap-southeast-2`
- pgvector dimension: `1024`

The AWS identity used by the AI service must be allowed to invoke the Bedrock models. The relevant IAM permission is `bedrock:InvokeModel`.

For Docker Compose, configure credentials in `.env` if the container cannot obtain credentials through another AWS credential provider:

```env
AWS_REGION=ap-southeast-2
BEDROCK_LLM_MODEL=au.anthropic.claude-sonnet-4-6
BEDROCK_EMBEDDING_MODEL=amazon.titan-embed-text-v2:0
EMBEDDING_DIMENSION=1024
AWS_ACCESS_KEY_ID=your_access_key_id
AWS_SECRET_ACCESS_KEY=your_secret_access_key
# AWS_SESSION_TOKEN=your_session_token   # only for temporary credentials
```

Keep `.env` private and never commit AWS secret keys.

If you already started the earlier OpenAI/1536-dimension version, reset the local Docker volumes before using this Bedrock version:

```powershell
docker compose down -v
docker compose up --build
```

The `-v` removes the project's local PostgreSQL and Redis Docker volumes so the new `vector(1024)` schema is initialized cleanly.

## Quick start

1. Install Docker Desktop.
2. Configure AWS Bedrock access in `.env`. This project uses Claude Sonnet 4.6 for generation and Amazon Titan Text Embeddings V2 for RAG embeddings.
3. From this folder run:

```powershell
docker compose up --build
```

4. Open `http://localhost:8501`.

Default seeded users are defined in `database/migrations/02_seed.sql`.

## Services

- Frontend: http://localhost:8501
- Backend: http://localhost:8080
- AI service: http://localhost:8000
- AI health: http://localhost:8000/health
- PostgreSQL: localhost:5432
- Redis: localhost:6379

## Important

The generated source did not include an actual frontend implementation, so a minimal Streamlit frontend and Dockerfile were added to make the supplied architecture runnable.
