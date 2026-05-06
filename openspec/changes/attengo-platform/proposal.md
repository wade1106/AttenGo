## Why

企業需要一套以 LINE 為前端核心、可持續擴展的 AI 商務平台，而非功能固定的單一 Bot。本次 change 建立整個平台的多租戶骨架，並在骨架之上交付第一個完整的業務能力模組——考勤管理，作為後續能力擴展的基礎範本。

## What Changes

- 建立 FastAPI 後端骨架，包含多租戶 company 架構、LINE Webhook 接收與 company routing、JWT 認證
- 建立 LangGraph AI Orchestrator 骨架，支援 intent 判斷與 capability routing
- 建立 Vue 3 Admin Portal 骨架，支援 admin / manager 角色登入與路由守衛
- 建立 LIFF Vue App 骨架，支援 LINE 前端嵌入頁面
- 交付考勤模組（Attendance Capability）：
  - 員工管理（含 LINE ID 綁定）
  - 打卡地點設定（地理圍欄）
  - LIFF 多事件打卡（上班 / 外出 / 返回 / 下班）與 GPS 驗證
  - 請假申請對話流程（LangGraph 狀態機）
  - 多層審批鏈設定與審批推進邏輯
  - 後台考勤記錄查詢、請假管理
- 交付知識庫與 RAG 客服模組（Knowledge Base Capability）：
  - 管理者上傳文件（PDF / Word / 純文字）與手動維護 FAQ 條目
  - 文件向量化 Pipeline（embedding 寫入 pgvector）
  - 員工透過 LINE 提問，AI Agent 以 RAG 檢索知識庫並生成回答
  - 後台知識庫管理介面

## Capabilities

### New Capabilities

- `platform-core`: 多租戶平台骨架，涵蓋 company、user、LINE channel 管理、Webhook routing、JWT 認證、LangGraph orchestrator 骨架、Vue Admin 骨架、LIFF 骨架
- `attendance`: 考勤能力模組，涵蓋打卡（多事件、GPS 地理圍欄、LIFF）、請假申請（LINE 對話流程）、多層審批鏈、後台管理介面
- `knowledge-base`: 知識庫與 RAG 客服模組，涵蓋文件上傳、FAQ 管理、向量化 Pipeline（pgvector）、LINE RAG 問答、後台知識庫管理介面

### Modified Capabilities

（無，初始建置）

## Impact

- **新增依賴**：後端以 `uv` 管理，`pyproject.toml` 包含 `fastapi`, `sqlalchemy`, `alembic`, `langchain`, `langgraph`, `langchain-ollama`, `langchain-openai`, `line-bot-sdk`, `redis`, `psycopg2`, `pgvector`, `python-jose`, `pypdf`, `python-docx`；前端：`vue 3`, `vue-router`, `pinia`, `@line/liff`
- **資料庫**：全新 PostgreSQL schema，所有資料表含 `company_id` 多租戶欄位；啟用 pgvector 擴充功能以支援向量儲存
- **LINE 設定**：每個租戶需要獨立的 LINE Official Account 與 LIFF App
- **基礎設施**：Docker Compose（PostgreSQL with pgvector + Redis + Ollama）；FastAPI 本地以 uvicorn 執行
- **AI 模型**：透過 `.env` 設定切換，預設使用 Ollama 本地模型，生產環境可切換至 OpenAI