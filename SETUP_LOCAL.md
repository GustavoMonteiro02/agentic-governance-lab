# Local setup — Login + Signup version

This setup uses the FastAPI app locally, Qdrant and PostgreSQL in Docker, and browser login/signup.

## 1. Create the environment

```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt -r requirements-dev.txt
```

## 2. Create `.env`

```bash
cp .env.example .env
```

For local uvicorn with Docker services, use:

```env
GEMINI_API_KEY=your_real_key_here
GEMINI_MODEL=gemini-2.5-flash
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSIONALITY=768
QDRANT_URL=http://localhost:6333
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/ai_governance
AUTH_ENABLED=true
APP_API_KEY=change_me_for_service_clients
AUTH_DEFAULT_ROLE=viewer
AUTH_ALLOW_SIGNUP=true
AUTH_SESSION_TTL_SECONDS=43200
AUTH_PASSWORD_MIN_LENGTH=8
```

## 3. Start dependencies

```bash
docker compose up -d qdrant postgres
```

## 4. Run migrations

```bash
python -m scripts.db_migrate
```

## 5. Start the app

```bash
uvicorn src.api:app --reload
```

Open `http://127.0.0.1:8000` and create the first signup account. The first password-based account becomes admin.

## 6. Optional: ingest RAG documents

```bash
python -m scripts.download_sources
python -m scripts.ingest_rag
```

Then use the Assessment Wizard.
