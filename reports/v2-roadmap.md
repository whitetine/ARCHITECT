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

## 待核准（下一步）

| 編號 | 項目 | 內容 | 費用 |
|---|---|---|---|
| ⏸ A | 防火牆收斂 | 補 18 條 possible IP 規則 → 測試 → 移除 AllowAllWindowsAzureIps（azure-firewall-review.md） | 免費 |
| ⏸ B | 會員方案 | Identity＋外部登入（GitHub／Microsoft）＋ Bearer／refresh token（schema proposal §1） | 免費（GitHub OAuth App 免費） |
| ⏸ C | 套用 Schema | `0001`、`0002` 由 Migration 身分套用到 architect-db；建議與第一個功能一起 | 免費額度內 |
| ⏸ D | 自動暫停延遲 | 確認能否從 60 分鐘改為 15 分鐘，以節省免費 vCore 秒 | 免費 |
| ⏸ E | Chapter 08 章名 | 提供正式章名；目前網站不顯示 | — |

## 後續階段（建議順序）

| 階段 | 內容 | 依賴 |
|---|---|---|
| ⬜ 5.2 會員基礎 | Identity 資料表、外部登入、token、`/api/me`、UserProfiles 建立；CSP 與 XSS 防護；前端登入按鈕（不影響未登入閱讀） | B、C |
| ⬜ 5.3 My Library | 書籤、收藏資料夾、筆記、閱讀紀錄、學習進度 API 與前端；匯出與刪除帳號 | 5.2 |
| ⬜ 5.4 Snippet Studio | 多檔案 Snippet、標籤、搜尋（第一版 LIKE）、Wiki 文章關聯 | 5.2 |
| ⬜ 5.5 Code Challenges | 題目由 Wiki 建置產生；作答紀錄（ClientRequestId 防重複） | 5.2、題目內容 |
| ⬜ 5.6 Visual Debugger | 純前端模擬（MVC Request Flow、Model Binding），不需資料庫 | 無（可先做） |
| ⬜ 5.7 Knowledge Graph | 由 Wiki 建置產生的關聯圖，不需資料庫 | 無（可先做） |
| ⬜ 5.8 Architecture Playground | 個人作品與版本 | 5.2 |
| ⬜ 其他章節 | 依 chapter-authoring-guide.md 加入實際教材 | 教材取得 |

建議優先做 **5.6、5.7**：它們不需要資料庫，也不會消耗免費額度，又是 V1.0 網站上標示「規劃中」的互動功能。

## 全程規範

- 公開教材只來自 LLM Wiki；Azure SQL 只存使用者資料；IndexedDB 只作離線草稿與快取。
- 不升級方案、不使用付費服務（固定 IP、NAT Gateway、Private Endpoint、Application Insights 等）。
- 不授予 `architect-api` db_owner 或 DDL 權限；API 不在啟動時自動 Migrate。
- 不定時 Ping、不背景輪詢資料庫。
- 每次變更都要通過：前端（unittest、validate、browser）、後端（dotnet test、CI）。部署後驗證實際網址。
- 合併 main 與更新 GitHub Pages 都需要使用者明確授權。
