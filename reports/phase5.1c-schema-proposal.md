# Phase 5.1C：資料庫 Schema 設計與權限規劃（提案）

- 日期：2026-12-14
- 分支：`develop`。沒有套用到 Azure SQL；main 與 GitHub Pages 未變更。
- 相關文件：
  - [database-erd.md](database-erd.md)（ER 圖）
  - [database-data-dictionary.md](database-data-dictionary.md)（欄位）
  - [azure-firewall-review.md](azure-firewall-review.md)
  - [v2-roadmap.md](v2-roadmap.md)
- 決策：decisions.md P51C-D1～P51C-D14

## 0. 狀態總覽

| 項目 | 狀態 |
|---|---|
| EF Core 模型（14 張表）、Migration `InitialSchema` | **已實作，已在本機驗證**（LocalDB 15.0） |
| `database/schema/0001_InitialSchema.sql`（idempotent）與 rollback | **已產生，已在本機驗證**（套用、重複套用、復原、再套用） |
| `database/schema/0002_RuntimeRole.sql`（最小權限）與 rollback | **已在本機驗證**（以同名的 `WITHOUT LOGIN` 使用者模擬） |
| `database/scripts/delete-user-data.sql` | **已在本機驗證**（只刪除指定使用者） |
| 擁有權隔離（查詢篩選、SaveChanges 防護、複合外鍵） | **已在本機驗證**（10 項 LocalDB 整合測試） |
| 套用到 Azure SQL（architect-db） | **尚待使用者核准**，未執行 |
| 會員系統（身分資料表、登入） | **已設計方向，尚未實作**，需你決定（§1） |
| API 端點、前端功能（六大功能） | **未開始**（依指示） |
| 全文檢索索引 | **已設計，未實作**（§5） |

## 1. Authentication 架構（需要你決定）

### 1.1 限制條件（已查證）

- 前端在 `https://whitetine.github.io`，API 在 `*.azurewebsites.net`，兩者是**不同網站（site）**。
  - 瀏覽器會越來越嚴格地封鎖第三方 Cookie，所以「API 發 Cookie、前端跨站帶 Cookie」不可靠。
  - App Service F1 不支援自訂網域，無法把兩者放在同一個網域下。
- GitHub Pages 是純靜態網站，不能放機密，也不能執行伺服器程式（不能做 BFF）。

### 1.2 建議方案

**ASP.NET Core Identity（`IdentityUser<Guid>`）＋ 只用外部登入（GitHub、Microsoft 帳號），不提供本站密碼。** API 自己簽發短效 Bearer access token 和輪替式 refresh token。

| 項目 | 設計 |
|---|---|
| 登入流程 | 前端導向 API 的 `/auth/login/github`。API 完成 OAuth 後，以一次性代碼導回前端，前端再用代碼換取 token（不把 token 放在網址） |
| access token | 15 分鐘，只存在記憶體（JavaScript 變數） |
| refresh token | 存 localStorage。每次使用都輪替，偵測到重複使用就撤銷整個系列；伺服器只存雜湊值 |
| XSS 風險控制 | 嚴格的 CSP、不使用 innerHTML 插入使用者內容、Markdown 以安全的方式渲染。這是 token 存在瀏覽器時最主要的風險，必須在會員階段一起完成 |
| 為什麼不用本站密碼 | 不必處理密碼雜湊、重設、寄信（寄信需要另外的服務）；外部帳號已有 MFA |
| 為什麼仍用 Identity | 現成的外部登入對應（AspNetUserLogins）、使用者鎖定、與 EF Core 整合；`UserId` 為 Guid，與本設計的 UserProfiles 相容 |

**本提案相容的方式：** 所有使用者資料表只依賴 `UserProfiles.UserId`（Guid）。會員階段把它設成指向 `AspNetUsers.Id` 的外鍵即可。

- 如果改用其他方案（例如 Microsoft Entra External ID），只要該方案提供穩定的使用者 ID，就對應到 UserProfiles.UserId，使用者資料表不需要改。
- 因此本次**沒有**建立任何身分資料表，避免與最終方案衝突（P51C-D2）。

**兩種 Authentication 不要混淆：**
- Managed Identity：App Service 連資料庫用的服務身分，已完成。
- 會員登入：讀者是誰，尚未開始。

所有讀者都透過同一個 Managed Identity 存取資料庫，所以資料隔離由 API 負責（§3）。

## 2. 模組與資料表

| 模組 | 資料表 | 對應需求 |
|---|---|---|
| Identity | UserProfiles | 使用者資料的擁有者根節點；顯示名稱；刪除申請 |
| Library | Collections、Bookmarks、Notes、ReadingHistory | 收藏資料夾、書籤、個人筆記（Markdown）、閱讀紀錄 |
| Snippet Studio | Snippets、SnippetFiles、Tags、SnippetTags | 多檔案、語言、標籤、Markdown 說明、收藏（IsFavorite）、Wiki 文章關聯（ArticleId／ChapterId）、建立與修改時間、私人所有權 |
| Learning | LearningProgress、ChallengeAttempts、ChallengeAnswers | 學習進度、程式挑戰作答紀錄 |
| Workspace | PlaygroundProjects、ProjectVersions | Architecture Playground 個人作品與版本 |

**沒有建立的表：**
- Visual Debugger 軌跡、知識圖譜、公開教材：繼續由 GitHub Pages 與 LLM Wiki 提供。
- 題目與文章全文：存在 Wiki，資料庫只存穩定的 ArticleId、ChapterId、ChallengeId。
- 公開分享、Snippet 版本歷史、通知、稽核表：目前沒有需求。

參考網站 code-snip.imagineyuluo.com 只參考功能概念（多檔案片段、標籤、搜尋），沒有複製其程式碼或資料結構。

## 3. 擁有權與跨使用者隔離（三層）

| 層 | 機制 | 驗證 |
|---|---|---|
| 1. API | 只用伺服器驗證過的身分當 `UserId`，不接受前端傳入；找不到或不是自己的資料一律回 404 | 會員階段實作 |
| 2. EF Core | 每張表的全域查詢篩選 `UserId == CurrentUserId`，未登入時什麼都查不到。`SaveChanges` 拒絕新增、修改、刪除不屬於目前使用者的資料，並禁止修改 UserId | LocalDB 測試：A 看不到 B 的資料（含子表與以 ID 直接查詢）、匿名看不到任何資料、寫入他人資料會拋出 `OwnershipViolationException` |
| 3. 資料庫 | 子表以 `(UserId, 父Id)` 複合外鍵參照父表：A 的 Snippet 不能掛 B 的標籤或檔案，A 的書籤不能放進 B 的資料夾。即使繞過 EF 直接寫 SQL 也會被拒絕 | LocalDB 測試：三種跨使用者插入都回 SQL 錯誤 547 |

**日後可加的第 4 層：** Azure SQL Row-Level Security，以 `SESSION_CONTEXT('UserId')` 加安全性原則。因為每張表都有 UserId，加上去很容易。

不過需要在每條連線上設定 session context（EF 攔截器），而且連線集區要處理好。目前三層已足夠，列為後續選項（P51C-D7）。

**需要繞過篩選的維運動作**（例如刪除帳號、匯出）必須明確使用 `IgnoreQueryFilters()` 或 `database/scripts` 中經審查的 SQL，並記錄在程式碼審查中。

## 4. 主鍵、外鍵、刪除行為

- **主鍵：** Guid，由 EF Core 產生循序 GUID，避免索引分裂，也避免可列舉的 ID。
- **刪除行為：**
  - UserProfiles → 各根資料表：**NO ACTION**。刪除帳號必須依 `delete-user-data.sql` 的順序在單一交易內完成。
  - 不用連鎖刪除，是為了避免一次誤刪就清空使用者的所有資料，也避開 SQL Server 的多重連鎖路徑限制。
  - LocalDB 測試確認：直接刪除使用者會被擋下（547）。
- **CASCADE 只在同一聚合內：**
  - Snippets → SnippetFiles、SnippetTags
  - Tags → SnippetTags
  - ChallengeAttempts → ChallengeAnswers
  - PlaygroundProjects → ProjectVersions
- **Collections → Bookmarks 用 NO ACTION：** 刪除資料夾前，API 要先把書籤移出（或一起刪除，由使用者選擇）。用 NO ACTION 而不是 SET NULL，是因為複合外鍵的 SET NULL 會把 UserId 一起設成 NULL。

**連鎖刪除的風險與對策：**

| 風險 | 對策 |
|---|---|
| 刪除一個 Snippet 會刪除所有檔案 | 屬於預期行為。API 刪除前確認；Azure 有時間點還原（§8） |
| 刪除一個標籤，會從所有 Snippet 移除該標籤 | 預期行為；API 顯示受影響數量 |
| 誤刪使用者 | 資料庫阻止（NO ACTION）；只能透過刪除流程 |

## 5. Snippet 全文搜尋

| 階段 | 做法 | 理由 |
|---|---|---|
| 第一版（建議） | 只在目前使用者自己的 Snippet 中，以 `LIKE` 搜尋標題、說明與檔名，並以標籤、語言、收藏過濾。先用 `(UserId, ...)` 索引縮小範圍 | 個人資料量小（預估數百筆）；不需要額外 DDL；LocalDB 也能測試 |
| 第二版（需要時） | Azure SQL 全文檢索：`CREATE FULLTEXT CATALOG`，在 Snippets（Title、DescriptionMarkdown）與 SnippetFiles（Content）建立全文索引，語言 1028（繁體中文）。需要另一個 Migration，而且不能在交易中執行 | 已用唯讀查詢確認 architect-db 已安裝全文檢索、支援 1028／2052／1033。LocalDB 不支援全文檢索，只能在 Azure 驗證，因此先不做 |

## 6. 並行控制、時間、防重複

- **Optimistic concurrency：** 會被編輯的聚合根有 `rowversion`。兩個分頁同時修改時，後送出的會收到 `DbUpdateConcurrencyException`，API 回 409，前端提示「內容已在其他地方修改」。LocalDB 已驗證。
  - 修改 SnippetFiles 時也要更新 Snippet 的 UpdatedAt，讓整個 Snippet 一起做版本檢查。
- **時間：** `CreatedAt`、`UpdatedAt` 由 DbContext 以 UTC 設定；修改時 CreatedAt 不可變更。LocalDB 已驗證。
- **防重複提交（非冪等寫入）：**
  - 建立筆記、Snippet、作品版本：用 `ClientRequestId`（可為 NULL，過濾唯一索引）。
  - 提交作答：ClientRequestId 必填。
  - 前端每次操作只產生一次 ID，重試時沿用同一個。API 遇到唯一索引衝突時，回傳既有那筆（200），不是 500。LocalDB 已驗證重送會被拒絕。
  - 天然冪等的資料用自然鍵：
    - 書籤：唯一（UserId、ArticleId、Anchor）
    - 閱讀紀錄、學習進度：主鍵（UserId、ArticleId）
    - 標籤：唯一（UserId、NormalizedName）

## 7. 容量與查詢成本

### 7.1 儲存（免費額度 32 GB）

| 資料 | 假設 | 估計 |
|---|---|---|
| Snippets＋檔案 | 1,000 位使用者 × 100 個 Snippet × 3 個檔案 × 4 KB（nvarchar 每字 2 bytes） | 約 1.2 GB |
| 筆記 | 1,000 × 50 篇 × 4 KB | 約 0.2 GB |
| 閱讀紀錄／進度 | 1,000 × 37 篇 × 2 列 × 約 100 B | < 10 MB |
| 作品版本 | 1,000 × 5 作品 × 20 版本 × 20 KB | 約 2 GB |
| 合計（含索引約 ×1.5） | | **約 5 GB**，遠低於 32 GB |

目前已配置 32 MB，沒有使用者資料表。

### 7.2 運算：真正的瓶頸

依 Microsoft 文件，免費方案每月每個資料庫有 **100,000 vCore 秒**。

- architect-db 的最小容量為 0.5 vCore。只要資料庫醒著，就至少以 0.5 vCore 計算。
- 每次喚醒後要閒置滿「自動暫停延遲」才會再暫停。我們的資源讀到的延遲是 **60 分鐘**；Microsoft 文件說免費方案固定為 15 分鐘，兩者不一致，以實際讀到的 60 分鐘估算。
- 計算：一次喚醒至少約 3,600 秒 × 0.5 ＝ **1,800 vCore 秒**。100,000 ÷ 1,800 ≈ **55 次喚醒週期／月**。如果使用時段零散，每天約 1～2 次。
- 用完時 AutoPause：不會收費，但資料庫會暫停到下個月，所有個人功能都無法使用。

**設計規範：**
- 只有使用者實際操作個人功能時才呼叫資料庫；閱讀公開教材完全不碰 API。
- 閱讀紀錄在每個瀏覽階段每篇最多送一次；學習進度只在使用者按「完成」時寫入。
- 不做定時 Ping、背景同步或輪詢。
- 每天統計 vCore 秒用量（Azure 入口網站的計量，唯讀）。
- 若確認可以把自動暫停延遲改為 15 分鐘，每次喚醒的成本約降為 1/4。這屬於 Azure 設定變更，需你核准。

**查詢成本：** 所有查詢都以 `(UserId, …)` 開頭的索引篩選，個人資料量小，不會全表掃描。目前沒有跨使用者的統計查詢。

## 8. 備份、匯出、刪除

| 項目 | 設計 | 狀態 |
|---|---|---|
| 備份 | Azure SQL 自動備份與時間點還原（PITR），免費方案含 32 GB 備份儲存。保留天數與能否還原到新資料庫，**需在套用前於入口網站核對**；還原到新資料庫可能產生費用，要先確認 | 未驗證 |
| Schema 備份 | `database/schema/*.sql` 在 Git 中，可重建結構 | 已完成 |
| 使用者匯出 | 日後 API：`GET /api/me/export` 回傳 JSON（使用者的全部資料，含 Snippet 檔案內容），限速、需登入 | 已設計，未實作 |
| 使用者刪除 | 先設定 `DeletionRequestedAt`、提供匯出，再依 `delete-user-data.sql` 在單一交易內刪除 | 腳本已在本機驗證 |
| 刪除與備份 | 已刪除的資料在備份保留期內仍存在於備份中，隱私說明要寫清楚 | 需寫入隱私說明 |

## 9. Migration 流程與權限分離

| 身分 | 權限 | 用途 |
|---|---|---|
| Migration 身分 | 目前是資料庫的 Entra 管理員（你的帳號，dbo）。建議日後改為專用的 Entra 群組（例如 `architect-db-migrators`），只給 `db_ddladmin` 加上授權需要的權限 | 執行經審查的 SQL script |
| Runtime：`architect-api` | 加入 `app_runtime` 角色：對 `app` schema 只有 SELECT、INSERT、DELETE；UPDATE 只給需要修改的 10 張表；作答紀錄、作品版本、SnippetTags 只新增不修改；`dbo`（含 Migration 歷史）沒有任何權限；沒有 DDL、沒有 db_owner | LocalDB 驗證：CREATE TABLE 被拒（262）、UPDATE ChallengeAttempts 被拒（229）、讀不到 Migration 歷史 |

**套用流程（每次 Schema 變更）：**
1. 在 develop 修改模型，執行 `dotnet ef migrations add <名稱>`。
2. 產生 idempotent script 與 rollback script，放進 `database/schema/`。CI 會檢查 script 與 Migration 一致。
3. 在 LocalDB 跑整合測試（套用、重複套用、復原、再套用）。
4. 使用者審查 script 並核准。
5. Migration 身分用 Azure Data Studio、sqlcmd 或入口網站的查詢編輯器執行 script。`architect-api` 永遠不執行 DDL，API 啟動時不自動 Migrate。
6. 套用後以唯讀查詢確認表數與 Migration 歷史，再部署使用新表的 API。

**Rollback 的限制：**
- `0001_InitialSchema.rollback.sql` 會刪除資料表與其中的資料，只適合在還沒有使用者資料時使用，例如剛套用就發現錯誤。
- 有資料之後：
  - 以修正 Migration 往前修，這是首選。
  - 或用 PITR 還原到套用前的時間點，會失去之後的所有寫入，還原到新資料庫可能有費用。
- `0002_RuntimeRole.rollback.sql` 只移除角色與權限，不影響資料，可隨時執行。
- Rollback 不會刪除 `app` schema 本身（空 schema 無害）。

## 10. 本機開發與 Entra

- **可行性：已驗證。** 本機用 `Authentication=Active Directory Default`（Azure CLI 登入的帳號）可以連上 architect-db，花 10 秒（包含喚醒）。
- **問題：** 登入身分是資料庫管理員（dbo），不是最小權限。用它開發會掩蓋權限問題，也可能誤改 Schema。
- **建議（P51C-D11）：**
  - 日常開發與測試用 LocalDB（`ArchitectDev` 或測試自建的暫存資料庫），不連 Azure。
  - 連 Azure 只限 Migration 身分的審查流程與唯讀檢查。
  - 若之後需要在本機以 Runtime 權限測試 Azure：建立一個 Entra 安全性群組，以 `CREATE USER ... FROM EXTERNAL PROVIDER` 加入 `app_runtime`，再用群組中的非管理員帳號登入。這需要你核准。
- **設定：** 連線字串用 User Secrets 或環境變數，不寫進 appsettings。設計階段的 `ARCHITECT_MIGRATIONS_CONNECTION` 不得指向 Azure（只在本機套用到 LocalDB 時使用）。

## 11. 冷啟動與暫時性錯誤（前端規範，尚未實作）

依 Phase 5.1B 實測：App Service 冷啟動 11～36 秒；SQL 從暫停喚醒約 45 秒；喚醒後 `SELECT 1` 約 1.8 秒。

| 情況 | 前端行為 |
|---|---|
| 公開教材 | 完全不依賴 API；API 失敗不影響閱讀、搜尋、書本 |
| 第一次呼叫個人功能 | 先呼叫 `/api/health`（不碰資料庫）。超過 3 秒未回應時顯示「伺服器啟動中，約需 30 秒」，有可見的進度文字與取消按鈕 |
| 503（資料庫喚醒中） | 自動重試最多 3 次，間隔 5、15、30 秒（加隨機抖動），之後改為「重試」按鈕；不做無上限的自動重試 |
| 寫入（建立、儲存、提交） | 每次使用者操作產生一個 `ClientRequestId`，重試沿用同一個；按鈕在送出中停用；只有冪等或有 ClientRequestId 的請求才自動重試 |
| 儲存失敗 | 內容先存在 IndexedDB 草稿（只是本機保護，不是正式資料），顯示「尚未儲存」；恢復連線後由使用者按下再送出，以伺服器版本為準，衝突時顯示兩份讓使用者選 |
| 409 並行衝突 | 顯示「內容已在其他地方修改」，提供重新載入與保留我的版本 |
| 定時 Ping 或保持喚醒 | **禁止** |

API 端的對應：
- 連線逾時已提高到 60 秒（Phase 5.1B）。
- 日後在 EF Core 啟用 `EnableRetryOnFailure`，例如最多 3 次、最長 30 秒，只處理暫時性錯誤代碼。
- 回應附 `Retry-After` 標頭。

## 12. 未來擴充

| 需求 | 擴充方式 |
|---|---|
| 其他章節 | 所有關聯已有 ChapterId；新章節的 lesson ID 帶前綴（CH09-O01），不會衝突 |
| 公開分享 Snippet | Snippets 加 `Visibility`，加上分享表；公開讀取走另一條不經擁有者篩選的唯讀查詢，需要另外審查 |
| 全文檢索 | 見 §5 第二版 |
| Row-Level Security | 見 §3 |
| 會員 | 加入 Identity 資料表，並加上 UserProfiles.UserId 的外鍵 |
| 稽核、統計 | 需要時再加，不預先建立 |

## 13. 需要你核准的事項

1. 會員方案：ASP.NET Core Identity＋外部登入（GitHub、Microsoft）＋ Bearer／refresh token（§1）。
2. 本 Schema（14 張表、刪除行為、上限值）與 `0001`、`0002` script 套用到 architect-db 的時間點。
   - 建議與第一個實際使用的功能一起套用，避免先建空表。
3. Migration 身分：暫時用你的 Entra 管理員帳號手動執行，或建立專用的 Entra 群組。
4. 自動暫停延遲：確認能否改為 15 分鐘（§7.2）。
5. 防火牆收斂方案（見 azure-firewall-review.md）。
