# Phase 4 指令摘錄（2026-12-09 使用者提供；供中斷後恢復工作）

接受 Phase 3（14 PASS、2 PARTIAL、0 FAIL）。授權 Phase 4：網站 UI/UX 設計與開發。延續目前專案，不得重建網站或知識庫。

- Task 0：reports/phase4-progress.md，每完成主要 Task 即更新（已完成／未完成、修改檔案、指令、測試結果、Blocker、下一步）；不得把未完成標為完成。
- Task 1：保留 36 篇 reviewed（不得改 published）；K-coupling-cohesion 補可靠可追溯的軟體工程來源（Ingest/Absorb）並重審；[NonAction] 實際執行測試；Controller 無無參數建構子時預設 Controller Factory 行為測試；EDMX、Migrations 維持文件驗證、不得宣稱已操作；檢查 Bind Include／OwnerId 驗證／EntityState.Modified 說明限定於本案例與實測條件；安裝專案獨立 Playwright，完成瀏覽器測試：guestbook.js 實際操作、fetch 遇 302、PRG 後重新整理是否重送 POST、PartialView AJAX 載入；更新報告、證據、文章狀態。環境限制時記錄真實結果，不阻擋網站開發。
- Task 2：Design System。Modern Technical Editorial × Engineering Blueprint；參考 Stripe Docs、Vite Docs、Python Tutor、Obsidian 的資訊呈現但不得複製品牌素材。名稱 ARCHITECT；標語 From Objects to Architecture.；中文副標 從物件思維到 Web 架構。色票 Midnight #101827、Paper #F8FAFC、Slate #334155、Model #60A5FA、View #34D399、Controller #A78BFA（可為可及性調整）。細格線、藍圖、節點連線；留白與字級階層；等寬程式碼字體；深淺色各自確認；避免大量漸層、玻璃擬態、過度圓角、無意義裝飾；不以外部圖片為必要元素；自製 SVG；不依賴外部 CDN。CSS tokens（色彩、間距、字體、邊框、圓角、陰影、動畫、斷點），記錄於 reports/design-system.md。
- Task 3：首頁含品牌與導覽、Hero、主標語、教學目的、MVC SVG 示意圖、開始學習與探索知識庫入口、可點擊學習路線、單元分類、知識庫統計（由資料生成，不得硬編碼）、Interactive Lab 入口、LLM Wiki 介紹、Footer 與 GitHub 資訊。
- Task 4：文章三欄（左：章節樹、學習路線、目前高亮、分類展開收合；中：Breadcrumb、標題、版本標籤、學習目標、正文、程式碼、圖解、誤解、練習、來源、相關、上下章；右：本頁目錄、捲動高亮、返回頁首）。手機：抽屜選單、可收合目錄、程式碼水平捲動、無整頁水平溢位、可觸控。特別檢查 M04、P01。內容仍由 Wiki 生成。
- Task 5：程式碼語言標籤、語法高亮、複製、行號（必要時）、水平捲動、驗證狀態；區分已編譯/執行、有官方依據的示意、不可獨立執行片段、未驗證；不得移除驗證標記。
- Task 6：bigram 靜態搜尋：標題、中英術語、摘要、正文、關鍵字、單元 ID、概念頁。測試詞：MVC、物件導向、封裝、Controller、Model Binding、資料庫、DbContext、Entity Framework、PartialView、RedirectToAction、UpdateData、M04。結果顯示標題、分類、命中片段、連結；處理無結果、空白、特殊符號、大小寫。正式站索引不得含未發布文章；預覽站可搜尋全部。
- Task 7：依 curriculum.yaml 實際先修關係呈現學習路線（OOP → Web → MVC → Data Access → Comparison → Practice 只是主線）；知識庫頁：分類瀏覽、概念搜尋、相關文章、Backlinks、來源關聯；知識圖譜只做資料與入口（Phase 5）。
- Task 8：深淺色切換＋localStorage＋系統偏好；響應式導覽；章節樹收合；本頁目錄；目前章節高亮；上下章；Breadcrumb；搜尋快捷鍵；程式碼複製；返回頁首；reduced-motion；空狀態與錯誤狀態。不得有假按鈕；Phase 5 功能標「規劃中」。
- Task 9：Interactive Lab 首頁與統一規格（8 個實驗：Class & Object Sandbox、Encapsulation Sandbox、MVC Request Flow、Model Binding Simulator、EF6 Change Tracking Visualizer、Guestbook CRUD Simulator、Knowledge Graph、Visual Debugger）；只規劃共用元件、版面、資料格式、入口；明確區分 JS 模擬與真實 C#。
- Task 10：維持 raw → sources/notes → wiki → build → HTML；內容、先修、統計、來源、驗證狀態、搜尋索引皆由資料生成；可重複建置、子路徑相容、深層頁可重新整理、無後端、不洩漏 raw/、本機路徑、使用者名稱、機密；正式與預覽隔離。
- Task 11：Playwright 實際瀏覽器，viewport 1920×1080、1440×900、768×1024、390×844；測試首頁、文章、長文、搜尋、章節導覽、深淺色、手機選單、複製、目錄跳轉、相關文章、來源頁、鍵盤、焦點、對比、reduced-motion、console error、失效連結、水平溢位、子路徑。WCAG 2.1 AA 為目標，不得宣稱自動化即完全符合。截圖：首頁、章節頁、手機、深淺色，存於 reports/evidence/。
- Task 12：全部測試、validate、重建兩站；正式站不得含未核准文章；reports/phase4-report.md 含 14 項（完成 Task、Phase 3 遺留處理、設計系統、檔案、頁面清單、功能狀態、瀏覽器測試、桌機/手機截圖、深淺色截圖、已知 UI/UX 問題、可及性與限制、效能、預覽啟動、Phase 5 建議）。
- 限制：不得重建專案、提前發布、進入 Phase 5、git init/commit/push/部署。完成後停止。
