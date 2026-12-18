# Build notes

Built from the supplied Company Knowledge Assistant implementation.

The supplied pasted Java/XML had angle-bracket generic declarations stripped; these were restored.
The supplied architecture referenced a frontend but did not include frontend code, so a minimal Streamlit frontend was added.

First run: edit .env, add the API key, then run docker compose up --build.


## Bedrock conversion

The AI service was converted from OpenAI to Amazon Bedrock. Claude Sonnet 4.6 is used for answer generation via `ChatBedrockConverse`; Amazon Titan Text Embeddings V2 is used for document/query embeddings. The pgvector column is now `vector(1024)`. OpenAI packages and environment variables were removed.

The project expects AWS credentials available to the AI-service container and the Bedrock model permissions to be enabled for the AWS account/identity.
