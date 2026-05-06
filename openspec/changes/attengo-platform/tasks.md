## 1. 專案基礎架構

- [x] 1.1 建立 FastAPI 專案目錄結構（app/core, api, models, schemas, services, ai, repositories, utils）
- [x] 1.2 設定 Docker Compose（PostgreSQL with pgvector + Redis + Ollama，FastAPI 本地以 uvicorn 執行）
- [x] 1.3 設定 .env 環境變數範本（DB、Redis、LINE、JWT、LLM_PROVIDER、LLM_MODEL、EMBEDDING_PROVIDER、EMBEDDING_MODEL、EMBEDDING_DIMENSIONS 等）
- [x] 1.4 設定 SQLAlchemy + Alembic（資料庫連線與 migration 骨架）
- [x] 1.5 設定 Redis 連線（app/core/redis.py）
- [x] 1.6 以 uv 初始化專案（`uv init`），建立 `pyproject.toml` 並加入所有依賴（fastapi, sqlalchemy, alembic, langchain, langgraph, langchain-ollama, langchain-openai, langchain-community, line-bot-sdk, redis, psycopg2, pgvector, python-jose, httpx, pypdf, python-docx）

## 2. 多租戶資料模型

- [x] 2.1 建立 companies 資料表 migration
- [x] 2.2 建立 company_line_channels 資料表 migration（line_bot_user_id, channel_id, channel_secret, channel_access_token, liff_id）
- [x] 2.3 建立 users 資料表 migration（company_id, line_user_id, role, department, title, is_active）
- [x] 2.4 建立 SQLAlchemy ORM models（Company, CompanyLineChannel, User）
- [x] 2.5 建立對應的 Pydantic schemas

## 3. LINE Webhook 接收

- [x] 3.1 實作 POST /api/v1/webhook 端點（app/api/v1/webhook.py）
- [x] 3.2 實作以 destination 欄位查詢對應公司的 company routing 邏輯
- [x] 3.3 實作 X-Line-Signature 動態驗證（依各公司 channel_secret）
- [x] 3.4 實作 LINE event 解析（message / follow / postback）
- [x] 3.5 撰寫 Webhook routing 單元測試

## 4. AI Orchestrator 骨架（LangGraph）

- [x] 4.1 定義 LangGraph 狀態結構（app/ai/graph/state.py）：company_id, line_user_id, message, intent, context
- [x] 4.2 實作 intent 判斷節點（app/ai/graph/nodes/intent_node.py）：keyword 優先 + LLM 備援
- [x] 4.3 實作 capability router 節點（app/ai/graph/nodes/router_node.py）
- [x] 4.4 組裝 LangGraph graph（app/ai/graph/builder.py）
- [x] 4.5 實作 Redis 對話狀態讀寫工具（app/ai/memory/short_memory.py）

## 5. Vue 3 Admin Portal 骨架

- [x] 5.1 建立 Vue 3 專案（Vite + Vue Router + Pinia）
- [x] 5.2 實作 JWT 登入頁面與 auth store（Pinia）
- [x] 5.3 實作路由守衛（未登入導向登入頁）
- [x] 5.4 實作 admin / manager 角色差異化路由
- [x] 5.5 建立後台基本 Layout（側邊欄導航）

## 6. LIFF Vue App 骨架

- [x] 6.1 建立 LIFF Vue App（獨立 Vite 專案或 Admin 同 monorepo 下的子應用）
- [x] 6.2 實作 liff.init() 初始化流程
- [x] 6.3 實作 LIFF Access Token 取得與送往後端驗證
- [x] 6.4 實作非 LINE 環境偵測與提示頁面

## 7. Agent 穩定性機制

- [x] 7.1 實作 Webhook 非同步處理（FastAPI BackgroundTask，端點立即回傳 200）
- [x] 7.2 實作 Redis 冪等檢查（processed_messages:{message_id}，TTL=24h）
- [x] 7.3 定義 LangGraph error_node：捕捉所有未處理例外，發送 fallback LINE 訊息並寫入 error log
- [x] 7.4 設定 LangGraph recursion_limit=10（主 graph）與 recursion_limit=6（請假對話 graph）
- [x] 7.5 實作 LLM retry wrapper（with_retry，stop_after_attempt=3，指數退避）
- [x] 7.6 設定 LLM timeout=25s（ChatOllama 與 ChatOpenAI 統一設定）
- [x] 7.7 定義 Structured Output Pydantic schema（IntentOutput、LeaveRequestData）

## 8. AI 模型設定化（Provider Factory）

- [x] 8.1 實作 `app/core/ai_config.py`：讀取 LLM_PROVIDER、EMBEDDING_PROVIDER、EMBEDDING_DIMENSIONS 等環境變數
- [x] 8.2 實作 `get_llm()` Factory：依 LLM_PROVIDER 回傳 `ChatOllama` 或 `ChatOpenAI`
- [x] 8.3 實作 `get_embeddings()` Factory：依 EMBEDDING_PROVIDER 回傳 `OllamaEmbeddings` 或 `OpenAIEmbeddings`
- [x] 8.4 實作 app 啟動時 Ollama 健康檢查（LLM_PROVIDER=ollama 時驗證端點可連線）
- [x] 8.5 建立 `.env.example`，包含三組環境設定範本（有顯卡 / 無顯卡 / 生產）

## 9. 考勤模組：資料模型

- [x] 9.1 建立 attendance_locations 資料表 migration（company_id, user_id nullable, lat, lng, radius_meters）
- [x] 9.2 建立 attendance_records 資料表 migration（company_id, user_id, event_type ENUM, source ENUM, lat, lng, is_valid_location）
- [x] 9.3 建立 approval_chains 與 approval_chain_steps 資料表 migration
- [x] 9.4 建立 leave_requests 資料表 migration（company_id, user_id, approver chain 關聯, current_step, status ENUM）
- [x] 9.5 建立 leave_approvals 資料表 migration（leave_request_id, step_order, approver_id, action, comment）
- [x] 9.6 建立對應 SQLAlchemy ORM models 與 Pydantic schemas

## 10. 考勤模組：LIFF 打卡

- [x] 10.1 實作 LIFF 打卡頁面（Vue）：根據當日最後事件動態顯示操作按鈕
- [x] 10.2 實作前端 GPS 取得（navigator.geolocation）與錯誤處理
- [x] 10.3 實作後端 POST /api/v1/attendance/check-in 端點
- [x] 10.4 實作 LIFF Token 驗證 → 取得 LINE User ID → 查詢員工
- [x] 10.5 實作 Haversine 地理圍欄計算工具（app/utils/geofence.py）
- [x] 10.6 實作打卡事件驗證與記錄寫入（is_valid_location 判定）
- [x] 10.7 撰寫 Haversine 計算單元測試

## 11. 考勤模組：後台管理

- [x] 11.1 實作員工管理 API（CRUD + LINE ID 欄位）
- [x] 11.2 實作打卡地點管理 API（CRUD，支援公司層級與個人層級）
- [x] 11.3 實作考勤記錄查詢 API（支援員工、日期範圍、事件類型篩選，admin/manager 權限過濾）
- [x] 11.4 建立後台員工管理頁面（Vue）
- [x] 11.5 建立後台打卡地點設定頁面（Vue，含地圖選點或座標輸入）
- [x] 11.6 建立後台考勤記錄查詢頁面（Vue，含異常標記顯示）

## 12. 考勤模組：請假申請對話流程

- [x] 12.1 實作 LangGraph 請假對話狀態機節點（COLLECT_DATES, COLLECT_TYPE, COLLECT_REASON, CONFIRMING）
- [x] 12.2 實作 Redis leave_flow 狀態讀寫（key: leave_flow:{company_id}:{line_user_id}，TTL 30 分鐘）
- [x] 12.3 實作假別 QuickReply 訊息（年假/病假/事假）
- [x] 12.4 實作請假確認摘要訊息與 Flex Message 確認按鈕
- [x] 12.5 實作 leave_request 建立與 PENDING 狀態寫入

## 13. 考勤模組：審批流程

- [x] 13.1 實作審批者查詢邏輯（依 step 的 approver_type 找到對應 user）
- [x] 13.2 實作發送 LINE 審批通知（含請假摘要 + 核准/駁回 Postback 按鈕）
- [x] 13.3 實作 Postback 事件處理（核准 → 推進下一層或最終核准；駁回 → 結案並通知員工）
- [x] 13.4 實作無審批鏈時的預設單層 manager 備援邏輯
- [x] 13.5 建立後台審批鏈設定頁面（Vue，步驟順序、指定使用者或角色）
- [x] 13.6 建立後台請假管理頁面（Vue，待審批清單 + 歷史記錄查詢）

## 14. 知識庫 RAG 模組：資料模型

- [x] 14.1 建立 knowledge_documents 資料表 migration（company_id, title, file_type, status ENUM, created_at）
- [x] 14.2 建立 knowledge_chunks 資料表 migration（document_id, company_id, content, embedding VECTOR(EMBEDDING_DIMENSIONS)）
- [x] 14.3 建立 faq_items 資料表 migration（company_id, question, answer, embedding VECTOR(EMBEDDING_DIMENSIONS)）
- [x] 14.4 建立對應 SQLAlchemy ORM models 與 Pydantic schemas
- [x] 14.5 建立 pgvector ivfflat 索引（knowledge_chunks + faq_items）

## 15. 知識庫 RAG 模組：文件上傳 Pipeline

- [x] 15.1 實作文件上傳 API（POST /api/v1/knowledge/documents，支援 PDF / DOCX / TXT，限制 10MB）
- [x] 15.2 實作文件解析（LangChain Document Loaders：PyPDFLoader / Docx2txtLoader / TextLoader）
- [x] 15.3 實作文字切塊（RecursiveCharacterTextSplitter，chunk_size=500, overlap=50）
- [x] 15.4 實作非同步 embedding pipeline（切塊 → get_embeddings() → 寫入 knowledge_chunks）
- [x] 15.5 實作文件刪除 API（含對應 knowledge_chunks 清除）

## 16. 知識庫 RAG 模組：FAQ 管理

- [x] 16.1 實作 FAQ CRUD API（GET / POST / PUT / DELETE /api/v1/knowledge/faqs）
- [x] 16.2 實作 FAQ 新增/更新時自動產生 embedding（get_embeddings()）
- [x] 16.3 實作 FAQ 刪除時清除 embedding

## 17. 知識庫 RAG 模組：LINE 問答

- [x] 17.1 實作 LangGraph FAQ 查詢節點（app/ai/graph/nodes/faq_node.py）
- [x] 17.2 實作向量相似度搜尋（Top-K=5，company_id 過濾，合併 chunks + faq_items 結果）
- [x] 17.3 實作 RAG Prompt 組裝（相關段落 + 使用者問題）
- [x] 17.4 實作找不到相關知識時的預設回應邏輯
- [x] 17.5 實作回答訊息附上來源文件標題

## 18. 知識庫 RAG 模組：後台管理介面

- [x] 18.1 建立後台知識庫管理頁面（Vue）：文件清單（含狀態）+ 上傳功能
- [x] 18.2 建立後台 FAQ 管理頁面（Vue）：FAQ 條目 CRUD
