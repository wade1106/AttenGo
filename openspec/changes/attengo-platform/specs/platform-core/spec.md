## ADDED Requirements

### Requirement: 多租戶公司管理
系統 SHALL 支援多個獨立公司（tenant）共用同一套基礎設施，所有業務資料以 company_id 完全隔離。

#### Scenario: 建立公司
- **WHEN** 系統管理者建立新公司
- **THEN** 系統產生唯一 company_id，並建立對應的 company 記錄

#### Scenario: 資料隔離
- **WHEN** 任何 API 查詢業務資料
- **THEN** 查詢結果僅包含該 company_id 下的資料，不得跨租戶存取

---

### Requirement: LINE Channel 綁定
每間公司 SHALL 可綁定一個 LINE Official Account，儲存 channel_id、channel_secret、channel_access_token 與 LIFF ID。

#### Scenario: 綁定 LINE Channel
- **WHEN** 管理者在後台設定公司的 LINE Channel 資訊
- **THEN** 系統儲存該公司的 LINE 連線憑證，並可用於 Webhook 驗證與訊息發送

#### Scenario: 查詢 LINE Channel
- **WHEN** 系統收到 Webhook 請求，需識別所屬公司
- **THEN** 系統以 destination 欄位比對 line_bot_user_id，找到對應公司

---

### Requirement: LINE Webhook 接收與路由
系統 SHALL 提供單一 Webhook 端點，接收來自所有租戶 LINE Channel 的事件，並依 destination 欄位路由至對應公司的處理流程。

#### Scenario: 有效 Webhook 請求
- **WHEN** LINE 發送 POST 請求至 `/api/v1/webhook`，且 X-Line-Signature 驗證通過
- **THEN** 系統識別公司並將事件送入 AI Orchestrator 處理

#### Scenario: 無效簽名
- **WHEN** 收到 X-Line-Signature 驗證失敗的請求
- **THEN** 系統回傳 400，不處理任何事件

#### Scenario: 未知 destination
- **WHEN** destination 找不到對應的公司 LINE Channel
- **THEN** 系統回傳 400

---

### Requirement: 使用者管理（多角色）
系統 SHALL 支援三種使用者角色：admin（公司管理者）、manager（部門主管）、employee（員工）。

#### Scenario: 建立員工帳號
- **WHEN** admin 在後台建立員工資料，並填入員工的 LINE User ID
- **THEN** 系統建立 user 記錄，line_user_id 欄位與 LINE 帳號綁定

#### Scenario: 角色權限限制
- **WHEN** manager 登入後台
- **THEN** 系統只顯示其所屬部門的員工資料與考勤記錄

---

### Requirement: Admin Portal 認證（JWT）
系統 SHALL 對 Admin Portal 提供 JWT 認證機制，支援 admin 與 manager 角色登入。

#### Scenario: 登入成功
- **WHEN** 使用者以正確的帳號密碼登入
- **THEN** 系統發放 JWT token，前端儲存並附加於後續 API 請求的 Authorization header

#### Scenario: Token 過期
- **WHEN** 使用者請求帶有過期 JWT
- **THEN** 系統回傳 401，前端導向登入頁

---

### Requirement: LIFF 應用程式骨架
系統 SHALL 提供 LIFF Vue App 骨架，可在 LINE 內建瀏覽器中執行，並完成 `liff.init()` 初始化與 LIFF Token 取得。

#### Scenario: LIFF 初始化
- **WHEN** 使用者在 LINE 中開啟 LIFF 頁面
- **THEN** 系統完成 `liff.init()`，取得使用者 LINE 身分的 LIFF Access Token

#### Scenario: 非 LINE 環境存取
- **WHEN** 使用者在非 LINE 瀏覽器中開啟 LIFF URL
- **THEN** 系統顯示提示訊息，說明需在 LINE 中開啟

---

### Requirement: AI Orchestrator 骨架（LangGraph）
系統 SHALL 提供 LangGraph 骨架，包含 intent 判斷節點與 capability routing 節點，支援後續 Capability 模組的擴展接入。

#### Scenario: 已知 intent 路由
- **WHEN** 使用者訊息符合關鍵字規則（如「打卡」「請假」）
- **THEN** Orchestrator 直接路由至對應 Capability，不呼叫 LLM

#### Scenario: 未知 intent 備援
- **WHEN** 關鍵字比對無結果
- **THEN** Orchestrator 呼叫 LLM 分類，根據結果路由或回傳預設回應

---

### Requirement: Webhook 冪等處理
系統 SHALL 對每個 LINE message_id 進行冪等保護，相同訊息重複投遞時只處理一次。

#### Scenario: 首次收到訊息
- **WHEN** 系統收到 LINE Webhook，Redis 中無該 message_id 記錄
- **THEN** 系統以 message_id 為 key 寫入 Redis（TTL=24h），進行正常處理流程

#### Scenario: 重複投遞（LINE 重試）
- **WHEN** 系統收到相同 message_id 的 Webhook
- **THEN** 系統偵測到 Redis 中已有記錄，忽略本次請求，仍回傳 HTTP 200

---

### Requirement: Webhook 非同步處理
系統 SHALL 在收到 LINE Webhook 後立即回傳 HTTP 200，並以背景任務非同步執行 Agent 流程，確保在 LINE 30 秒限制內完成回應。

#### Scenario: Webhook 接收
- **WHEN** LINE 發送 Webhook 事件
- **THEN** FastAPI 端點立即回傳 HTTP 200，Agent 流程在 BackgroundTask 中非同步執行

---

### Requirement: Agent 錯誤安全降級
系統 SHALL 在 AI Agent 流程發生任何未預期錯誤時，向使用者發送 fallback LINE 訊息，確保使用者永遠能收到回應而非無聲失敗。

#### Scenario: Agent 執行發生例外
- **WHEN** LangGraph 執行過程中任何節點拋出未捕捉例外
- **THEN** 系統路由至 error_node，發送「抱歉，目前無法處理您的請求，請稍後再試。」，並寫入 error log

#### Scenario: 超過最大步驟限制
- **WHEN** LangGraph 執行步驟超過 recursion_limit（10 步）
- **THEN** 系統中止執行並路由至 error_node，回傳 fallback 訊息

#### Scenario: LLM 呼叫失敗（重試耗盡）
- **WHEN** LLM API 呼叫失敗，重試 3 次後仍無法取得回應
- **THEN** 系統路由至 error_node，回傳 fallback 訊息
