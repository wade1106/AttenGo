# AttenGo

AttenGo 是一套多租戶 AI 商業平台，整合 LINE Messaging API，提供 AI 客服、出勤管理、請假審核等自動化功能，並透過 RAG（檢索增強生成）技術打造企業專屬知識庫問答系統。

---

## 功能特點

### LINE 整合
- **Webhook 接收**：透過 LINE Messaging API 接收訊息，每間公司使用獨立的 `channel_secret` 進行簽章驗證
- **LIFF（LINE Front-end Framework）**：在 LINE 內嵌瀏覽器中執行 GPS 打卡，取得精確定位後回傳後端驗證
- **多租戶路由**：依據 LINE Webhook 的 `destination`（Bot User ID）自動識別公司，將請求路由至對應租戶

### AI 智能客服（LangGraph 編排）
- 使用 **LangGraph** 建構有狀態的 AI 流程圖（Stateful Agent Graph）
- 關鍵字優先比對，搭配 LLM 作為後備意圖偵測，減少 API 用量
- 支援多輪對話狀態管理（如請假申請流程）
- 所有例外情況統一導向 Error Node，回傳友善提示訊息

### RAG 知識庫問答
- 支援上傳 PDF、DOCX、TXT 等格式文件
- 文件解析後切分為 500 字 chunk（50 字重疊），透過 Embedding 模型向量化後存入 **pgvector**
- 查詢時以餘弦相似度進行 Top-K=5 語意搜尋，並依 `company_id` 隔離各租戶資料
- LLM 根據檢索結果生成自然語言回覆
- 支援切換 Embedding 模型（Ollama `bge-m3` / OpenAI `text-embedding-3-small`）

### 出勤管理
- 事件類型：上班打卡（CHECK_IN）、外出（WORK_LEAVE）、返回（WORK_RETURN）、下班打卡（CHECK_OUT）
- GPS 地理圍欄驗證（Haversine 公式），支援公司層級與個人層級的位置設定
- LIFF App 取得 `navigator.geolocation` 後，搭配 LIFF Token 驗證身份並記錄事件

### 請假申請流程（狀態機）
- 多步驟對話收集請假資訊：日期 → 假別 → 原因 → 確認 → 送出
- 流程狀態儲存於 Redis（TTL 30 分鐘），支援中斷續接
- 多層級審核鏈（Multi-level Approval Chain）

### 管理後台（Vue 3）
- 員工管理、出勤記錄查詢、請假審核
- 知識庫文件上傳與管理
- 公司與 LINE 頻道設定

---

## 技術架構

### 後端
| 技術 | 用途 |
|------|------|
| **Python FastAPI** | REST API、Webhook 接收 |
| **SQLAlchemy + Alembic** | ORM 與資料庫版本管理 |
| **LangChain + LangGraph** | AI Agent 編排、RAG Pipeline |
| **pgvector (PostgreSQL)** | 向量資料儲存與語意搜尋 |
| **Redis** | Webhook 冪等性去重、對話狀態快取 |

### 前端
| 技術 | 用途 |
|------|------|
| **Vue 3 + Vite** | Admin Portal 管理後台 |
| **Pinia + Vue Router** | 狀態管理與路由 |
| **LIFF SDK** | LINE 內嵌 GPS 打卡 App |

### AI / LLM
- **Ollama**（本地）：`qwen2.5:14b`（生成）、`bge-m3`（Embedding）
- **OpenAI**（雲端）：`gpt-4o-mini`、`text-embedding-3-small`
- 透過 Provider Factory 模式（`.env` 設定）無縫切換

### Webhook 處理流程

```
LINE Webhook → POST /api/v1/webhook
    ↓
X-Line-Signature 驗證（per-company channel_secret）
    ↓
依 destination 識別公司租戶
    ↓
FastAPI BackgroundTask（立即回傳 HTTP 200）
    ↓
Redis 冪等性檢查（processed_messages:{message_id}，TTL 24h）
    ↓
LangGraph AI Orchestrator
    ↓
意圖識別 → 功能路由（出勤 / 請假 / 知識庫 / 其他）
```

---

## 安全機制

- **Webhook 冪等性**：Redis 去重，避免重複處理（TTL=24h）
- **遞迴限制**：LangGraph 最多執行 10 步（請假對話限 6 步）
- **LLM 重試**：最多 3 次，指數退避（Exponential Backoff）
- **逾時保護**：LLM 呼叫最長 25 秒
- **Pydantic 結構化輸出**：意圖解析與請假資料皆以 Schema 驗證

---

## 專案結構

```
├── app/
│   ├── main.py                 # FastAPI 進入點
│   ├── core/                   # 設定、DB、Redis、AI 模型工廠
│   ├── api/v1/                 # API 路由（webhook、admin）
│   ├── models/                 # SQLAlchemy ORM
│   ├── schemas/                # Pydantic Schemas
│   ├── services/               # 商業邏輯
│   ├── ai/
│   │   ├── graph/              # LangGraph 狀態、節點、Builder
│   │   ├── agents/
│   │   ├── tools/
│   │   └── memory/
│   └── repositories/           # 資料庫操作層
├── migrations/                 # Alembic 資料庫版本
├── admin-portal/               # Vue 3 管理後台
├── liff-app/                   # Vue 3 LIFF 打卡 App
└── openspec/                   # OpenSpec 變更管理文件
```

---

## 快速開始

### 1. 啟動基礎設施（Docker）

```bash
# PostgreSQL (pgvector) + pgAdmin + Redis
docker-compose up -d
```

### 2. 後端

```bash
uv install
alembic upgrade head
uvicorn app.main:app --reload
```

### 3. 前端

```bash
# Admin Portal
cd admin-portal && npm install && npm run dev

# LIFF App
cd liff-app && npm install && npm run dev
```

### 4. 環境變數（`.env`）

```env
LLM_PROVIDER=ollama          # ollama | openai
LLM_MODEL=qwen2.5:14b
EMBEDDING_PROVIDER=ollama
EMBEDDING_MODEL=bge-m3
EMBEDDING_DIMENSIONS=1024
```

---

## 多租戶設計

所有業務資料表皆包含 `company_id` 欄位，確保各企業資料完全隔離。系統透過 LINE Webhook 的 `destination` 欄位（Bot User ID）對應 `company_line_channels` 資料表，自動識別請求所屬公司。
