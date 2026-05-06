# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**AttenGo** is a multi-tenant AI business platform with LINE Messaging API integration. It provides:

- AI-powered customer service and business automation
- Attendance management (check-in/out with GPS geofencing)
- Leave request workflows with multi-level approval chains
- Knowledge base RAG (Retrieval-Augmented Generation) for FAQ
- Vue 3 Admin Portal and LIFF (LINE Front-end Framework) apps

**Tech Stack:**
- Backend: Python FastAPI + SQLAlchemy + Alembic
- AI: LangChain + LangGraph for orchestration
- Database: PostgreSQL with pgvector extension
- Cache: Redis
- Frontend: Vue 3 (Vite + Vue Router + Pinia)
- Integration: LINE Messaging API + LIFF
- Environment Management: uv (Python)

## Development Commands

### Infrastructure (Docker Compose)

```bash
# Start PostgreSQL (with pgvector), pgAdmin, and Redis
docker-compose up -d

# pgAdmin available at http://localhost:5050
# - Email: admin@admin.com
# - Password: root
# - PostgreSQL port: 65432 (mapped to container 5432)
# - Redis port: 6379
```

### 現有Docker開發環境連線資訊，已經建好不需要再重建

Docker Compose 設定檔位置：`D:\Docker\postgreSQL\docker-compose.yml`

1. PostgreSQL (含 pgvector 向量擴充)

主機 (Host): 127.0.0.1
外部連接埠 (Port): 65432
使用者 (Username): testuser
密碼 (Password): testpwd
資料庫名稱: vectordb

2. pgAdmin 4 (資料庫 GUI 管理工具)

存取網址: http://localhost:5050
登入帳號: admin@admin.com
登入密碼: root
新增伺服器配置（pgAdmin 在 Docker 網路內，需用服務名稱）:
  Host: db
  Port: 5432
  Username: testuser
  Password: testpwd
  Database: vectordb

3. Redis (快取與 Queue 伺服器)

主機 (Host): 127.0.0.1
連接埠 (Port): 6379

### Backend (FastAPI)

```bash
# Initialize project with uv (one-time setup)
uv init

# Install dependencies
uv add fastapi sqlalchemy alembic langchain langgraph langchain-ollama \
  langchain-openai langchain-community line-bot-sdk redis psycopg2 \
  pgvector python-jose httpx pypdf python-docx

# Run development server
uvicorn app.main:app --reload

# Database migrations
alembic revision --autogenerate -m "description"
alembic upgrade head
alembic downgrade -1
```

### Frontend (Vue 3)

```bash
# Admin Portal
cd admin-portal
npm install
npm run dev

# LIFF App
cd liff-app
npm install
npm run dev
```

### AI/LLM (Ollama)

```bash
# Required models for local development
curl http://localhost:11434/api/pull -d '{"name": "qwen2.5:14b"}'
curl http://localhost:11434/api/pull -d '{"name": "bge-m3"}'

# Alternative for CPU-only (smaller models)
curl http://localhost:11434/api/pull -d '{"name": "qwen2.5:3b"}'
curl http://localhost:11434/api/pull -d '{"name": "nomic-embed-text"}'
```

## Architecture

### Multi-Tenant Design

All business data tables include a required `company_id` field. The system uses LINE's `destination` field (Bot User ID) from webhook requests to route to the correct tenant via `company_line_channels.line_bot_user_id`.

### Webhook Flow

```
LINE Webhook → POST /api/v1/webhook
    ↓
X-Line-Signature validation (per-company channel_secret)
    ↓
Company routing via destination field
    ↓
FastAPI BackgroundTask (immediate HTTP 200)
    ↓
Idempotency check (Redis: processed_messages:{message_id})
    ↓
LangGraph AI Orchestrator
    ↓
Capability routing (attendance, leave, knowledge, etc.)
```

### AI Orchestrator (LangGraph)

```
User Input → Intent Detection (keyword → LLM fallback)
    ↓
Dynamic Routing → Capability-specific handlers
    ↓
Tool/Action execution → LINE response
```

Key nodes:
- `intent_node`: Keyword priority + LLM backup
- `router_node`: Capability routing
- `error_node`: Fallback message on any failure

### Attendance Module

- **Event Types**: CHECK_IN, WORK_LEAVE, WORK_RETURN, CHECK_OUT
- **GPS Validation**: Haversine formula, supports company-wide and per-user locations
- **LIFF Integration**: `navigator.geolocation` → LIFF Token validation → record event

### Leave Request Flow (State Machine)

```
IDLE → COLLECT_DATES → COLLECT_TYPE → COLLECT_REASON → CONFIRMING → SUBMITTED
```

State stored in Redis (`leave_flow:{company_id}:{line_user_id}`) with 30-minute TTL.

### RAG Knowledge Base

- **Storage**: pgvector extension in PostgreSQL
- **Pipeline**: Document upload → Parse (PyPDF/DOCX/TXT) → Chunk (500 chars, 50 overlap) → Embed → Store
- **Retrieval**: Top-K=5 similarity search with company_id filtering
- **Default Models**: bge-m3 (1024d) for embedding, qwen2.5:14b for generation

### AI Configuration

Models configurable via `.env` using Provider Factory pattern:

```
LLM_PROVIDER=ollama|openai
LLM_MODEL=qwen2.5:14b|gpt-4o-mini
EMBEDDING_PROVIDER=ollama|openai
EMBEDDING_MODEL=bge-m3|text-embedding-3-small
EMBEDDING_DIMENSIONS=1024|768|1536
```

Factory methods in `app/core/ai_config.py`: `get_llm()`, `get_embeddings()`

## Safety Mechanisms

1. **Webhook Idempotency**: Redis deduplication (TTL=24h)
2. **Recursion Limit**: LangGraph limited to 10 steps (6 for leave conversation)
3. **LLM Retry**: 3 attempts with exponential backoff
4. **Timeout**: 25 seconds for LLM calls
5. **Structured Output**: Pydantic schemas for intent and leave data parsing
6. **Error Node**: All unhandled exceptions route to fallback message

## Project Structure (Planned)

```
├── app/
│   ├── main.py                 # FastAPI entry
│   ├── core/                   # Config, DB, Redis, AI config
│   ├── api/v1/                 # API routes (webhook, admin)
│   ├── models/                 # SQLAlchemy ORM
│   ├── schemas/                # Pydantic schemas
│   ├── services/               # Business logic
│   ├── ai/                     # LangGraph agents
│   │   ├── agents/
│   │   ├── graph/              # State, nodes, builder
│   │   ├── tools/
│   │   └── memory/
│   ├── repositories/           # DB operations
│   └── utils/
├── migrations/                 # Alembic
├── admin-portal/               # Vue 3 Admin
├── liff-app/                   # Vue 3 LIFF
├── docker-compose.yml
└── openspec/                   # OpenSpec change management
```

## OpenSpec Workflow

This project uses OpenSpec for structured change management:

```bash
# Create new change
/opsx:new

# Continue change (create next artifact)
/opsx:continue

# Fast-forward (create all artifacts at once)
/opsx:ff

# Apply change (implementation)
/opsx:apply

# Verify implementation
/opsx:verify

# Archive completed change
/opsx:archive
```

Active changes are in `openspec/changes/`. The main spec files define platform requirements in Chinese (`需求.md`).

## Known Issues & Fixes

### bcrypt / passlib 不相容
新版 `bcrypt` 與 `passlib` 不相容，`CryptContext` 會拋出錯誤。
**解法**：`app/services/auth_service.py` 直接使用 `bcrypt` 套件，不使用 `passlib`：
```python
import bcrypt
bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
bcrypt.checkpw(plain.encode(), hashed.encode())
```

### SQLAlchemy Enum 與 PostgreSQL enum 大小寫不符
`Enum(UserRole)` 預設會把 Python enum 名稱（`ADMIN`）寫入 DB，但 migration 建立的 PostgreSQL enum 是小寫（`admin`）。
**解法**：`app/models/user.py` 加上 `values_callable`：
```python
Enum(UserRole, values_callable=lambda x: [e.value for e in x])
```

### pgvector ivfflat index 無法在 transaction 內建立
`CREATE INDEX CONCURRENTLY` 不能在 Alembic transaction block 內執行。
**解法**：`migrations/versions/004_pgvector_ivfflat_indexes.py` 移除 `CONCURRENTLY`。

### 初始管理員帳號
資料庫無預設帳號，需手動建立：
```bash
uv run python -c "
import bcrypt
from app.core.database import SessionLocal
from app.models.company import Company
from app.models.user import User, UserRole

db = SessionLocal()
company = Company(name='AttenGo Demo', is_active=True)
db.add(company)
db.flush()
password_hash = bcrypt.hashpw('admin1234'.encode(), bcrypt.gensalt()).decode()
admin = User(company_id=company.id, email='admin@attengo.com',
             password_hash=password_hash, name='Admin',
             role=UserRole.ADMIN, is_active=True)
db.add(admin)
db.commit()
"
```
預設帳號：`admin@attengo.com` / `admin1234`

## Notes

- All database queries must filter by `company_id`
- LINE webhook signature validation uses per-company `channel_secret`
- LIFF app requires LINE environment; non-LINE browsers show warning
- Switching embedding providers requires rebuilding pgvector indexes and re-embedding all documents
