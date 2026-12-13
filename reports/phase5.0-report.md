# Phase 5.0 與 Phase 5.1C 報告：多章節知識架構、資料庫 Schema 設計、防火牆檢查

- 日期：2026-12-14（Asia/Taipei）
- 分支：`develop`。main 沒有合併；GitHub Pages 沒有更新，最新建置仍是 `924a613`。
- 決策：decisions.md P50-D1～P50-D6、P51C-D1～P51C-D14
- 詳細文件：
  - [phase5.1c-schema-proposal.md](phase5.1c-schema-proposal.md)
  - [database-erd.md](database-erd.md)
  - [database-data-dictionary.md](database-data-dictionary.md)
  - [azure-firewall-review.md](azure-firewall-review.md)
  - [chapter-authoring-guide.md](chapter-authoring-guide.md)
  - [v2-roadmap.md](v2-roadmap.md)

## 1. 狀態分類

| 項目 | 已實際完成 | 已設計未實作 | 本機驗證 | Azure 驗證 | 待你核准 |
|---|---|---|---|---|---|
| 多章節 registry、build、validate | ✔ | | ✔ | — | |
| 第二章節 fixture（只在測試中） | ✔ | | ✔ | — | |
| EF Core 模型、Migration、SQL script、rollback | ✔ | | ✔ LocalDB | ✘ 未套用 | ✔ 套用時間點 |
| Runtime 最小權限角色 | ✔ script | | ✔ LocalDB | ✘ 未套用 | ✔ |
| 擁有權隔離（查詢篩選、SaveChanges、複合外鍵） | ✔ | | ✔ LocalDB | ✘ | |
| 刪除使用者資料腳本 | ✔ | | ✔ LocalDB | ✘ | |
| 後端 CI（GitHub Actions） | ✔ | | ✔ | ✔ GitHub Actions 實際執行成功 | |
| 本機以 Entra 連 Azure SQL | | | | ✔ 唯讀查詢成功（以管理員身分） | ✔ 是否建立非管理員開發身分 |
| 會員方案 | | ✔ 建議方案 | | | ✔ |
| 全文檢索 | | ✔ | | ✔ 確認已安裝、支援 1028 | |
| 防火牆收斂 | | ✔ 計畫 | | ✔ 唯讀比對 | ✔ |
| 前端冷啟動、重試、草稿保護 | | ✔ 規範 | | | |
| 六大功能、會員系統 | | | | | 未開始（依指示） |

## 2. Phase 5.0：多章節知識架構

### 2.1 做法

- **新增 `wiki/chapters.yaml`：** 章節 registry，目前只有 CH08。
  - CH08 的五冊（名稱、簡介、track 組成）從 `build.py` 的 `JOURNEY` 常數**逐字搬移**；封面圖形與顏色改為資料欄位（`art`、`color`）。
  - CH08 的章名沒有提供，`title: null`，網站不顯示。
- **`wikilib.load_curriculum`：** 讀取所有章節的 curriculum 並合併，每個 track、lesson 都帶 `chapter`。沒有 chapters.yaml 時，沿用舊行為（測試 fixture 專案仍用舊格式）。
- **`build.py`：**
  - 冊（Volume）由 registry 產生（`journey_stages`、`chapter_stages`、`chapter_groups`）。
  - 正式站只呈現 `status: published` 的章節：未發布章節的單元名稱、冊名、文章都不輸出。
  - 只有一章時，首頁與學習路線的輸出和 V1.0 完全相同；兩章以上時，每章一個書架或階段組，並加上章節標題。
- **ID 與網址：**
  - CH08 維持原本的 ID（O01、K-model-binding）、網址（`lessons/M04.html`）、錨點（`#stage-01`）與書本 ID（`book-01`）。
  - 新章節使用 `CHnn-` 前綴（`CH09-O01`）和 `chnn-` 錨點前綴。
  - 概念頁全站共用，可以跨章節引用。
- **`validate.py`：** 新增 `validate_chapters`（CHAP_* 共 10 類規則）。文章目錄改為支援多層 track 目錄（`chapters/CH09/xxx`）。

### 2.2 與 V1.0 的相容性驗證

- 修改後重新建置：`git status docs/` **沒有任何差異**（43 頁、37 篇，逐位元組相同）。
- 預覽站與修改前的基準（`build/baseline-preview`）逐檔相同（`diff -rq` 無輸出）。
- `wiki/index.md`、`wiki/_backlinks.json` 沒有差異。
- 首頁、五冊書本、深淺色、搜尋、手機版、子路徑：瀏覽器測試 25/25。因為 HTML、CSS、JS 都沒有改變，畫面與 V1.0 相同。

### 2.3 第二章節 fixture

`tests/fixtures/chapter2/` 是虛構的 CH99（標明「測試用虛構章節」，不是教材）。它只會被複製到暫存目錄中的專案副本，真實 `wiki/` 不含它。測試確認：
- 加入後 validate 0 錯誤。
- 正式站產生 `lessons/CH99-O01.html`；draft 的 CH99-O02 不輸出。
- CH08 的 `book-01～05`、`#stage-01～05` 不變；新章節為 `book-ch99-01`、`#stage-ch99-01`。首頁出現兩個書架、章節標題，且沒有重複的 id。
- 跨章節連結（`O01`、`K-model-binding`）正確。
- 書內目錄只連到已發布單元。
- 章節為 draft 時，正式站完全沒有 CH99、「測試單元」、「測試冊」、「Chapter 99」等字串，預覽站則有。
- 已發布文章屬於 draft 章節時，validate 報 CHAP_ARTICLE_STATUS。
- 10 種錯誤設定都被 validate 攔下。
- 真實的 `wiki/` 與 `docs/` 不含 CH99。

## 3. Phase 5.1C：資料庫 Schema 與權限

完整內容見 [phase5.1c-schema-proposal.md](phase5.1c-schema-proposal.md)。摘要：

- **14 張表，都在 `app` schema：**
  - Identity：UserProfiles
  - Library：Collections、Bookmarks、Notes、ReadingHistory
  - Snippet：Snippets、SnippetFiles、Tags、SnippetTags
  - Learning：LearningProgress、ChallengeAttempts、ChallengeAnswers
  - Workspace：PlaygroundProjects、ProjectVersions
- **欄位與約束：** 106 個欄位、23 個索引，每張表都有 UserId。
  - 子表以 `(UserId, 父Id)` 複合外鍵保證屬於同一使用者。
  - UserProfiles 到各表為 NO ACTION，只在同一聚合內 CASCADE。
  - 會被修改的聚合根有 rowversion；以 ClientRequestId 防重複提交；長文字有 CHECK 上限。
- **身分資料表：** 本次沒有建立，以免與最終會員方案衝突。UserId 與 Identity 的 Guid 相容。
- **EF Core：**
  - 全域查詢篩選：未登入時什麼都查不到。
  - SaveChanges 拒絕寫入他人的資料，並自動設定 UTC 時間。
  - API 目前沒有任何端點使用 DbContext。
- **Script（`database/`）：**
  - `schema/0001_InitialSchema.sql` 與 rollback：由 `dotnet ef migrations script --idempotent` 產生，CI 檢查一致。
  - `schema/0002_RuntimeRole.sql` 與 rollback：`app_runtime` 角色。
  - `scripts/delete-user-data.sql`
- **Runtime 權限（`app_runtime`）：**
  - 對 `app` 只有 SELECT、INSERT、DELETE；UPDATE 只給需要修改的 10 張表。
  - 作答紀錄、作品版本、SnippetTags 不可修改；沒有 DDL；讀不到 Migration 歷史；沒有 db_owner。
- **Migration 身分：**
  - 目前建議由你（Entra 管理員）手動執行經審查的 script，日後改為專用的 Entra 群組。
  - API 不在啟動時 Migrate；設計階段的連線只指向 LocalDB。
- **容量：** 1,000 位使用者約 5 GB，遠低於 32 GB。
  - **真正的限制是運算：** 依 Microsoft 文件，每月 100,000 vCore 秒。最小 0.5 vCore、自動暫停延遲 60 分鐘，一次喚醒約 1,800 vCore 秒，相當於每月約 55 次喚醒週期。設計上不定時 Ping、閱讀紀錄節流。

## 4. Azure 防火牆檢查

完整內容見 [azure-firewall-review.md](azure-firewall-review.md)。

- **實際數據（與 5.1B 報告一致）：** outbound 13 個，possible 31 個；13 條 `architect-api-*` 規則完全對應 outbound；possible 中有 **18 個沒有規則**。
- **其他資源：** 訂閱中另有 1 個 App Service、1 台 SQL Server、3 台已解除配置的 VM。唯讀檢查沒有發現它們引用 architect-sql。
- **建議（選項 A）：** 先補 18 條規則 → 用受保護的診斷端點確認連線 → 移除 `AllowAllWindowsAzureIps` → 再測。失敗時一行指令重建 AllowAll 即可復原。
- **本次沒有做任何變更。**

## 5. 本機驗證、CI 與 Entra

| 項目 | 結果 |
|---|---|
| .NET SDK | 10.0.201 |
| EF Core 工具 | `dotnet-ef` 10.0.16，以本機工具清單 `backend/dotnet-tools.json` 固定版本 |
| Azure CLI | 2.94.1，已登入 Azure for Students |
| 本機 Entra 連線（Active Directory Default） | 成功，10 秒（含喚醒）。只執行唯讀查詢 |
| 唯讀查詢結果 | 登入身分是 **dbo（管理員）**。`architect-api` 只有 CONNECT、沒有任何角色；0 張使用者資料表；已配置 32 MB；全文檢索已安裝（1028、2052、1033）；相容性層級 170；RCSI 開啟 |
| 結論 | 本機開發用 LocalDB；不要以管理員身分做日常開發（P51C-D11） |
| GitHub Actions `Backend CI`（`92e20af`） | **成功**。restore、build、test（34 項：24 通過、10 項 LocalDB 略過）、套件弱點掃描（無）、`has-pending-model-changes`（無）、SQL script 與 Migration 一致 |

CI 不使用任何秘密或資料庫連線，也不部署。

## 6. 測試結果

| 測試 | 結果 |
|---|---|
| Python unittest | **139 OK**（原 120，新增多章節 19 項） |
| `validate.py --site build/preview` | **PASS**（0 錯誤、0 警告） |
| `site_browser_test.py`（Chromium） | **PASS 25/25** |
| 後端 `dotnet test`（本機） | **34/34 通過**：原 24 項，加上 LocalDB 整合測試 10 項 |
| 後端 build | 0 警告、0 錯誤（TreatWarningsAsErrors） |
| 後端套件弱點 | 無 |
| GitHub Actions | 成功（見 §5） |
| docs/ 差異 | 無（正式站與 V1.0 逐位元組相同） |

ST-24、ST-25 第一次重跑時失敗：測試程式自己直接讀 curriculum.yaml 來計算預期章節，沒有讀 chapters.yaml，所以把第 5 冊誤算成只有 C01。網站本身沒有錯（與基準逐位元組相同）。修正後測試改用共用的 `load_curriculum`，25/25 通過。

LocalDB 測試也抓到 `0002_RuntimeRole.sql` 的語法錯誤：`EXEC(...)` 內不能直接呼叫 `QUOTENAME`。已改為先組好變數再執行。這說明 script 在提交給你審查前，確實先在本機執行過。

## 7. 安全性與隱私

- **Azure：** 沒有建立或修改任何 Azure 資源、設定或防火牆規則，也沒有授予任何資料庫權限。對 Azure SQL 只執行 SELECT 查詢，喚醒資料庫一次。
- **LocalDB：** 測試建立名為 `ArchitectTest_<隨機>` 的暫存資料庫並在結束時刪除，已確認沒有殘留。沒有碰 PRJTODO.MDF 或任何既有資料庫。
- **公開倉庫：** 沒有寫入 IP 清單、帳號、Token 或連線字串。防火牆報告只列數量；其他資源只描述類型，不列名稱。
- **CI：** 沒有 secrets，權限為 `contents: read`。

## 8. 已知限制

- CH08 正式章名未提供。
- 多章節首頁的章節標題沒有經過設計審查（目前只在測試 fixture 中出現）。
- Schema 尚未在 Azure SQL 驗證。LocalDB 是 SQL Server 2019（15.0），Azure 相容性層級為 170；DDL 只使用基本語法，預期相容，但要在套用時確認。
- 全文檢索只在 Azure 才能驗證，目前沒有實作。
- 免費方案的自動暫停延遲：文件說固定 15 分鐘，實際讀到 60 分鐘，需要核對。
- PITR 保留天數與還原費用：需要在套用前到入口網站核對。
- 前端冷啟動、重試、草稿保護只有規範，沒有實作。
- 瀏覽器測試只用 Chromium。

## 9. 下一階段建議

見 [v2-roadmap.md](v2-roadmap.md)。

1. **先決定會員方案（§1 of schema proposal）與防火牆選項 A**，兩者都免費。
2. 不需要資料庫的 **Visual Debugger 與 Knowledge Graph** 可以先做：不消耗免費額度，也能完成 V1.0 網站上「規劃中」的互動功能。
3. 會員階段再一起套用 `0001`、`0002` 到 Azure，並完成 CSP、XSS 防護與 token 流程。
