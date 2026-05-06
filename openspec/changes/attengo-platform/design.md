## Context

AttenGo 是以 LINE Messaging API 為前端核心的多租戶 AI 商務平台。目前程式碼庫尚不存在，本次 change 從零開始建立所有基礎架構。技術棧：Python FastAPI（後端，環境管理使用 uv）、LangChain + LangGraph（AI Orchestrator）、PostgreSQL + Redis（資料層）、Vue 3（Admin Portal + LIFF）、LINE Messaging API + LINE LIFF。

## Goals / Non-Goals

**Goals:**
- 多租戶 FastAPI 後端骨架（companies / users / LINE channels 資料表）
- LINE Webhook 接收、簽名驗證、company routing
- LangGraph AI Orchestrator 骨架（intent 判斷 + capability routing）
- Vue 3 Admin Portal（admin/manager 角色、JWT 認證）
- LIFF Vue App 骨架
- 考勤模組：LIFF 多事件打卡（GPS 地理圍欄）、請假申請對話流程（LangGraph 狀態機）、多層審批鏈、後台管理介面
- 知識庫 RAG 客服模組：文件上傳與 FAQ 管理、向量化 Pipeline、員工透過 LINE 以 RAG 問答公司內部知識

**Non-Goals:**
- LINE Rich Menu 依角色差異化設定（初期統一單一選單）
- CRM / 訂單等其他 Capability 模組（未來擴展）
- LINE ID 自動綁定（如 QR Code 掃描）— 初期由管理者手動輸入

## Decisions

### 1. Webhook 多租戶路由：以 destination 欄位識別公司

LINE Webhook body 包含 `destination`（Bot 的 LINE User ID）。以此欄位對應 `company_line_channels.line_bot_user_id` 來識別租戶。

- **採用理由**：單一端點 `POST /api/v1/webhook` 統一管理，URL 不暴露 company_id，LINE 側設定簡單
- **替代方案**：`/webhook/{company_id}` 路徑方式 → URL 管理複雜，LINE 端需為每個租戶設定不同 webhook URL

### 2. 打卡 UX：LIFF 嵌入 Vue 頁面

打卡透過 LIFF（LINE Front-end Framework）開啟 Vue 頁面，用 `navigator.geolocation` 取得 GPS，再將 `liff.getAccessToken()` 取得的 LIFF Token 送往後端驗證身分。

- **採用理由**：GPS 取得在 LINE 內建瀏覽器中完整支援，LIFF Token 可安全驗證 LINE 身分，UX 流暢
- **替代方案**：純訊息對話式打卡 → 無法在對話中取得 GPS，使用者體驗繁瑣

### 3. 打卡事件：event_type ENUM 多事件串流

為支援一天多次外出/返回，打卡以事件串流記錄，而非成對的上下班狀態。

```
event_type: CHECK_IN | WORK_LEAVE | WORK_RETURN | CHECK_OUT
```

LIFF 頁面讀取當日最後一筆 event，動態決定顯示哪個按鈕。

合法狀態轉移：`CHECK_IN → WORK_LEAVE → WORK_RETURN → ... → CHECK_OUT`

- **採用理由**：支援任意次數外出/返回，事件日誌便於追蹤與稽核

### 4. GPS 地理圍欄：Haversine 距離計算

```
distance = haversine(user_lat, user_lng, location.lat, location.lng)
is_valid = distance <= location.radius_meters
```

打卡地點（`attendance_locations`）可設定為公司層級或個人層級，多個地點中符合任一即視為有效。

### 5. 多層審批鏈：資料表設定型

承認層數不固定，每間公司透過 `approval_chains` + `approval_chain_steps` 自行設定。

```
approval_chain_steps.approver_type: SPECIFIC_USER | ROLE
```

- `SPECIFIC_USER`：指定特定 user_id
- `ROLE`：`manager` 或 `hr` 角色的使用者皆可審批

每次審批通過後，`leave_requests.current_step` 遞增，系統自動通知下一層審批者。

### 6. 請假對話流程：Redis + LangGraph 狀態機

```
Redis key: leave_flow:{company_id}:{line_user_id}
TTL: 30 分鐘
State: IDLE | COLLECT_DATES | COLLECT_TYPE | COLLECT_REASON | CONFIRMING | SUBMITTED
```

- **採用理由**：對話中間狀態存 Redis 比寫入 PostgreSQL 更輕量，TTL 自動清理過期對話

### 7. Intent 判斷：關鍵字優先 + LLM 備援

```
1. Keyword/Regex 快速比對（低延遲）
   "打卡" → CHECK_IN_INTENT
   "請假" → LEAVE_REQUEST_INTENT
2. 無法比對 → LLM 分類（備援）
```

- **採用理由**：打卡與請假為高頻固定模式，關鍵字已足夠，未知輸入才呼叫 LLM 以降低成本與延遲

### 8. Admin Portal 認證：JWT（HS256）

後台使用 `python-jose` 產生 JWT。LIFF 端以 `liff.getAccessToken()` 取得 LIFF Token，後端透過 LINE API 驗證後取得 LINE User ID。

### 9. 多租戶設計：所有資料表加入 company_id

所有業務資料表皆包含必填的 `company_id` 欄位，所有查詢必須以 `company_id` 過濾。

### 10. RAG 向量儲存：pgvector（PostgreSQL 擴充）

知識庫文件的 embedding 向量以 pgvector 擴充儲存在 PostgreSQL，不額外引入向量資料庫服務。

```
knowledge_documents 資料表
  id, company_id, title, file_type, source_url, created_at

knowledge_chunks 資料表（pgvector）
  id, document_id, company_id, content, embedding VECTOR(1024)
  → CREATE INDEX ON knowledge_chunks USING ivfflat (embedding vector_cosine_ops)

faq_items 資料表
  id, company_id, question, answer, embedding VECTOR(1024)
```

向量維度設為 1024 以配合預設 embedding 模型 `bge-m3`。若切換至 OpenAI `text-embedding-3-small`（1536 維），需重建索引並重新 embedding。

- **採用理由**：維持單一資料庫服務，多租戶 company_id 過濾天然整合，MVP 規模下效能足夠
- **替代方案**：Chroma / Qdrant 等專用向量 DB → 增加服務複雜度，初期無明顯效能優勢

### 11. RAG Pipeline：文件切塊 + Embedding + 檢索生成

```
文件上傳流程：
  Admin 上傳 PDF/Word/TXT
      │
      ▼
  文件解析（LangChain Document Loaders）
      │
      ▼
  文字切塊（RecursiveCharacterTextSplitter，chunk_size=500, overlap=50）
      │
      ▼
  Embedding（可設定，預設 bge-m3 via Ollama）
      │
      ▼
  寫入 knowledge_chunks（pgvector）

問答檢索流程：
  員工 LINE 提問
      │
      ▼
  Intent → FAQ_QUERY
      │
      ▼
  問題 Embedding → 相似度搜尋（Top-K=5，company_id 過濾）
      │
      ▼
  取回相關段落 → 組成 Prompt → LLM 生成回答
      │
      ▼
  回傳 LINE 訊息（含來源文件標題）
```

- **預設 Embedding 模型**：`bge-m3`（1024 維，via Ollama）— 中文支援最佳
- **預設 LLM**：`qwen2.5:14b`（via Ollama）— 繁體中文品質最佳
- **Top-K**：預設取前 5 個最相似段落

### 12. AI 模型可設定化：Provider Factory 模式

系統透過 `.env` 環境變數控制 LLM 與 Embedding 的 Provider 與模型，切換環境時只需修改設定檔，不需改動程式碼。

```
# .env 設定範例（三種環境切換）

# ── 本地測試（有顯卡，RTX 5060 Ti 16GB）──
# LLM_PROVIDER=ollama
# LLM_MODEL=qwen2.5:14b
# EMBEDDING_PROVIDER=ollama
# EMBEDDING_MODEL=bge-m3
# EMBEDDING_DIMENSIONS=1024

# ── 本地測試（無顯卡，CPU 執行）──
# LLM_PROVIDER=ollama
# LLM_MODEL=qwen2.5:3b
# EMBEDDING_PROVIDER=ollama
# EMBEDDING_MODEL=nomic-embed-text
# EMBEDDING_DIMENSIONS=768

# ── 雲端生產 ──
# LLM_PROVIDER=openai
# LLM_MODEL=gpt-4o-mini
# EMBEDDING_PROVIDER=openai
# EMBEDDING_MODEL=text-embedding-3-small
# EMBEDDING_DIMENSIONS=1536
# OPENAI_API_KEY=sk-...

# 共用設定
LLM_PROVIDER=ollama
LLM_MODEL=qwen2.5:14b
LLM_BASE_URL=http://localhost:11434
EMBEDDING_PROVIDER=ollama
EMBEDDING_MODEL=bge-m3
EMBEDDING_BASE_URL=http://localhost:11434
EMBEDDING_DIMENSIONS=1024
OPENAI_API_KEY=
```

`app/core/ai_config.py` 實作 Provider Factory，依環境變數回傳對應的 LangChain LLM 與 Embeddings 物件：

```
get_llm()       → ChatOllama | ChatOpenAI
get_embeddings() → OllamaEmbeddings | OpenAIEmbeddings
```

全系統統一透過此 Factory 取得模型，不直接 import 特定 Provider。

| 環境 | LLM | Embedding | 備註 |
|---|---|---|---|
| 本地測試（有顯卡）| `ollama / qwen2.5:14b` | `ollama / bge-m3` | RTX 5060 Ti 16GB，EMBEDDING_DIMENSIONS=1024 |
| 本地測試（無顯卡）| `ollama / qwen2.5:3b` | `ollama / nomic-embed-text` | CPU 執行，EMBEDDING_DIMENSIONS=768 |
| 雲端生產 | `openai / gpt-4o-mini` | `openai / text-embedding-3-small` | EMBEDDING_DIMENSIONS=1536 |

### 13. AI Agent 穩定性設計

Agent 執行涉及外部 LLM 呼叫、狀態機流程、資料庫操作，需要多層防護確保任何失敗都能安全降級，使用者永遠能收到回應。

**Layer 1：Webhook 非同步 + 冪等**

LINE 要求 30 秒內回傳 HTTP 200，且可能重送相同 webhook。

```
收到 Webhook
    ├─ 立即回傳 200（FastAPI BackgroundTask）
    └─ 背景執行：
         檢查 Redis processed_messages:{message_id}
           已存在 → 跳過（冪等保護）
           不存在 → 設定 TTL=24h → 進入 Agent 流程
```

**Layer 2：LangGraph 安全邊界**

```python
graph.invoke(state, config={"recursion_limit": 10})
```

- 所有 graph 定義統一的 `error_node`，任何未捕捉例外路由至此
- `error_node` 發送使用者友善的 fallback LINE 訊息並寫入 error log
- 對話狀態機（請假流程）設定獨立的 `recursion_limit=6`

**Layer 3：LLM 呼叫 Retry + Timeout**

```python
# LangChain 內建 retry wrapper
llm = get_llm().with_retry(stop_after_attempt=3, wait_exponential_jitter=True)

# Timeout（低於 LINE 30s 上限）
ChatOllama(timeout=25)
ChatOpenAI(timeout=25)
```

**Layer 4：Structured Output 防 parse error**

Tool call 輸出以 Pydantic schema 驗證，避免 LLM 輸出格式錯誤：

```python
llm.with_structured_output(IntentOutput)   # 強制結構化 intent 輸出
llm.with_structured_output(LeaveRequest)   # 強制結構化請假資料
```

**完整執行流程（含安全機制）**

```
LINE Webhook → 立即 200（BackgroundTask）
                    │
                    ▼
              冪等檢查（Redis）
                    │
                    ▼
         LangGraph.invoke(recursion_limit=10)
                    │
              ┌─────┴──────┐
           正常路徑       任何例外
              │               │
         回傳結果        error_node
                              │
                     fallback LINE 訊息
                     + error log 寫入
```

## Risks / Trade-offs

- **[Risk] Ollama 服務未啟動時 LLM/Embedding 呼叫失敗** → Mitigation：app 啟動時健康檢查 Ollama 端點，失敗記錄 warning；API 呼叫失敗回傳 503
- **[Risk] 切換 Embedding Provider 時向量維度不同** → Mitigation：`EMBEDDING_DIMENSIONS` 統一控制欄位維度；切換 provider 需重跑 migration 並重新向量化所有文件，README 明確記載操作步驟
- **[Risk] Embedding 費用隨文件量成長（OpenAI 時）** → Mitigation：文件上傳時非同步處理，僅在新增/更新時觸發 embedding
- **[Risk] RAG 向量搜尋結果品質不佳（幻覺）** → Mitigation：Prompt 明確限制 LLM 只根據檢索結果回答，無相關資料時回覆固定訊息
- **[Risk] 大型文件解析失敗** → Mitigation：單檔上限 10MB，不支援格式回傳明確錯誤
- **[Risk] LIFF GPS 取得失敗** → Mitigation：LIFF 內顯示明確錯誤提示，要求開啟位置權限
- **[Risk] LINE Token 驗證依賴外部 API** → Mitigation：呼叫 LINE `/v2/profile` 設定 timeout，驗證失敗回傳 401
- **[Risk] 多租戶 Webhook 簽名驗證** → Mitigation：從 destination 動態查詢 channel_secret；查無對應租戶時回傳 400
- **[Risk] LINE Webhook 重送導致重複處理** → Mitigation：Redis message_id 冪等檢查，TTL=24h
- **[Risk] LangGraph 進入無限迴圈** → Mitigation：recursion_limit=10，超限路由至 error_node
- **[Risk] LLM 回應逾時（本地模型可能較慢）** → Mitigation：timeout=25s，Retry 最多 3 次，失敗後 fallback LINE 訊息
- **[Risk] LangGraph 對話狀態因 TTL 過期遺失** → Mitigation：TTL 到期回到 IDLE，向使用者發送提示重新開始
- **[Risk] 審批鏈未設定** → Mitigation：無設定時預設單層，通知員工的直屬 manager

## Open Questions

- LIFF App 是否每個租戶需要獨立 LIFF ID（白標需求）？初期採單一 LIFF App + `?company_id=xxx` 參數傳遞，白標為未來規劃
- 請假類型（年假/病假/事假）是否允許公司自訂？初期為系統固定值，後續擴展為公司可自訂