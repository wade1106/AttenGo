## ADDED Requirements

### Requirement: 員工打卡地點設定
系統 SHALL 允許 admin 為公司設定一或多個允許打卡的地理位置，每個地點包含名稱、GPS 座標（緯度/經度）與允許半徑（公尺）。

#### Scenario: 新增打卡地點
- **WHEN** admin 在後台填入地點名稱、GPS 座標與半徑並儲存
- **THEN** 系統建立 attendance_location 記錄，與該公司關聯

#### Scenario: 設定個人專屬地點
- **WHEN** admin 為特定員工設定打卡地點（user_id 指定）
- **THEN** 該員工打卡時僅驗證其個人地點，不套用公司通用地點

---

### Requirement: LIFF 多事件打卡
系統 SHALL 透過 LIFF 頁面支援員工打卡，每次打卡為一個獨立事件，event_type 為 CHECK_IN、WORK_LEAVE、WORK_RETURN、CHECK_OUT 之一。LIFF 頁面根據當日最後一筆事件動態顯示可操作按鈕。

#### Scenario: 當日無打卡記錄
- **WHEN** 員工開啟 LIFF 打卡頁，當日尚無任何記錄
- **THEN** 頁面顯示「上班」按鈕（CHECK_IN）

#### Scenario: 已上班狀態
- **WHEN** 員工當日最後事件為 CHECK_IN 或 WORK_RETURN
- **THEN** 頁面顯示「外出」與「下班」按鈕

#### Scenario: 外出狀態
- **WHEN** 員工當日最後事件為 WORK_LEAVE
- **THEN** 頁面顯示「返回」按鈕（WORK_RETURN）

#### Scenario: 已下班
- **WHEN** 員工當日最後事件為 CHECK_OUT
- **THEN** 頁面顯示今日打卡摘要，不提供額外操作

---

### Requirement: GPS 地理圍欄驗證
系統 SHALL 在每次打卡時驗證員工的 GPS 座標是否在允許範圍內，使用 Haversine 公式計算球面距離。

#### Scenario: 座標在允許範圍內
- **WHEN** 員工 GPS 座標與任一允許地點的距離 <= 設定半徑
- **THEN** 系統記錄打卡事件，is_valid_location = true，LIFF 顯示成功

#### Scenario: 座標超出所有允許範圍
- **WHEN** 員工 GPS 座標與所有允許地點的距離均 > 設定半徑
- **THEN** 系統仍記錄打卡事件（is_valid_location = false），LIFF 顯示警告訊息，後台標記異常供管理者審查

#### Scenario: GPS 取得失敗
- **WHEN** 員工瀏覽器無法取得 GPS（拒絕授權等）
- **THEN** LIFF 顯示錯誤提示，要求開啟位置權限，不執行打卡

---

### Requirement: LIFF Token 身分驗證
系統 SHALL 以 LIFF Access Token 驗證打卡請求的員工身分，不允許未綁定 LINE ID 的員工打卡。

#### Scenario: 有效 LIFF Token
- **WHEN** 後端收到打卡請求，以 LIFF Token 呼叫 LINE API 取得 LINE User ID
- **THEN** 以 line_user_id + company_id 查詢員工，找到後繼續打卡流程

#### Scenario: LINE User ID 未綁定任何員工
- **WHEN** LINE User ID 在該公司找不到對應員工記錄
- **THEN** 回傳 403，LIFF 顯示「請聯絡管理者完成帳號設定」

---

### Requirement: 考勤記錄查詢
系統 SHALL 允許 admin 與 manager 在後台查詢員工考勤記錄，支援以員工、日期範圍、事件類型篩選。

#### Scenario: Admin 查詢全公司記錄
- **WHEN** admin 在後台選擇日期範圍並查詢
- **THEN** 系統回傳該公司所有員工在該期間的打卡事件清單

#### Scenario: Manager 查詢部門記錄
- **WHEN** manager 查詢考勤記錄
- **THEN** 系統只回傳該 manager 所屬部門的員工記錄

#### Scenario: 異常記錄標記
- **WHEN** 查詢結果包含 is_valid_location = false 的記錄
- **THEN** 後台以視覺標記（如顏色標示）區分異常打卡

---

### Requirement: 請假申請（LINE 對話流程）
系統 SHALL 透過 LINE 對話引導員工完成請假申請，對話狀態以 Redis 儲存，TTL 為 30 分鐘。

#### Scenario: 啟動請假流程
- **WHEN** 員工發送含「請假」關鍵字的訊息
- **THEN** 系統以 LINE 訊息詢問請假日期，對話狀態進入 COLLECT_DATES

#### Scenario: 完成所有資料收集
- **WHEN** 員工依序提供日期、假別、原因（可略）並確認
- **THEN** 系統建立 leave_request（status = PENDING），回傳 LINE 確認訊息，並通知第一層審批者

#### Scenario: 對話逾時（TTL 過期）
- **WHEN** 員工超過 30 分鐘未繼續對話
- **THEN** Redis 狀態自動清除，下次發訊時重新從頭開始，並告知使用者

---

### Requirement: 多層審批鏈設定
系統 SHALL 允許 admin 為公司建立審批鏈，設定每一層的審批者（指定使用者或角色）。

#### Scenario: 建立審批鏈
- **WHEN** admin 在後台建立審批鏈，加入多個步驟（step_order 遞增）
- **THEN** 系統儲存 approval_chain 與所有 approval_chain_steps

#### Scenario: 審批鏈未設定
- **WHEN** 公司未設定審批鏈
- **THEN** 系統採用預設單層審批，通知員工的直屬 manager

---

### Requirement: 審批推進與通知
系統 SHALL 在請假申請提交後，依審批鏈逐層推進，每層審批完成後自動通知下一層審批者，最終結果通知員工。

#### Scenario: 當前層審批者核准
- **WHEN** 審批者透過後台或 LINE Postback 點擊「核准」
- **THEN** 若有下一層，current_step 遞增並通知下一層審批者；若為最後一層，status 更新為 APPROVED 並通知員工

#### Scenario: 任一層審批者駁回
- **WHEN** 審批者點擊「駁回」並輸入原因
- **THEN** leave_request status 更新為 REJECTED，通知員工並附上駁回原因

#### Scenario: 審批者收到 LINE 通知
- **WHEN** 輪到某層審批者審批
- **THEN** 系統發送 LINE 訊息給該審批者，訊息包含請假摘要，並附有「核准」「駁回」Postback 快速回覆按鈕

---

### Requirement: 請假記錄後台管理
系統 SHALL 在後台提供請假記錄查詢介面，admin 可查看全公司，manager 可查看所屬部門。

#### Scenario: 查詢待審批請假
- **WHEN** admin 或 manager 開啟後台請假管理頁
- **THEN** 系統顯示 status = PENDING 且輪到該使用者審批的請假申請清單

#### Scenario: 查詢歷史請假記錄
- **WHEN** admin 以員工與日期範圍篩選
- **THEN** 系統回傳該條件下所有請假記錄，含審批歷程
