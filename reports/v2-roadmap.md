# ARCHITECT V2.0 路線圖（2026-12-14）

每一階段都要等使用者核准才開始。

**標記說明：**
- ✅ 已完成（並註明驗證位置）
- 🟨 已設計，尚未實作
- ⏸ 待核准
- ⬜ 尚未開始

## 已完成

| 階段 | 內容 | 驗證 |
|---|---|---|
| V1.0 Beta | 37 篇文章、五冊互動書本、GitHub Pages | 線上 10/10 |
| 5.1B | ASP.NET Core 10 API、Managed Identity 連 Azure SQL | Azure 實測（SELECT 1） |
| 5.0 | 多章節 registry（Chapter → Volume → Lesson → Concept），正式站輸出不變 | 本機：unittest 139、browser 25/25；第二章節 fixture 只在測試中建置 |
| 5.1C（設計＋本機） | 14 張表、Migration、審查用 SQL、Runtime 最小權限、刪除流程、後端 CI | 本機 LocalDB 10 項整合測試；GitHub Actions CI 通過；**未套用到 Azure** |
| 5.5 Visual Debugger（develop） | 8 個資料驅動的逐步實驗，與 C# 範例的執行證據比對 | unittest、validate、VD-01～14；等待使用者驗收；**未合併 main** |
| 5.7 Knowledge Graph（develop） | 由 Wiki 推導的關聯圖（SVG），含文字版關聯清單 | unittest、validate、KG-01～15；等待使用者驗收；**未合併 main** |
| 5.5R／5.7R 人工驗收改善（develop） | 第一次人工驗收：VD 3/8、KG 1/8。VD 依主題的主要視覺化與逐步變化；KG 改為焦點／學習路徑／全覽 | unittest 197、validate、VD 14、KG 17、UX 12、site 25、dotnet 34；**等待第二次人工驗收**；未合併 main |
| Compact Editorial UI（develop） | 全站介面減法與資訊密度（CE-D1～D7） | site 25、feature 43、dotnet 34；已推送 develop |
| Obsidian-inspired KG＋閱讀容器與字級（develop） | KG 改為全域／局部／學習路徑、d3-force 力導向（OG-D1～D10）；Reading／Browse／Wide 容器、正文 17–18px（UI-D1～D5）；報告 obsidian-graph-redesign.md | 見 wiki/log.md 2026-12-15 條目；**等待人工驗收**；未合併 main、未更新 Pages |

## 待核准（下一步）

| 編號 | 項目 | 內容 | 費用 |
|---|---|---|---|
| ⏸ A | 防火牆收斂 | 使用者已選定選項 A（IL-D3）；補 18 條 possible IP 規則 → 測試 → 移除 AllowAllWindowsAzureIps。2026-12-14 重查差異未變，指令與復原見 azure-firewall-review.md §7；**實際變更仍待核准** | 免費 |
| ⏸ B | 會員方案 | 原則上接受 GitHub／Microsoft 登入（IL-D1）；開發前完成架構審查（auth-review-scope.md） | 免費（GitHub OAuth App 免費） |
| ⏸ C | 套用 Schema | 延到第一個需要會員資料的功能（IL-D2） | 免費額度內 |
| ✅ D | 自動暫停延遲 | 已釐清（IL-D4）：免費方案文件寫明固定 15 分鐘、不能變更；資源欄位 60 是一般 Serverless 預設值。不提出變更（azure-firewall-review.md §8） | — |
| ✅ E | Chapter 08 章名 | 暫定「物件導向與 MVC 架構」（IL-D5），顯示處附註「不是課堂教材的正式章名」 | — |

## 後續階段（建議順序）

| 階段 | 內容 | 依賴 |
|---|---|---|
| ⬜ 5.2 會員基礎 | Identity 資料表、外部登入、token、`/api/me`、UserProfiles 建立；CSP 與 XSS 防護；前端登入按鈕（不影響未登入閱讀） | B、C |
| ⬜ 5.3 My Library | 書籤、收藏資料夾、筆記、閱讀紀錄、學習進度 API 與前端；匯出與刪除帳號 | 5.2 |
| ⬜ 5.4 Snippet Studio | 多檔案 Snippet、標籤、搜尋（第一版 LIKE）、Wiki 文章關聯 | 5.2 |
| ⬜ Code Challenges | 題目由 Wiki 建置產生；作答紀錄（ClientRequestId 防重複） | 5.2、題目內容 |
| ⬜ 5.8 Architecture Playground | 個人作品與版本 | 5.2 |
| ⬜ 其他章節 | 依 chapter-authoring-guide.md 加入實際教材 | 教材取得 |

Visual Debugger 與 Knowledge Graph 已在 Phase 5.5／5.7 完成，並依第一次人工驗收在 5.5R／5.7R 改版（develop）；第二次人工驗收後再決定是否合併 main 並更新 GitHub Pages。下一個功能階段由使用者指定。

## 全程規範

- 公開教材只來自 LLM Wiki；Azure SQL 只存使用者資料；IndexedDB 只作離線草稿與快取。
- 不升級方案、不使用付費服務（固定 IP、NAT Gateway、Private Endpoint、Application Insights 等）。
- 不授予 `architect-api` db_owner 或 DDL 權限；API 不在啟動時自動 Migrate。
- 不定時 Ping、不背景輪詢資料庫。
- 每次變更都要通過：前端（unittest、validate、browser）、後端（dotnet test、CI）。部署後驗證實際網址。
- 合併 main 與更新 GitHub Pages 都需要使用者明確授權。
