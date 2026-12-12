# Phase 4.2 進度：視覺減法與字體精修

> 開始：2026-12-11（Asia/Taipei）。範圍：只做減法與字體規範，延續 Design System V2，不重建網站、不改構圖與配色。
> 停止條件：完成後停止，等待使用者確認；不進入 Phase 5、不發布文章、不執行 git 或部署。

| 步驟 | 狀態 | 內容 |
|---|---|---|
| 0. 修改前紀錄 | 完成 | 19 張截圖（reports/evidence/phase4.2/before/）；最小字級稽核 font-audit-before（最小 7.88px，小於 10px 354 個） |
| 1. 自動化字級檢查 | 完成 | site_browser_test.py 新增 FONT_JS、font_audit()、ST-23；新增 scripts/site_font_audit.py |
| 2. 資訊密度審查與減法 | 完成 | 依 Primary／Secondary／Tertiary／Internal 逐頁整理：首頁、學習路線、文章、知識庫、搜尋、互動實驗、來源、側欄、頁尾、預覽提示 |
| 3. Typography V2.1 | 完成 | style.css 新增字級 token（--fs-min、--fs-nav、--fs-btn、--fs-diagram-min…）；移除等寬大寫眉標與大字距 |
| 4. 細節修正（第 8 項） | 完成 | 手機版首頁 MVC 流程圖改直式（Model Binding 圖也一併改直式）；副標統一為「從物件思維，到軟體架構。」（AGENTS.md、README）；複製按鈕 79.8 × 44px |
| 5. 第 1 輪截圖檢查 | 完成 | round1/：發現 Model Binding 寬版圖文字超出方框、關係圖分類標題被截斷、圖說內 inline code 11.18px → 已修正 |
| 6. 第 2 輪截圖檢查 | 完成 | round2/：發現手機直式 MVC 圖的步驟 3 與 5 標籤和連線重疊 → 已修正；來源頁「本站引用」仍顯示 K-… ID → 改為文章名稱 |
| 7. 測試 | 完成 | unittest 120 OK；validate PASS（errors 0、warnings 0）；site_browser_test PASS 23/23；字級稽核 after：最小 12px、小於 12px 0 個 |
| 8. 修改後紀錄 | 完成 | after/ 19 張＋4 張圖解特寫；compare/ 8 張並排 |
| 9. 文件 | 完成 | design-system.md（Part 0：V2.1）、decisions.md（P4.2-D1～D12）、AGENTS.md（§1 副標、§9 字級與資訊呈現）、README、wiki/log.md、phase4.2-report.md |

## 變更檔案

- scripts/build.py：首頁、學習路線、關係圖、知識庫、互動實驗、搜尋、來源、文章頁、程式碼說明、預覽提示、側欄、導覽名稱
- templates/assets/style.css：V2.1 字級 token 與元件；刪除不再使用的 pipeline、principles、lab-index 樣式
- templates/assets/app.js：搜尋結果不顯示概念頁 ID
- templates/page.html：頁尾減為三欄
- scripts/site_browser_test.py：ST-23（新增）；ST-05 由連結取得第一筆 ID；ST-16 在焦點離開頁面時停止並要求至少經過 10 個元素
- scripts/site_font_audit.py（新增）；scripts/site_screenshots.py、scripts/site_compare.py（加 phase 參數）
- tests/test_phase3_sync.py：區塊數斷言改為中繼資料列的新格式（同一組數字）
- AGENTS.md、README.md、decisions.md、reports/design-system.md、wiki/log.md

## 測試調整（不降低標準）

1. **test_phase3_sync.py**：原本檢查提示段中的「已驗證 1、示意 1」。區塊數移到中繼資料列後，改為檢查「已驗證 1 / 2（示意 1）」，仍然驗證相同的兩個數字。
2. **ST-05**：原本讀取第一筆結果的 `.sh-id`。概念頁不再顯示 ID，改由第一筆的連結取得文章 ID，條件（M04 第一筆為 M04）不變。
3. **ST-16**：原本固定按 40 次 Tab。首頁元素變少後，第 29 次 Tab 焦點離開頁面回到 `<body>`，被誤判為「沒有焦點樣式」。改為焦點回到 body 時停止，並新增條件「至少經過 10 個元素」；實測經過 28 個，全部有可見焦點。
