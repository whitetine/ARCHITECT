# Phase 3 執行報告：技術驗證

> 2026-12-08（Asia/Taipei）。Phase 3 至此結束，等待使用者批次審核。未進入 Phase 4；未執行 git init、commit、push 或部署；沒有任何文章被標為 published。

## 驗收標準（Task 14）

| # | 標準 | 結果 | 依據與說明 |
|---|---|---|---|
| 1 | 37 篇 Wiki 文章均已進行技術內容審查 | PASS | 37 篇逐篇核對，共 138 項敘述（reports/knowledge-validation.md） |
| 2 | 建立完整的技術驗證矩陣 | PASS | knowledge-validation.md（敘述層級）；code-validation.md（73 個程式碼區塊） |
| 3 | 已發現的技術錯誤均已修正或記錄 blocker | PASS | 12 項 FAIL 全部修正；未解決的知識缺口（內聚的一般性定義）已記錄，K-coupling-cohesion 維持 draft |
| 4 | 所有框架特定敘述具有適當證據 | PARTIAL | 框架行為都有官方文件、MVC 5.2.9 原始碼或執行證據。但 `[NonAction]`、沒有無參數建構式的 Controller 兩項只有原始碼依據、沒有執行證據；EDMX 流程與 Migrations 只有文件依據 |
| 5 | OOP 範例完成實際建置及執行 | PASS | 14/14 步驟；輸出與預期一致；行為斷言 21/21；compile-fail 錯誤碼全部相符（含跨組件） |
| 6 | MVC 5 Guestbook 專案完成實際建置 | PASS | MSBuild 17.14 Rebuild Release，exit code 0；`MvcBuildViews=true` |
| 7 | Razor、EF6、CRUD、Reply 具有適用的執行證據 | PASS | HT-01～28（IIS Express 真實請求）、UT-EF-01～17（SQL 紀錄）、Razor 編碼 HT-26、Reply HT-16～20 |
| 8 | Model Binding、PRG、PartialView 具有適用的驗證證據 | PARTIAL | 伺服端全部有證據（UT-MB-01～07、HT-03／05／12／18、HT-16／20）。瀏覽器端 NOT_RUN：重新整理是否重送 POST、`fetch` 遇到 302 的行為、`guestbook.js` 插入片段 |
| 9 | 安全性與授權測試已執行 | PASS | overposting（HT-04、UT-MB-01～05）、CSRF（HT-06／19／22）、授權（HT-10／14／22／25）、請求驗證（HT-09）、輸出編碼（HT-26）、參數化 SQL（HT-13）。授權為模擬使用者，不代表正式驗證機制 |
| 10 | Wiki 程式碼與範例程式具有可追溯關係 | PASS | 56 個區塊以 `src=` 逐行同步（53 verified、3 compile-fail），另有 1 個 JS 同步區塊；不同步即為 validate error；13 個示意區塊與 3 個對照區塊有明確標示 |
| 11 | 不混用 ASP.NET Core MVC、EF Core 或新版 C# API | PASS | validate 版本掃描 0 error；`LangVersion 7.3` 建置；Core 寫法只出現在 3 個標 `core` 的對照區塊 |
| 12 | reviewed 與 draft 狀態正確 | PASS | 36 reviewed（各符合 Task 12 八項條件）、1 draft、0 published |
| 13 | 全部自動化測試實際執行 | PASS | Python unittest 101/101；OOP 21/21；MVC 單元 39/39；HTTP 28/28 |
| 14 | validate.py 與 build.py 實際執行 | PASS | 兩種模式 build 成功；validate PASS（0 error、0 warning） |
| 15 | 正式站未提前公開文章 | PASS | docs/ 只有 index.html、sources.html、assets/style.css、.nojekyll；0/37 篇文章 |
| 16 | 已知限制與未執行項目完整記錄 | PASS | 本報告第 17 節、knowledge-validation.md、examples/*/README.md |

**整體：14 項 PASS、2 項 PARTIAL、0 項 FAIL、0 項 NOT_RUN。** 兩項 PARTIAL 的缺口都屬於「瀏覽器執行」或「只有文件／原始碼依據」，詳見第 17 節。Phase 3 不是無條件通過。

---

## 1. 已完成事項

- **技術審查**：37 篇文章，138 項技術敘述逐項驗證並修正（Task 1–3、12）。
- **OOP 範例**：建立 `examples/oop`，O01–O05 的範例全部可建置、可執行並有斷言；預期無法編譯的練習以 csc 實際編譯並核對錯誤碼。
- **MVC 5 範例**：建立 `examples/mvc5`，包含：
  - Guestbook.Mvc5：Index、Create、Edit、Delete、Reply；ViewModel；模擬使用者授權；AntiForgery；PRG；AJAX 回覆。
  - Guestbook.Tests：服務層、EF6、Model Binding、路由測試。
  - IIS Express HTTP 整合測試。
- **Wiki 與範例程式碼同步**：`src=` 旗標與 `#region wiki:`，搭配建置證據雜湊。網站上每個程式碼區塊都標示「已驗證」「預期編譯失敗」「已同步但未在瀏覽器執行」「示意」或「對照」（P3-I1～P3-I4）。
- **官方來源**：新增 29 筆（MS25～MS53），全部 absorbed。
- **知識衝突**：#3（驗證時機）與 #5（RedirectToAction 狀態碼）以證據結案。
- **文件與日誌**：更新 decisions.md（P3-I1～P3-I14）、AGENTS.md §6（程式碼同步規則）、README.md、templates/wiki-article.md、examples 兩份 README、wiki/log.md。

## 2. 新增及修改檔案

| 位置 | 內容 |
|---|---|
| `examples/oop/`（新增） | Architect.Oop（Runner.cs、Checks.cs、O01～O05 共 15 個 .cs）、compile-fail/（3 檔）、expected-output.txt、README.md |
| `examples/mvc5/`（新增） | Guestbook.Mvc5.sln；Guestbook.Mvc5（Controllers、Services、Data、Models、ViewModels、Infrastructure、Views 共 10 個 .cshtml、Scripts/guestbook.js、Web.config、csproj）；Guestbook.Tests（Program.cs、TestDb.cs、ServiceTests.cs、EfBehaviorTests.cs、ModelBindingTests.cs、RoutingTests.cs、D01Samples.cs、DbFirstMetadataSample.cs）；tools/mvc5_verify.py；README.md |
| `scripts/` | 新增 verify_examples.py；修改 wikilib.py（區域擷取、區塊分類、證據雜湊）、validate.py（ART_CODE_* 規則）、build.py（區塊狀態標示） |
| `templates/` | wiki-article.md（`src=` / `sketch` 說明）；assets/style.css（只新增程式碼狀態標示的樣式，沒有重新設計 UI） |
| `tests/` | 新增 test_phase3_sync.py；修改 test_phase2_rules.py 與 fixtures/project/wiki/oop/O01-intro.md（配合「未標示區塊」規則） |
| `wiki/` | 37 篇文章（oop 11、web 4、mvc 15、data-access 3、comparisons 2、practice 2）；index.md、_backlinks.json（build 產生）；_absorb_log.json（sources_tool 寫入）；log.md |
| `sources/` | registry.json；notes/MS25.md～MS53.md |
| `reports/` | phase3-report.md、knowledge-validation.md、code-validation.md、validate-latest.md；evidence/（oop-latest.log／json、mvc5-latest.log／json、mvc5-flow-get-edit.log、mvc5-flow-post-edit.log、mvc5-flow-post-edit-id-precedence.log、mvc5-flow-last.log）；phase2-report.md 只把一個本機路徑改為 `<專案根目錄>` |
| 根目錄 | AGENTS.md（§6 新增一段與修訂紀錄）、README.md、decisions.md、.gitignore（`**/App_Data/*.txt`） |

## 3. 37 篇文章審查結果

| 狀態 | 篇數 | 文章 |
|---|---|---|
| reviewed（`code_verified: true`） | 14 | O01、O02、O03、O04、O05、K-interface、M03、M04、M05、M06、K-csrf-antiforgery、K-routing、D01、P01 |
| reviewed（其他） | 22 | W01、W02、M01、M02、C01、P02，以及 K-class-object、K-constructor、K-encapsulation、K-composition、K-http-request-response、K-separation-of-concerns、K-model-binding、K-modelstate-validation、K-bind-overposting、K-prg-redirecttoaction、K-razor、K-partialview-ajax、K-model-entity-viewmodel、K-dbcontext-change-tracking、K-code-first-vs-database-first、K-mvc-vs-three-tier |
| draft | 1 | K-coupling-cohesion：內聚的一般性定義沒有已登錄的可靠來源（知識衝突 #1） |
| published | 0 | — |

「其他」的 reviewed 文章不是沒有驗證。它們含有示意或對照區塊，或沒有 C# 程式碼，所以依規則不設定 `code_verified`；其中的技術敘述都已逐項驗證。

逐項結果：138 項敘述，分布如下：

| 結果 | 項數 |
|---|---|
| PASS | 98 |
| FAIL（已修正） | 12 |
| PARTIAL（已修正或記錄限制） | 15 |
| NOT_RUN | 9 |
| NOT_APPLICABLE | 4 |

## 4. 重要技術錯誤及修正前後比較

| 文章 | 修正前 | 修正後 | 證據 |
|---|---|---|---|
| O05 | `OrderByDescending(e => e.CreatedAt)` 讓新留言在前 | 兩則同時建立時順序相反；改為 `Reverse()`，資料庫版加 `ThenByDescending(Id)` | KV-OOP-19、UT-SVC-02 |
| W01 | POST 新增後回應 200 與 HTML | 302 `Location: /`，瀏覽器再 GET 得到 200 | HT-03、HT-05 |
| W01 | Host `localhost:44300` | 實際設定為 51480 | csproj |
| M04、P01 | 課堂舊寫法（Entity + `Bind(Include)` + `Modified`）可運作，只是 OwnerId 被清成 null | 被 Bind 排除的 `[Required] OwnerId` 仍被驗證，ModelState 永遠無效，根本走不到 `Modified` | UT-MB-03～05、UT-EF-08 |
| M04 | 逐步解說寫 `EditorFor` | 範例實際使用 `TextBoxFor` | View-Edit 區塊 |
| M05 | `@model` 必須寫完整命名空間 | 由 Views/Web.config 的 `<namespaces>` 決定 | Web.config |
| M05 | 表單頁以 jqueryval 提供用戶端驗證 | 那是 VS 範本的做法；本範例刻意不用 | HT-28（無 `data-val`） |
| M05 | 列表頁標題、空清單文字 | 與範例一致 | View-Index |
| D01 | 連線字串 `Initial Catalog=GuestbookDb` | `ArchitectGuestbook_Dev` | Web.config |
| P02 題 2-1 | 刪除主留言後回覆留在資料庫 | 回覆沒有載入時：外鍵錯誤 547；回覆已載入時：ParentId 被設為 null，回覆變成主留言 | UT-EF-10、UT-EF-15 |
| K-prg、P01 | RedirectToAction 狀態碼「不斷言」 | 302 | MS36、MS50、HT-03／12／23 |
| K-model-binding、K-modelstate | 驗證時機待驗證（衝突 #3） | 在 Model Binding 時完成 | MS50、UT-MB-02 |

Phase 3 初稿自己也有兩個錯誤，已在審查中修正：

- 「`Modified` 會用預設值覆寫沒繫結的欄位」：實際測試只驗證了表單送來的值，所以改寫，並註明「Bind 加上預設值」的組合沒有實測。
- K-modelstate-validation 引用了錯誤的測試編號（UT-EF-11 → UT-EF-12）。

validate 的結果：Phase 2 結束時為 0 error。Phase 3 新增「C# / Razor 區塊必須標示 `src=` 或 `sketch`」等規則後，原有文章的未標示區塊全部標上、同步或改寫；最後結果為 0 error、0 warning。

## 5. 新增的官方來源

29 筆，全部取得全文、計算雜湊、撰寫自撰摘要，並以 `record-absorb` 記錄：

| ID | 主題 | 版本 |
|---|---|---|
| MS25～MS29、MS35 | EF6：交易、No-Tracking、Code First 慣例、關聯與外鍵、記錄與攔截、Data Annotations | EF6 |
| MS30～MS32、MS34、MS45、MS47 | MVC 5.2 API：`Html.Raw`、`Json()`、`IsAjaxRequest`、RedirectToRouteResult、ActionResult、AuthorizeAttribute | ASP.NET MVC 5.2 |
| MS33、MS36、MS52 | System.Web：TrySkipIisCustomErrors、Response.Redirect、HttpRequestValidationException | .NET Framework 4.8 |
| MS37～MS43、MS48、MS49 | C#：存取修飾詞、建構式、值／參考型別、抽象類別、override、多型、屬性、欄位 | C#（已確認 C# 7.3 可用） |
| MS44 | LINQ to Entities 查詢執行 | EF（.NET Framework） |
| MS46 | ASP.NET Web API 2 的驗證與授權（概念） | Web API 2 |
| MS50、MS51 | ASP.NET Web Stack 原始碼節錄（tag v3.2.9） | MVC 5.2.9 / Razor 3.2.9 |
| MS53 | ASP.NET Core `ControllerBase`（只用於 C01 的對照名稱） | ASP.NET Core 8.0 |

來源總計 70 筆：

| 類別 | 狀態 |
|---|---|
| official | absorbed 51、pending 2（MS08 延後、MS14 版本不符） |
| teaching | absorbed 12、blocked 3（S01、S03、S05） |
| methodology | verified 2 |

Core / EF Core 文件沒有作為 MVC 5 / EF6 行為的依據。

## 6. OOP 範例建置與執行結果

命令：`.venv\Scripts\python scripts\verify_examples.py oop`（2026-12-08 03:39，包含在 `all` 中）。

| 步驟 | 結果 |
|---|---|
| MSBuild Rebuild Release | exit code 0，產生 `Architect.Oop.exe` |
| 執行輸出與 expected-output.txt 比對 | 一致 |
| `--check` 行為斷言 | `RESULT pass=21 fail=0`（KV-OOP-01～21） |
| O02-missing-ctor.cs | CS1729 ✔ |
| O03-private-members.cs（同一組件） | CS0272、CS0122 ✔ |
| O03-private-members.cs（跨組件，`/r:Architect.Oop.exe`） | CS0200、CS1061 ✔ |
| O04-override-nonvirtual.cs | CS0506、警告 CS0114 ✔ |
| 合計 | 14/14 步驟成功 |

## 7. MVC 5 專案目錄及架構

```text
examples/mvc5/
├── Guestbook.Mvc5.sln
├── Guestbook.Mvc5/
│   ├── App_Start/        RouteConfig.cs（預設 Guestbooks/Index）、FilterConfig.cs
│   ├── Controllers/      GuestbooksController.cs（Index、Create、Edit、Delete、Reply、Replies）
│   ├── Services/         GuestbookService.cs、ReplyNotAllowedException.cs
│   ├── Data/             GuestbookContext.cs、GuestbookDbInitializer.cs
│   ├── Models/           Guestbooks.cs（Entity；ParentId 自我參照）
│   ├── ViewModels/       GuestbookFormViewModel、GuestbookListItemViewModel、ReplyItemViewModel
│   ├── Infrastructure/   SimulatedCurrentUser.cs、FlowLog.cs、FlowLogFilter.cs
│   ├── Views/            Guestbooks/（Index、Create、Edit、Delete 與 4 個部分檢視）、Shared/_Layout.cshtml、_ViewStart.cshtml
│   └── Scripts/          guestbook.js（回覆的 fetch）
├── Guestbook.Tests/      主控台測試程式（39 項）
└── tools/mvc5_verify.py  建置 → 單元測試 → IIS Express HTTP 測試
```

依賴方向：Controller → GuestbookService → GuestbookContext（I20、P3-D3）。沒有 Repository 層，也沒有 DI 容器。

驗證規則寫在兩個地方：

- ViewModel 的 DataAnnotations。
- Service：「只能回覆一層」、刪除時連同回覆。

授權以模擬使用者 `demo-user-1` 示範，不可用於正式環境。

## 8. NuGet 套件版本

| 套件 | 版本 | 專案 |
|---|---|---|
| Microsoft.AspNet.Mvc | 5.2.9（相依 Razor 3.2.9、WebPages 3.2.9） | Guestbook.Mvc5、Guestbook.Tests |
| EntityFramework | 6.5.1 | Guestbook.Mvc5、Guestbook.Tests |
| Microsoft.CodeDom.Providers.DotNetCompilerPlatform | 4.1.0 | Guestbook.Mvc5 |

使用 PackageReference 格式，以 `msbuild /t:Restore` 還原；`packages/`、`bin/`、`obj/` 不進版本控制。OOP 範例沒有 NuGet 套件。

## 9. .NET Framework 與 C# 版本

| 項目 | 設定值 |
|---|---|
| 目標框架 | .NET Framework 4.8（`TargetFrameworkVersion v4.8`），三個專案皆同 |
| C# 語言版本 | 7.3（每個 csproj 都明確設定 `LangVersion 7.3`；compile-fail 以 `/langversion:7.3` 編譯） |

實際工具版本：

| 工具 | 版本 |
|---|---|
| MSBuild | 17.14.40.60911（VS2022 Community 17.14） |
| Roslyn csc | 4.14.0-3.25412.6 |
| 執行環境 | .NET Framework 4.8.1 |
| VS2019 | **未測** |

## 10. EF6 資料庫及測試環境

| 項目 | 內容 |
|---|---|
| 資料庫引擎 | SQL Server Express LocalDB 2019，`(localdb)\MSSQLLocalDB`（既有，未安裝新元件） |
| 工作流程 | Code First（P3-D5）；資料表由 `GuestbookDbInitializer` 建立；不使用 Migrations |
| 資料庫 | `ArchitectGuestbook_Dev`（瀏覽用）、`ArchitectGuestbook_UnitTest`（每個測試前清空）、`ArchitectGuestbook_HttpTest`（每次驗證前刪除重建） |
| 安全防護 | 驗證工具刪除資料庫前檢查名稱前綴 `ArchitectGuestbook_`；使用者原有的 LocalDB 資料庫沒有被讀寫 |
| 連線字串 | Windows 整合驗證，不含帳號密碼 |
| SQL 證據 | 以 EF6 `DbCommandInterceptor` 記錄實際送出的命令（UT-EF-07、08、13～15；HT-13） |

## 11. 實際建置命令與輸出

節錄自 reports/evidence/mvc5-latest.log，本機路徑已改為 `<ROOT>`：

```text
$ MSBuild.exe <ROOT>\examples\mvc5\Guestbook.Mvc5.sln /t:Restore /nologo /v:minimal
  所有專案都在最新狀態，可進行還原。
[exit code 0]

$ MSBuild.exe <ROOT>\examples\mvc5\Guestbook.Mvc5.sln /t:Rebuild /p:Configuration=Release /nologo /v:minimal
  Guestbook.Mvc5 -> <ROOT>\examples\mvc5\Guestbook.Mvc5\bin\Guestbook.Mvc5.dll
  Guestbook.Tests -> <ROOT>\examples\mvc5\Guestbook.Tests\bin\Release\Guestbook.Tests.exe
[exit code 0]

$ <ROOT>\examples\mvc5\Guestbook.Tests\bin\Release\Guestbook.Tests.exe
INFO database=ArchitectGuestbook_UnitTest recreated
PASS UT-SVC-01 …（略）
RESULT passed=39 failed=0

# HTTP 整合測試：28/28 通過
# 結果：PASS（35/35 步驟成功）
```

Wiki 工具：

```text
$ .venv\Scripts\python scripts\build.py --mode preview
BUILD OK [preview]  pages=39  articles_included=37/37
$ .venv\Scripts\python scripts\build.py
BUILD OK [production]  pages=2  articles_included=0/37
$ .venv\Scripts\python scripts\validate.py --site build/preview --report reports/validate-latest.md
結果：PASS（errors 0、warnings 0）；來源 70 筆；文章 37 篇 {reviewed: 36, draft: 1}
$ .venv\Scripts\python -m unittest discover -s tests -t tests
Ran 101 tests … OK
```

## 12. 測試項目與真實通過數量

最後一次全部執行時間為 2026-12-08。

| 測試 | 數量 | 結果 |
|---|---|---|
| Python unittest（registry、curriculum、build、validate、Phase 2 規則、Phase 3 同步規則） | 101 | 101 通過 |
| OOP 行為斷言（KV-OOP-01～21） | 21 | 21 通過 |
| OOP 預期編譯失敗（3 檔 4 次編譯） | 4 | 4 符合 |
| MVC 單元測試：UT-SVC 10、UT-VM 1、UT-EF 17、UT-MB 7、UT-VD 1、UT-JS 1、UT-RT 2 | 39 | 39 通過 |
| MVC HTTP 整合測試（IIS Express，HT-01～28） | 28 | 28 通過 |
| verify_examples 步驟（oop 14、mvc5 35） | 49 | 49 成功 |
| 瀏覽器測試（Playwright） | 0 | **NOT_RUN**（依 D7 在 Phase 4 安裝） |

## 13. Guestbook 本機啟動方式

1. 用 Visual Studio 2022 開啟 `examples\mvc5\Guestbook.Mvc5.sln`。需要「ASP.NET 與網頁開發」工作負載與 LocalDB。
2. 把 Guestbook.Mvc5 設為起始專案，按 F5，以 IIS Express 執行。第一次執行時，初始器會建立 `ArchitectGuestbook_Dev` 並放入示範資料。

命令列驗證（不需開啟 VS）：`.venv\Scripts\python scripts\verify_examples.py mvc5`。這個命令會在暫存資料夾以 IIS Express 的 18080 埠啟動網站，測試完即關閉。

## 14. Guestbook 本機瀏覽網址

| 情況 | 網址 |
|---|---|
| Visual Studio F5（IIS Express） | `http://localhost:51480/` |
| 驗證工具執行期間（暫時） | `http://localhost:18080/` |

## 15. Wiki 預覽網站啟動方式

```powershell
.venv\Scripts\python scripts\build.py --mode preview
.venv\Scripts\python -m http.server 8001 --directory build/preview
# 瀏覽 http://localhost:8001/
```

預覽站的每一頁都有「草稿預覽」橫幅與 noindex。文章頁顯示整體的程式碼驗證狀態，每個程式碼區塊上方也有狀態標示與對應的範例檔位置。正式站 `docs/`（`http.server 8000 --directory docs`）目前沒有文章。

## 16. reviewed、draft、published 文章數量

| 狀態 | 數量 |
|---|---|
| reviewed | 36 |
| draft | 1（K-coupling-cohesion） |
| published | 0 |

## 17. 尚未驗證的項目與限制

- **瀏覽器端（NOT_RUN，Phase 4）**：
  - `guestbook.js` 的 fetch 與片段插入。HTTP 測試只以 `X-Requested-With` 標頭模擬 AJAX 請求。
  - `fetch` 遇到 302 時跟隨並取得整頁（M06 練習 1）。
  - `return View()` 後重新整理會重送 POST（K-prg、P02）。
  - 網站本身的互動、鍵盤與可及性。
- **只有原始碼依據**（MS50，沒有執行）：
  - `[NonAction]`。
  - 沒有無參數建構式的 Controller 會建立失敗。
- **只有文件依據**：
  - EDMX / Database First 流程：沒有建立 EDMX 專案。`[MetadataType]` 的 MVC 繫結部分已由 UT-MB-07 驗證；EF6 SaveChanges 是否套用 metadata 未測。
  - Migrations：範例使用初始器。
- **未實測的組合**：`Bind(Include)` 加上 `EntityState.Modified` 時，未繫結欄位以預設值寫入。文章已註明。
- **AntiForgery 失敗回應 500**：這是未處理例外的結果；官方文件沒有規定這個狀態碼，範例沒有自訂錯誤頁。
- **只在 IIS Express 觀察**：TrySkipIisCustomErrors 與 400 狀態碼回應，沒有在完整 IIS 上測試。
- **環境**：VS2019 未測。只在 Windows 11 + LocalDB 2019 + .NET Framework 4.8.1 執行環境驗證。
- **授權**：模擬使用者，不是身分驗證；正式環境應使用 ASP.NET Identity / OWIN。
- **FlowLog 紀錄**：粒度到 Action、SQL 與結果，沒有細到每個篩選器。紀錄與真實流程的差異寫在 M04。
- **程式碼區塊**：13 個示意區塊未編譯（文章中有標示），3 個 Core 對照區塊不執行。
- **知識缺口**：
  - 內聚的一般性定義（K-coupling-cohesion 維持 draft）。
  - `Html.Partial` 沒有已核對的官方 API 頁（行為由 HT-01 證明）。
- **來源**：
  - S01、S03、S05 仍為 blocked，需要使用者提供內容。
  - Code First 不代表課堂教材的做法（P3-D7）。
  - MS08、MS14 維持 pending。
- **MvcBuildViews 的範圍**：建置時編譯 `.cshtml`；以 `/v:minimal` 執行時，輸出中看不到檢視編譯的個別訊息，但檢視錯誤會使建置失敗。本階段沒有刻意放入錯誤檢視來測試這個保護。

## 18. Phase 4 的執行建議

1. **先核准文章**：請使用者批次審核 36 篇 reviewed 文章，決定哪些可標為 published。K-coupling-cohesion 需要先補上可靠來源，或改寫成只依 S02-08 的說法。
2. **安裝 Playwright**：依 D7 安裝 Playwright for Python，版本固定在 `requirements-dev.txt`。先補上本報告第 17 節的瀏覽器項目：
   - 在 IIS Express 上以真實瀏覽器執行 `guestbook.js`。
   - 重新整理重送 POST 的行為。
   - fetch 與 302 的互動。

   驗證通過後，把 M06 的 JS 區塊改為已驗證；這需要新增一種「瀏覽器執行證據」。
3. **P0 網站功能**：依 AGENTS §9 完成首頁學習路線、全文搜尋（bigram 索引）、程式碼複製、手機版導覽與深淺色主題，並做 WCAG 2.1 AA 鍵盤測試。程式碼狀態標示已有基礎樣式，可沿用。
4. **第一批互動**：MVC Request Flow 動畫可直接使用 `reports/evidence/mvc5-flow-*.log` 的實際步驟作為資料來源，避免捏造流程。
5. **持續驗證**：任何範例檔修改後，都重新執行 `verify_examples.py all`，再執行 build 與 validate。證據雜湊不符時，網站會自動降級標示。
6. **可選的補強**：
   - 為 `[NonAction]` 與 Controller 建構式加上 HTTP 測試。
   - 加一個刻意錯誤的檢視，測試 MvcBuildViews 的保護。
   - 若要正式教 Database First，建立一個最小 EDMX 專案。
