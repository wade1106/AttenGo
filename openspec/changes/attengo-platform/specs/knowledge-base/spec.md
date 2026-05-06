## ADDED Requirements

### Requirement: 知識庫文件上傳
系統 SHALL 允許 admin 上傳 PDF、Word（.docx）、純文字（.txt）格式的文件至公司知識庫，每份文件以非同步方式完成切塊與向量化。

#### Scenario: 上傳有效文件
- **WHEN** admin 上傳 PDF / Word / TXT 文件（大小 <= 10MB）
- **THEN** 系統儲存文件記錄，非同步觸發切塊與 embedding pipeline，並回傳「處理中」狀態

#### Scenario: 文件超過大小限制
- **WHEN** admin 上傳文件超過 10MB
- **THEN** 系統拒絕上傳，回傳明確錯誤訊息

#### Scenario: 不支援的文件格式
- **WHEN** admin 上傳非 PDF / Word / TXT 格式的文件
- **THEN** 系統拒絕上傳，回傳支援格式清單

#### Scenario: 向量化完成
- **WHEN** embedding pipeline 處理完畢
- **THEN** 文件狀態更新為「就緒」，後台顯示文件已可用於問答

---

### Requirement: FAQ 條目手動維護
系統 SHALL 允許 admin 在後台手動新增、編輯、刪除 FAQ 條目，每筆條目包含問題與答案，儲存時自動產生 embedding。

#### Scenario: 新增 FAQ 條目
- **WHEN** admin 填入問題與答案並儲存
- **THEN** 系統建立 faq_item 記錄，自動產生問題的 embedding 向量，可立即用於問答檢索

#### Scenario: 刪除 FAQ 條目
- **WHEN** admin 刪除某條 FAQ
- **THEN** 系統移除 faq_item 記錄與對應 embedding，後續問答不再檢索到此條目

---

### Requirement: 知識庫多租戶隔離
系統 SHALL 確保每間公司的知識庫文件與 FAQ 完全隔離，問答檢索時僅在該公司的知識庫範圍內進行。

#### Scenario: 跨公司隔離
- **WHEN** 員工透過 LINE 提問
- **THEN** 系統僅在該員工所屬公司的 knowledge_chunks 與 faq_items 中進行向量搜尋，不得存取其他公司資料

---

### Requirement: LINE RAG 問答
系統 SHALL 在員工透過 LINE 發送非考勤相關訊息時，以 RAG 流程檢索公司知識庫並生成回答。

#### Scenario: 找到相關知識
- **WHEN** 員工提問，向量搜尋找到相似度足夠的段落（Top-K=5）
- **THEN** 系統將相關段落組成 Prompt，LLM 生成回答，並附上來源文件標題後回傳 LINE 訊息

#### Scenario: 找不到相關知識
- **WHEN** 向量搜尋未找到足夠相關的段落
- **THEN** 系統回傳「找不到相關資訊，請聯絡管理者」，不產生 LLM 幻覺回答

#### Scenario: 知識庫為空
- **WHEN** 公司尚未上傳任何文件或 FAQ
- **THEN** 系統回傳「知識庫尚未建立，請管理者上傳相關文件」

---

### Requirement: 後台知識庫管理介面
系統 SHALL 在 Admin Portal 提供知識庫管理頁面，供 admin 查看文件清單、上傳狀態、新增 FAQ，以及刪除文件。

#### Scenario: 查看文件清單
- **WHEN** admin 開啟知識庫管理頁面
- **THEN** 系統顯示該公司所有文件（名稱、格式、上傳時間、狀態：處理中 / 就緒 / 失敗）及 FAQ 條目清單

#### Scenario: 刪除文件
- **WHEN** admin 刪除某份文件
- **THEN** 系統移除 knowledge_document 記錄與所有對應的 knowledge_chunks（含 embedding），後續問答不再檢索

---

### Requirement: AI 模型可設定化
系統 SHALL 透過環境變數設定 LLM 與 Embedding 的 Provider 與模型，切換環境時不需修改程式碼。

#### Scenario: 使用 Ollama 本地模型
- **WHEN** 環境變數設定 LLM_PROVIDER=ollama、EMBEDDING_PROVIDER=ollama
- **THEN** 系統使用 Ollama 端點的指定模型進行推論與 embedding

#### Scenario: 使用 OpenAI 雲端模型
- **WHEN** 環境變數設定 LLM_PROVIDER=openai、EMBEDDING_PROVIDER=openai 且 OPENAI_API_KEY 已設定
- **THEN** 系統使用 OpenAI API 進行推論與 embedding

#### Scenario: Ollama 服務未啟動
- **WHEN** LLM_PROVIDER=ollama 但 Ollama 端點無法連線
- **THEN** 系統啟動時記錄 warning，相關 API 呼叫回傳 503