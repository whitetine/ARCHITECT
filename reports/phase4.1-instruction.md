# Phase 4.1 指令摘要（UI/UX Design Refinement，2026-12-10）

> 使用者原始指令的重點整理，供中斷後恢復工作使用。完整原文見當次對話。

## 背景：人工驗收結果
- FAIL：首頁視覺風格、專業技術文件的設計感、教學文章文字大小與間距、程式碼高亮呈現、學習路線的呈現方式。
- PASS：左側章節導覽、搜尋功能、深淺色模式、手機版版面。
- FAIL 指「未通過設計驗收」，不代表功能失效。暫停 Phase 5，先做 Phase 4.1。

## 1. 原則
UI/UX 視覺重構，不重建專案。保留以下項目：
- 37 篇文章、LLM Wiki 流程
- 搜尋、深淺色模式、左側導覽、手機版功能
- 既有測試與標準、GitHub Pages 相容、發布狀態、技術驗證紀錄

不得為了視覺設計刪除已完成的功能。

## 2. 方向
Premium Minimalism × Swiss Technical Editorial × Visual Learning。
- 參考：Linear、Stripe Docs、Vercel、瑞士平面設計、Python Tutor 和 Brilliant。只作研究，不得複製品牌或程式碼。
- 避免：
  - 過度依賴卡片
  - 重複的狀態標籤
  - 所有區塊相同權重
  - 字太小
  - 過多邊框
  - 不自然的大片空白
  - 孤立的最後一張卡片
  - 無意義的格線
  - 只換配色

## 3. Design System V2
- 色票：
  - Obsidian #0C1018、Surface #151D2A、Structure #303B4B
  - Ink White #EDF1F7、Muted #A0AEC0、Periwinkle #A9BCFA
  - Model #88B5EE、View #84D6C0、Controller #BAAAFA
- 色票可依可及性調整。淺色模式不得只是機械式反轉。
- 字級：
  - 正文 16–17px，中文行高 1.8–1.9
  - H1 36–44px（Hero 可更大），H2 24–28px
  - 程式碼 14–15px
  - 使用響應式字級

## 4. 首頁
- Hero：
  - 標題 "From Objects to Architecture."，副標「從物件思維，到軟體架構。」
  - 簡短說明網站的教學價值
  - 主要 CTA「開始學習」；次要 CTA 為互動實驗或知識庫
  - 自製 MVC SVG 圖解
- Learning Journey 五階段：
  - 01 Object-Oriented Programming
  - 02 Web Foundations
  - 03 MVC Architecture
  - 04 Data Access
  - 05 Architecture Comparison & Practice

  不在首頁排列全部文章卡片。
- Interactive Learning：未實作的標示規劃中，不得使用假按鈕。
- Knowledge Base：介紹 LLM Wiki、概念頁、跨頁關聯、來源驗證。
- Footer：網站資訊、技術版本、來源、專案資訊。

## 5. 學習路線頁
- 改成具章節感的 Learning Journey：
  - 大型階段編號、中英標題、精簡介紹
  - 縱向旅程，單元用精緻清單，避免固定四欄
- 預留 Phase 5 學習進度與完成狀態的位置。
- 保留依 curriculum.yaml 產生的真實先修關係圖與替代表格。
- 區分閱讀順序與先修依賴。

## 6. 文章頁
- 保留左側章節導覽。
- 調整：
  - 正文寬度、字級與行高、段落間距、標題層級
  - Breadcrumb、版本資訊、本頁目錄
  - 圖解、常見錯誤、練習與解答
  - 引用、上一章／下一章
- 程式碼高亮：重新檢查對比與語意區分，色彩較克制。保留語言、檔名、行號、複製與驗證狀態。
- 新圖解必須符合 Wiki 已審查的內容，不得畫錯 MVC 資料流向。

## 7. 降低雜訊
- 評估把「已審查、待發布」整合為預覽站的全域提示。
- 文章頁保留必要的驗證狀態；不得隱藏限制，也不得讓草稿看起來像已發布。
- 減少邊框、徽章、分隔線與背景框。

## 8. 四輪迭代（每輪都用 Playwright 截圖並實際檢視）
1. 首頁與學習路線
2. 文章與程式碼
3. 知識庫、搜尋、來源、Lab 的一致性
4. 深淺色、手機、平板、可及性

## 9. 測試
重跑以下全部項目，不得降低標準：
- unittest、Playwright 網站測試、validate
- 正式站與預覽站隔離、子路徑
- 手機與平板、鍵盤、搜尋、深淺色、複製、水平溢位、對比

前後比較截圖至少 8 張：
1. 首頁全頁
2. 學習路線
3. M04 文章
4. 程式碼區塊
5. 知識庫
6. 手機首頁
7. 手機文章
8. 淺色首頁

## 10. 交付與停止
- reports/phase4.1-progress.md：記錄每輪修改。
- reports/design-system.md：保留 V1 並記錄 V2 的差異。
- reports/phase4.1-report.md 須包含：
  - 原本的問題、修改策略、V2 設計系統
  - 前後對照、截圖、測試結果
  - 未解決的問題、預覽網址
- 完成後停止，不得進入 Phase 5、不得發布文章、不得執行 git init、commit、push 或部署。
