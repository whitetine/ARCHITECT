# ARCHITECT — From Objects to Architecture（從物件思維，到軟體架構。）

以 C#、物件導向與 **ASP.NET MVC 5（.NET Framework 4.8）** 為核心的繁體中文 LLM Wiki 與互動教學網站。最終以靜態網站形式發布在 GitHub Pages。

> **目前狀態：V1.0 Beta 已公開發布（2026-12-12）。** 37 篇文章（17 篇課程、20 篇概念頁）經使用者批次核准為 `published`，公開網站：https://whitetine.github.io/ARCHITECT/ 。範例程式碼已在 VS2022 / MSBuild 17.14 建置並執行（VS2019 未測）；每個程式碼區塊旁標示「已驗證」「示意」或「對照」。公開網站的互動實驗室仍為「規劃中」（Phase 5.5／5.7 只在 develop）。發布報告：[reports/release-v1-beta.md](reports/release-v1-beta.md)。
>
> **V2.0 後端（Phase 5.1B，develop 分支，2026-12-14）：** `backend/` 的 ASP.NET Core 10 API 已部署到 Azure App Service，`GET /api/health`：https://architect-api-ejfnd3aqe3ayhxhg.eastasia-01.azurewebsites.net/api/health 。已用 Managed Identity 實際連上 Azure SQL（SELECT 1）。尚無資料表、會員系統或前端串接；GitHub Pages 前端未變更。報告：[reports/phase5.1b-report.md](reports/phase5.1b-report.md)。
>
> **Phase 5.0／5.1C（develop，2026-12-14）：** 多章節架構（`wiki/chapters.yaml`，目前只有 Chapter 08，正式站輸出不變）；資料庫 Schema（14 張表）、Migration 與審查用 SQL 已在本機 LocalDB 驗證，**尚未套用到 Azure SQL**（待核准）；後端 CI 已啟用。報告：[reports/phase5.0-report.md](reports/phase5.0-report.md)。
> **Phase 5.5／5.7（develop，2026-12-14，等待使用者驗收）：** Visual Debugger（8 個與 C# 範例實際執行結果比對過的逐步實驗，`lab/<id>.html`）與 Knowledge Graph（`graph.html`，由 Wiki 推導的章節、冊、單元與概念關聯圖）。都是純靜態功能，不呼叫 Azure。**尚未合併 main，GitHub Pages 未更新。** 報告：[reports/phase5.5-report.md](reports/phase5.5-report.md)、[reports/phase5.7-report.md](reports/phase5.7-report.md)。
>
> 開發規範：[AGENTS.md](AGENTS.md)｜設計決策：[decisions.md](decisions.md)｜Wiki 索引：[wiki/index.md](wiki/index.md)｜操作日誌：[wiki/log.md](wiki/log.md)

## 專案目標

- 讓具備 HTML、SQL 與基本程式語法的學習者，理解從「物件」到「MVC 架構」的**為什麼**，而不只是背誦定義。
- 以 LLM Wiki 方法（[MT01]、[MT02]，見 `sources/registry.json`）維護一份可追溯來源的知識庫，再由知識庫產生教學網站。
- 用同一個 Guestbook 留言板案例貫穿全課程，從純 C# 物件逐步演進到 MVC 5 與 EF6。

## 技術架構

| 層 | 內容 |
|---|---|
| 知識層（唯一真相） | `wiki/**/*.md`（YAML front matter + Markdown）、`wiki/curriculum.yaml`、`sources/registry.json` |
| 建置 | Python 3（已驗證 3.12.4）+ markdown-it-py 4.3.0 + PyYAML 6.0.4，版本固定於 `requirements.txt` |
| 網站 | 靜態 HTML5 / CSS / Vanilla JS；不需後端；所有站內連結皆為相對路徑（相容 GitHub Pages 子路徑） |
| 真實 C# 範例 | `examples/oop/`（主控台程式）、`examples/mvc5/`（MVC 5.2.9 + EF6 6.5.1 + LocalDB）；驗證環境為 Visual Studio 2022 17.14 / MSBuild 17.14 + .NET Framework 4.8（VS2019 未測） |
| 測試 | Python 標準函式庫 unittest；瀏覽器測試使用 Playwright for Python（Chromium，版本固定於 `requirements-dev.txt`） |
| 網站設計 | 設計系統見 [reports/design-system.md](reports/design-system.md)；不使用外部 CDN、字型或第三方前端函式庫 |

**GitHub Pages 不執行 C#、ASP.NET 或 SQL Server。** 網站上的互動都是標示為模擬的教學示意。

## 目錄用途

| 路徑 | 用途 | 進 Git |
|---|---|---|
| `AGENTS.md` | 專案最高開發規範（agent 與人共同遵守） | ✅ |
| `decisions.md` | 設計決策與理由 | ✅ |
| `sources/registry.json` | 來源登錄（狀態：pending / verified / blocked / absorbed） | ✅ |
| `sources/notes/` | 自撰來源摘要 | ✅ |
| `raw/` | 原始來源全文（可能未授權或為私人資料） | ❌ gitignore |
| `wiki/` | 知識庫：文章、索引、日誌、課程路線、反向連結、吸收紀錄 | ✅ |
| `examples/oop/` | O01–O05 的可執行範例與預期編譯失敗的練習（[說明](examples/oop/README.md)） | ✅（不含 bin/obj） |
| `examples/mvc5/` | Guestbook 留言板：MVC 5 Web 專案與測試程式（[說明](examples/mvc5/README.md)） | ✅（不含 bin/obj、資料庫檔） |
| `scripts/` | `wikilib.py`（共用規則）、`build.py`、`highlight.py`（語法上色）、`searchindex.py`（搜尋索引）、`validate.py`、`sources_tool.py`、`verify_examples.py`（建置與執行範例）、`site_browser_test.py`（網站瀏覽器測試）、`experiments.py` 與 `debugger_pages.py`（Visual Debugger）、`knowledge_graph.py`（知識圖譜）、`feature_browser_test.py` 與 `graph_browser_test.py`（互動功能瀏覽器測試）、`site_screenshots.py` 與 `site_compare.py`（設計比較截圖） | ✅ |
| `templates/` | HTML 版型（`page.html`）、`assets/`（style.css、app.js、favicon.svg）、Wiki 文章範本 | ✅ |
| `tests/` | 單元測試與 `fixtures/`（虛構測試資料） | ✅ |
| `reports/` | 驗證報告；`reports/evidence/` 為範例建置與測試的實際輸出（路徑已改為 `<ROOT>`） | ✅ |
| `docs/` | **生成的**正式網站（只含 published 文章），GitHub Pages 發布來源 | ✅（勿手動修改） |
| `build/preview/` | **生成的**草稿預覽站（含 draft / reviewed） | ❌ gitignore，不得部署 |
| `.venv/` | 專案虛擬環境 | ❌ gitignore |

## 環境建置

需要 Python 3.10 以上（本專案以 3.12.4 驗證）。

**Windows PowerShell**
```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

**Git Bash / macOS / Linux**
```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # Windows Git Bash
# .venv/bin/python -m pip install -r requirements.txt     # macOS / Linux
```

以下指令以 Windows 的 `.venv\Scripts\python` 為例；macOS / Linux 請改用 `.venv/bin/python`。

## 建置、驗證與預覽

```powershell
# 1. 正式建置：只輸出 published 文章到 docs/，同時重建 wiki/index.md 目錄區段與 wiki/_backlinks.json
.venv\Scripts\python scripts\build.py

# 2. 草稿預覽：輸出全部狀態到 build/preview/（每頁有「草稿預覽」橫幅與 noindex）
.venv\Scripts\python scripts\build.py --mode preview

# 3. 驗證：registry、curriculum、文章、吸收紀錄、衍生檔同步、發布門檻、docs/（與預覽站）
.venv\Scripts\python scripts\validate.py --site build/preview --report reports/validate-latest.md

# 4. 單元測試
.venv\Scripts\python -m unittest discover -s tests -t tests

# 5. 本機預覽
.venv\Scripts\python -m http.server 8000 --directory docs            # 正式站
.venv\Scripts\python -m http.server 8001 --directory build/preview   # 草稿預覽站
```

網站瀏覽器測試（Playwright，Chromium 安裝在 `.venv` 內，不進 Git）：

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
$env:PLAYWRIGHT_BROWSERS_PATH = "0"; .venv\Scripts\python -m playwright install chromium
# 先建置兩個網站，再執行；網站以 /architect/ 子路徑提供以模擬 GitHub Pages
.venv\Scripts\python scripts\site_browser_test.py   # 結果：reports/evidence/site-browser-latest.{json,md}，截圖：reports/evidence/screenshots/site-*.png
.venv\Scripts\python scripts\site_screenshots.py after --extra   # 設計比較截圖：reports/evidence/phase4.2/<標籤>/（--phase 可指定資料夾）
.venv\Scripts\python scripts\site_compare.py design-v3 "修改前" "修改後"   # before/ 與 after/ 並排：reports/evidence/<資料夾>/compare/（預設 phase4.2）
.venv\Scripts\python scripts\site_font_audit.py after design-v3   # 最小字級稽核（實際渲染尺寸）：reports/evidence/<資料夾>/font-audit-<標籤>.{json,md}（資料夾預設 phase4.2）
```

首頁的五冊書可以翻開（滑鼠移入；觸控或鍵盤按書本），右頁是該冊的章節目錄；書下方的「前往學習階段」連到學習路線。瀏覽器測試的 ST-24／ST-25 涵蓋這些操作，設計規格見 `reports/design-system.md` Part V3。

網站頁面：`index.html`（首頁）、`learn.html`（學習路線與先修關係圖）、`explore.html`（知識庫）、`lab.html`（互動實驗入口）、`lab/<id>.html`（Visual Debugger 實驗）、`graph.html`（Knowledge Graph）、`search.html`（全文搜尋）、`sources.html`（來源與程式碼驗證方式）、`lessons/<ID>.html`（文章）。
資料檔 `assets/search-index.js`、`assets/graph.json`（schema v2）、`assets/labs.json` 由 build 產生，正式站只包含已發布文章。
實驗資料在 `wiki/practice/experiments/*.yaml`（規格：[reports/visual-debugger-spec.md](reports/visual-debugger-spec.md)）；知識圖譜的資料來源與互動見 [reports/knowledge-graph-spec.md](reports/knowledge-graph-spec.md)。

```powershell
.venv\Scripts\python scripts\experiments.py              # 編譯並驗證所有實驗（與範例的執行證據比對）
.venv\Scripts\python scripts\feature_browser_test.py      # Visual Debugger（VD-*）與 Knowledge Graph（KG-*）瀏覽器測試；--only vd|kg、--no-media
```

C# 範例的建置與測試（需要 Windows、Visual Studio 2022 的 MSBuild、IIS Express、LocalDB）：

```powershell
.venv\Scripts\python scripts\verify_examples.py all    # 或 oop / mvc5；結果寫入 reports/evidence/
```

Wiki 程式碼區塊的「已驗證」標示依這份證據判斷：範例檔在驗證後被修改，標示會自動降為「已同步、尚未驗證」，需重新執行。

請依 build → validate 的順序執行：validate 會檢查 `wiki/index.md` 與 `_backlinks.json` 是否與文章同步，未同步時會要求重新 build。
`validate.py` 的結束碼為 0 表示沒有 error（可能仍有 warning），1 表示有 error。

## LLM Wiki 工作流程

完整規範見 AGENTS.md §8。重點如下：

| 流程 | 做什麼 | 工具 |
|---|---|---|
| Ingest | 取得來源全文存入 `raw/`，計算雜湊，核對版本與授權，撰寫 `sources/notes/<ID>.md`，完整閱讀後才改為 verified | `sources_tool.py hash <檔案>` |
| Absorb | 把 verified 來源吸收進 Wiki 文章，附 `[Sxx §段落]` 引用；內容衝突時並列差異；最後記錄吸收狀態（冪等） | `sources_tool.py record-absorb <ID> --articles O01,O02 --date YYYY-MM-DD` |
| Query | 先讀 `wiki/index.md`，以 Wiki 回答並附來源；唯讀，經同意才回存 | — |
| Lint | 先跑自動檢查，再人工檢查事實、版本與重複內容 | `validate.py` |
| Build | 正式模式或預覽模式建置 | `build.py [--mode preview]` |
| Validate | 自動驗證、單元測試、Playwright 網站瀏覽器測試 | `validate.py`、`unittest`、`site_browser_test.py` |
| Status | 來源吸收率與章節完成度 | `sources_tool.py status` |

文章狀態：`draft`（只出現在預覽站）→ `reviewed`（agent 自查完成）→ `published`（使用者批次確認後才標記，才會進入 docs/）。
已發布文章只能引用 verified 或 absorbed 來源。已吸收教學來源未滿 5 篇（且 OOP 與 MVC 主線各至少 1 篇）時，validate 會阻擋正式發布。

## 來源狀態

執行 `.venv\Scripts\python scripts\sources_tool.py status` 查看最新統計。Phase 4（2026-12-10）共登錄 71 筆（Phase 4 新增 S08，SWEBOK v4.0a）：

- absorbed 64：S02（系列入口）、S02-01～S02-08、S04、S06、S07、S08（Phase 4）、MS01～MS07、MS09～MS13、MS15～MS53（Phase 3 新增 MS25～MS53，包括 EF6 文件、MVC 5.2 / System.Web API 參考、C# 參考與 ASP.NET Web Stack v3.2.9 原始碼節錄）。已達發布門檻（≥ 5，OOP 與 MVC 主線皆有）。
- verified 2：MT01、MT02（方法來源，不計入教學來源數）
- pending 2：MS08（延後 ingest）、MS14（ASP.NET Web Pages，版本不符）
- blocked 3：S01（HTTP 403）、S03（無字幕或逐字稿）、S05（Notion 頁面需 JavaScript 載入）。需要使用者提供內容。

## 草稿預覽

```powershell
.venv\Scripts\python scripts\build.py --mode preview
.venv\Scripts\python -m http.server 8001 --directory build/preview
# 瀏覽 http://localhost:8001/
```

## 部署（V1.0 Beta，2026-12-12）

- Repository：https://github.com/whitetine/ARCHITECT
- GitHub Pages：https://whitetine.github.io/ARCHITECT/
- 部署方式：main 分支的 `/docs` 資料夾（含 `.nojekyll`），不使用 GitHub Actions。Push 到 main 後由 GitHub Pages 自動重建。
- 版本標記：`v1.0.0-beta`。發布紀錄見 `reports/release-v1-beta.md`。

### 分支與更新流程

- `main`：只放已驗證的穩定版本，GitHub Pages 由此部署。
- `develop`：日常開發。

```powershell
git switch develop
# 修改 wiki/、templates/、scripts/ 後：
.venv\Scripts\python scripts\build.py --mode preview
.venv\Scripts\python scripts\build.py
.venv\Scripts\python scripts\validate.py --site build/preview --report reports/validate-latest.md
.venv\Scripts\python -m unittest discover -s tests -t tests
.venv\Scripts\python scripts\site_browser_test.py
git add -A; git commit -m "..."; git push
# 全部通過後合併到 main：
git switch main; git merge --no-ff develop; git push
```

docs/ 只能由 `scripts/build.py` 產生，不要手動修改，也不要複製 build/preview。新文章須經使用者批次核准才能改為 published（並更新 `tests/test_phase2_rules.py` 的 `APPROVED_BATCHES`）。推送後到 Pages 網址確認實際內容，不能只依 push 成功判斷網站已更新。

## 後端（V2.0，Azure）

```powershell
dotnet test backend -c Release          # 24 個測試，不連資料庫
dotnet run --project backend/Architect.Api   # 本機 http://localhost:5110/api/health
```

資料庫 Schema（Phase 5.1C）：

```powershell
cd backend
dotnet tool restore                                   # dotnet-ef 10.0.16（backend/dotnet-tools.json）
dotnet ef migrations add <名稱> --project Architect.Api --output-dir Migrations
dotnet ef migrations script --idempotent --project Architect.Api -o ../database/schema/<編號>_<名稱>.sql
dotnet test -c Release                                # 含 LocalDB 整合測試（只在 Windows 本機；CI 自動略過）
```

LocalDB 測試會自行建立並刪除 `ArchitectTest_<隨機>` 資料庫。SQL script 套用到 Azure SQL 前必須經使用者審查（reports/phase5.1c-schema-proposal.md §9）。新增章節：見 [reports/chapter-authoring-guide.md](reports/chapter-authoring-guide.md)。

本機要連 Azure SQL 時，以 User Secrets 設定連線字串（`Authentication=Active Directory Default`，尚未驗證），不要寫入 appsettings.json：

```powershell
dotnet user-secrets --project backend/Architect.Api init   # 第一次使用時
dotnet user-secrets --project backend/Architect.Api set "ConnectionStrings:DefaultConnection" "<連線字串>"
```

部署、診斷與日誌：見 [reports/azure-deployment-guide.md](reports/azure-deployment-guide.md)；架構與權限規範：[reports/azure-architecture.md](reports/azure-architecture.md)。

## 授權

本專案自撰內容的授權尚未決定。第三方來源的授權各依其登錄資料；`unknown` 授權的來源只會以自撰摘要與短句引用處理，不轉載原文、圖片或逐字稿。
