# 設計決策紀錄

格式：每項決策記錄編號、內容、理由與影響檔案。修改決策時新增條目並註明取代哪一項，不刪除舊紀錄。

---

## 2026-12-06 Phase 0 規格審查後的使用者決策

| # | 決策 | 理由 | 影響 |
|---|---|---|---|
| D1 | 網站名稱沿用「ARCHITECT — From Objects to Architecture」，中文副標「從物件到架構」 | 名稱已在 AGENTS.md 使用，維持一致 | AGENTS §1、`scripts/wikilib.py` SITE_TITLE |
| D2 | 以目前的 `Learningwebsite/` 為專案根目錄，不另建 `ARCHITECT/` 子資料夾 | 避免巢狀目錄與路徑混亂（C1） | AGENTS §4 |
| D3 | S01、S03、S05 標為 blocked，保留登錄，不因此停止專案；取得內容後再 ingest | 三者在 Phase 0 都無法自動取得：403、無逐字稿、JS 空殼 | registry、AGENTS §3 |
| D4 | Igouist 系列範圍擴大為第 1–8 篇，第 0 篇作為補充 | 介面（第 7 篇）與內聚、耦合（第 8 篇）是 O03、O05 的必教內容（C2） | registry S02、S02-01～S02-08 |
| D5 | Huli 文章採用作者個人網站版本 | Medium 原址回傳 403；作者網站可讀 | registry S04（Medium 列入 alt_urls） |
| D6 | 以 VS2022 作為實際驗證環境，教學版本維持 MVC 5 / .NET Framework 4.8 / EF6 | 本機只有 VS2022；版本基準應是框架版本，不是 IDE 版本（C3） | AGENTS §2、§11 |
| D7 | 瀏覽器測試採用 Playwright for Python | 可在本機以 Python 腳本化測試鍵盤、手機版、子路徑 | AGENTS §10（Phase 4 安裝） |
| D8 | 教學必須包含 Database First 與 Code First 的差異；實作主線等核對課堂教材後決定，不假定課堂使用 Database First | 課堂教材 S05 目前無法取得 | AGENTS §7、curriculum D01 |
| D9 | 以模擬授權教學，區分身分驗證與授權，並註明模擬方案不可用於正式環境 | 教學範圍不含 Identity，但 AGENTS 要求教授權檢查（C5） | AGENTS §7 |
| D10 | Guestbook 回覆暫定 `ParentId` 自我參照，限一層 | 資料模型最簡單，也能示範伺服端驗證 | AGENTS §7 |
| D11 | 使用 markdown-it-py 與 PyYAML，版本固定 | CommonMark 相容、可關閉原始 HTML；YAML front matter 標準解析 | `requirements.txt` |
| D12 | 方法來源 ID 改為 MT01、MT02 | 原 M01、M02 與課程 M01、M02 撞號（C4） | AGENTS §3、registry |
| D13 | 保留完整互動功能規劃，包括知識關聯圖、封裝沙盒、重構比較，依優先級分批完成 | 使用者希望保留完整構想 | AGENTS §9 |
| D14 | 採階段性批次審核；草稿可產生預覽站；正式發布須經確認 | 逐篇等待確認會拖慢進度，但正式發布仍需要把關（G2） | AGENTS §6、`build.py --mode preview` |

## Phase 0 其他建議（使用者一併接受）

| # | 內容 | 落實方式 |
|---|---|---|
| G1 | 中文全文搜尋使用字元 bigram 索引 | AGENTS §9；Phase 4 實作 |
| G2 | 文章狀態流程與審核者 | 見 D14；AGENTS §6 |
| G3 | 自撰內容以 `SELF` 標記來源 | AGENTS §6、`validate.py` 接受 `SELF` |
| G4 | 測驗與互動資料單一來源 | AGENTS §9；Phase 5 實作 |
| G5 | 瀏覽器測試工具 | 見 D7 |
| G6 | 可及性目標 WCAG 2.1 AA | AGENTS §9 |
| G7 | 發布門檻需涵蓋 OOP 與 MVC 兩主線 | AGENTS §3、§11；`validate.py` 的 PUB_GATE_DIVERSITY |
| G8 | log 日期使用 ISO 8601、Asia/Taipei | AGENTS §8 |
| G9 | 未標示授權的來源只寫自撰摘要與短句引用 | AGENTS §3 |

## 2026-12-06 Phase 1 實作決策（agent 提出，使用者可推翻）

| # | 決策 | 理由 |
|---|---|---|
| I1 | `wiki/curriculum.yaml` 為教學路線與先修關係的唯一來源；`wiki/index.md` 的目錄區段由 build 依它產生，validate 檢查是否同步 | 避免 AGENTS 表格、index.md、首頁三處各自維護而不一致 |
| I2 | 預覽站輸出到 `build/preview/`（gitignore），正式站輸出到 `docs/`；build 只允許清空這兩個目錄 | 草稿不可能誤入 GitHub Pages；也避免誤刪其他目錄 |
| I3 | 每個頁面的 `<html>` 帶 `data-build-mode`；validate 會檢查 docs/ 的頁面必須是 production | 偵測把預覽站複製進 docs/ 的錯誤 |
| I4 | Markdown 關閉原始 HTML（`html: False`） | 防止 XSS 與版型破壞；需要互動元件時由模板提供 |
| I5 | 已發布文章的正文連到未發布頁面時為 warning，正式站會把它轉成不可點的「尚未發布」文字；front matter 的 prerequisites / related 參照未發布頁面時則為 error | 文章可預告後續章節而不產生死連結；結構性關聯則必須完整 |
| I6 | 連結採相對路徑 `.md`，不使用 `[[wikilinks]]` | 在 GitHub 上可直接點擊，也能由腳本驗證（與 MT02 不同） |
| I7 | `_absorb_log.json` 只由 `scripts/sources_tool.py record-absorb` 寫入，以 (source_id, content_hash) 確保冪等 | 同時滿足 MT02「agent 不手改吸收紀錄」與 AGENTS「absorb 需記錄狀態」 |
| I8 | 方法來源 MT01、MT02 已下載全文、計算雜湊並完整閱讀，所以標為 verified；教學來源在 Phase 1 只確認網址與中繼資料（HTTP 200、標題、日期），一律維持 pending | 確認網址存在不等於讀過內容 |
| I9 | MS Learn 授權依 GitHub repo 實際標示的 LICENSE：dotnet/AspNetDocs、dotnet/EntityFramework.Docs、dotnet/docs 皆為 CC-BY-4.0（程式碼另見 LICENSE-CODE） | 授權以實際查證為準，不憑記憶 |
| I10 | 不登錄 MS Learn「ASP.NET MVC Routing Overview (C#)」 | 網址位於 `older-versions-1`（MVC 1 時代），版本不符 |
| I11 | MS14（Razor 語法）屬 ASP.NET Web Pages 文件，只引用 Razor 語法本身 | 避免把 Web Pages 的頁面模型混入 MVC 5 |
| I12 | 測試使用標準函式庫 unittest，不加入 pytest | 依 AGENTS §10「優先少依賴」 |
| I13 | Playwright 延到 Phase 4 安裝，版本固定在 `requirements-dev.txt` | Phase 1 沒有可測試的互動 UI；也避免在本階段下載瀏覽器執行檔 |
| I14 | 標題錨點規則：保留中英文與數字，空白轉為 `-`，重複時加序號 | Wiki 文章可用 `#學習目標` 等錨點，validate 可檢查 |

## 2026-12-06 Phase 2 實作決策（agent 提出，使用者可推翻）

| # | 決策 | 理由 |
|---|---|---|
| I15 | lesson 必備章節由 9 個增為 12 個：新增「先修知識」「重點整理」「相關知識頁面」；validate 與 `templates/wiki-article.md` 同步 | Phase 2 Task 4 要求每個單元都有這三項；寫成規則才能由 validate 檢查 |
| I16 | 新增選填 front matter `code_verified`（布林）。文章含 `csharp` / `cshtml` 程式碼且未設為 true 時，lesson 頁顯示「尚未編譯驗證」；首頁也有同樣提示 | AGENTS §11：語法檢查不等於編譯驗收；在 Phase 3 實際建置前，讀者必須知道程式碼未經執行 |
| I17 | 新增 lint 規則：引用 blocked 來源一律為 error（`ART_SOURCE_BLOCKED`）；reviewed / published 引用 pending 來源為 error，draft 為 warning；所有狀態的概念頁都檢查孤立（`ART_ORPHAN`）；先修循環（`ART_PREREQ_CYCLE`）；front matter 清單重複值（`ART_DUP_VALUE`）；程式碼版本掃描（`ART_CORE_API`、`ART_EFCORE_API`、`ART_CSHARP_VERSION`）；license unknown 來源的 50 字元轉載比對（`LIC_VERBATIM`，比對前移除網址；本機無原文時為 `LIC_UNCHECKED` warning）；正式站不得含未發布頁面（`SITE_UNPUBLISHED_LEAK`） | 把 Phase 2 的限制（不得捏造、不得混用版本、不得轉載未授權原文、草稿不得進 docs/）變成可重複執行的檢查 |
| I18 | 程式碼區塊旗標 `core`、`efcore`、`modern` 可豁免對應掃描，只用於明確標示的對照範例；註解行不掃描 | C01、P02 需要展示 Core 寫法作為「不可混用」的對照；豁免必須在原始檔中明確可見 |
| I19 | Entity 類別命名為 `Guestbooks`（複數），與 AGENTS §7 指定名稱一致；文章中明確說明這是本課程命名，不是 MVC 規定 | 依 AGENTS §7；同時回答常見疑問 #10（專案命名不等於框架規則） |
| I20 | 主線依賴方向為 Controller → `GuestbookService` → `GuestbookContext`；不加入 Repository 與 DI 容器，Controller 在建構式中 `new` 出 context 與 service，並 override `Dispose` | AGENTS §5「避免一開始引入複雜 ORM 或 DI」；Repository 只在概念頁說明差異（常見疑問 #4） |
| I21 | 授權失敗回傳 `new HttpStatusCodeResult(HttpStatusCode.Forbidden)`；找不到回傳 `HttpNotFound()`；缺少 id 回傳 BadRequest。GET 與 POST 都各自檢查授權 | 兩個請求互相獨立；與 MS05 的 GET Edit 寫法一致 |
| I22 | 回覆以 AJAX 送出，`ParentId` 由網址中的 id 決定，Controller 與 Service 都檢查「只能回覆一層」；刪除主留言時一併刪除回覆（`RemoveRange`） | D10；伺服端規則不能只靠畫面；刪除回覆的行為標為 SELF，待 Phase 3 驗證 |
| I23 | EF6 範例暫定以 Code First 撰寫，另建概念頁 `K-code-first-vs-database-first` 並列 Database First 的差異；不宣稱課堂採用哪一種 | D8；S05 仍 blocked |
| I24 | 新增來源 MS15–MS24（EF6 DbContext / 查詢、EF6 vs EF Core、ASP.NET Core MVC 概觀、MVC 5.2 API 參考、Web 架構）與 S06、S07（MDN，CC-BY-SA-2.5，role teaching）。MS18、MS17 的 applicable_version 標明 ASP.NET Core / EF Core，只用於區分 | 補足原清單沒有的 PartialView、Bind、RedirectToAction、DefaultModelBinder、HTTP 基礎等依據；不憑記憶寫 API 行為 |
| I25 | MS08 延後 ingest（與已吸收來源大量重疊，篇幅長）；MS14 不 ingest（ASP.NET Web Pages，版本不符，I11）。兩者維持 pending，notes 說明原因 | 不讀完不標 verified；Razor 語法改以 MS03、MS05 為依據 |
| I26 | 知識衝突並列處理，不靜默合併：內聚定義（S02-08 vs 一般定義）、SSR 用語（S04）、驗證時機（MS06 vs MS23）、Model 範圍（MS02/MS04 vs MS18）、RedirectToAction 狀態碼（來源未寫明，不斷言） | AGENTS §6「新資訊與既有內容衝突時保留差異」 |
| I27 | 沒有已驗證官方來源的行為（Razor 預設 HTML 編碼、`Html.Partial`、`Json()` / JsonRequestBehavior、`IsAjaxRequest`、`TrySkipIisCustomErrors`、`EntityState.Modified` 的 UPDATE 欄位、Code First「Id 即主鍵」細節）在文章中標為 SELF 並註明「Phase 3 驗證」 | 不得捏造來源；Phase 3 以實際建置與官方文件補齊 |
| I28 | Phase 2 結束時所有文章維持 `draft`，不標 `reviewed` | 雖然 validate 通過且已逐篇自查引用與版本，但每篇都含標為 SELF、待 Phase 3 驗證的行為，且程式碼未編譯；AGENTS §6 的 reviewed 要求「已完成事實自查」，目前不完全符合 |
| I29 | registry 的 notes 不寫 raw/ 內的具體檔名 | sources.html 會顯示 notes；validate 的 `SITE_RAW_LEAK` 會把 `raw/<檔名>` 視為洩漏 |
| I30 | curriculum.yaml 只更新 `planned_sources`（反映實際引用與待取得的 blocked / pending 來源），未變更任何單元 ID 或先修關係 | Phase 2 指令：不得任意改單元 ID 或先修關係 |

## 2026-12-07 Phase 3 使用者確認的決策（P3-D1～P3-D10）

| # | 決策 | 理由 |
|---|---|---|
| P3-D1 | Guestbook 以 `ParentId`（可為 null）自我參照，只允許一層回覆 | 延續 D10；資料表結構簡單，規則由伺服端（Controller + Service）檢查 |
| P3-D2 | 刪除主留言時一併刪除其回覆，並以實際測試驗證交易一致性（全部成功或全部不變） | 避免留下孤兒回覆；EF6 的 `SaveChanges` 是否包在交易中須有官方依據與實驗證據 |
| P3-D3 | 暫不加入 Repository 層 | 延續 I20；避免初學者一開始面對過多抽象 |
| P3-D4 | 保留 `Guestbooks` 作為 Entity 類別名稱，並在文章中說明它不是 MVC 強制的命名 | 延續 I19；回答常見疑問 #10 |
| P3-D5 | **正式選擇 Code First** 作為本網站的主要實作教學（取代 I23 的「暫定」） | 使用者於 Phase 3 指令確認；類別即模型，最容易逐行解說 |
| P3-D6 | 保留 Database First 的比較教學（概念頁 K-code-first-vs-database-first） | 讀者的課堂或工作環境可能採用 EDMX |
| P3-D7 | 不宣稱 Code First 是使用者課堂教材的實際做法 | S05 仍 blocked，無法核對 |
| P3-D8 | S01、S03、S05 維持 blocked，不阻礙開發 | 延續 D3 |
| P3-D9 | 未完成驗證的文章維持 draft；只有符合 Phase 3 Task 12 八項條件的文章才可改為 reviewed；agent 不得標記 published | 延續 D14、I28 |
| P3-D10 | M04 與 P01 是否拆分，依內容主題與閱讀負擔判斷，不單純以行數判斷 | 避免為符合 150 行建議而破壞教學脈絡 |

## 2026-12-08 Phase 3 實作決策（agent 提出，使用者可推翻）

| # | 決策 | 理由 |
|---|---|---|
| P3-I1 | Wiki 程式碼區塊與 examples 同步：區塊旗標 `src=<路徑>#<區域>` 對應範例檔中的 `#region wiki:<區域>`（Razor 用 `@* #region wiki:X *@`，JS 用 `// #region wiki:X`）；內容不一致為 error（`ART_CODE_SRC_DRIFT`），區域不存在為 error（`ART_CODE_SRC_MISSING`） | 「一個專案建置成功」不等於「Wiki 裡每段程式碼都被驗證」；只有逐行一致才能把驗證結果套到文章上 |
| P3-I2 | 區塊驗證狀態：`verified` 需要「內容與區域一致」且「`reports/evidence/<專案>-latest.json` 為 PASS、記錄的輸入檔 SHA-256 與目前檔案相同」；檔案在驗證後被修改即降為 `synced-unverified`。不同步的 C# / Razor 區塊必須標 `sketch`（示意）或 `core` / `efcore` / `modern`（對照）；未標示的區塊在 draft 為 warning、reviewed / published 為 error（`ART_CODE_UNLABELED`） | 讓讀者看得出每段程式碼是否實際編譯；避免舊證據套用到已修改的檔案 |
| P3-I3 | JavaScript 的同步區塊另設 `synced-script`：顯示「已與範例專案同步；JavaScript 不經編譯，尚未在瀏覽器中實際執行」，不計入 `code_verified`（只涵蓋 C# / Razor） | HTTP 測試只模擬 AJAX 標頭，沒有執行 `guestbook.js`；瀏覽器測試在 Phase 4 |
| P3-I4 | `code_verified: true` 只在文章所有 C# / Razor 區塊都是 verified 或 verified-compile-fail 時才允許；只有標 `core` / `efcore` / `modern` 的對照區塊不計，含 `sketch` 區塊的文章不得設定（`ART_CODE_VERIFIED_CLAIM`）。頁面同時列出各類區塊數量 | 避免以「有一段驗證」代表整篇 |
| P3-I5 | 套件版本固定為 Microsoft.AspNet.Mvc 5.2.9、EntityFramework 6.5.1、Microsoft.CodeDom.Providers.DotNetCompilerPlatform 4.1.0，採 PackageReference；`LangVersion` 明確設為 7.3；`MvcBuildViews=true` 讓 `.cshtml` 在建置時編譯 | 可重現；確保 Razor 語法錯誤在建置時就失敗，而不是等到執行 |
| P3-I6 | `Web.config` 加入 `<globalization fileEncoding="utf-8" requestEncoding="utf-8" responseEncoding="utf-8" />` | 確保中文的 `.cshtml` 與表單值以 UTF-8 處理，不依賴作業系統字碼頁 |
| P3-I7 | 範例不使用 jQuery 與用戶端驗證（`ClientValidationEnabled=false`）；回覆的 AJAX 以原生 `fetch` 撰寫 | 讓伺服端驗證可直接觀察；減少第三方腳本；M05 說明與 VS 範本的差異 |
| P3-I8 | 測試資料庫一律使用 `ArchitectGuestbook_` 前綴（`_Dev`、`_UnitTest`、`_HttpTest`），驗證工具刪除資料庫前檢查名稱前綴 | 不得對使用者原有的 LocalDB 資料庫執行破壞性操作 |
| P3-I9 | 新增教學用 `FlowLog`（`FlowLog:Enabled` 預設 false），只在 HTTP 驗證時開啟，產生 GET / POST Edit 的流程紀錄；紀錄與真實流程的差異寫在 M04 | Task 要求「執行流程證據」；不改變程式行為 |
| P3-I10 | Model Binding、ViewData、JsonResult、路由的行為，以直接呼叫 MVC 5.2.9 元件的單元測試驗證（UT-MB、UT-VD、UT-JS、UT-RT）；EF6 的 SQL 以 `DbCommandInterceptor` 記錄（UT-EF）；D01 的範例與練習移到 `Guestbook.Tests/D01Samples.cs` 由測試實際執行 | 官方文件沒有寫明的細節以實際執行為證據；Wiki 程式碼可追溯到被執行的檔案 |
| P3-I11 | 以 ASP.NET Web Stack v3.2.9 原始碼節錄作為官方依據（MS50、MS51），並新增 MS52（HttpRequestValidationException）、MS53（ASP.NET Core ControllerBase，只用於 C01 的對照名稱） | MVC 5 的部分行為（驗證時機、value provider 順序、Razor 編碼）在文件頁中沒有寫明；Core 名稱不得憑記憶 |
| P3-I12 | O03 的編譯失敗練習同時以「同一組件」與「跨組件（參考已建置的 exe）」兩種方式編譯，錯誤碼分別為 CS0272 / CS0122 與 CS0200 / CS1061，兩者都自動驗證 | 讀者在同一個專案與參考別人的組件時看到的錯誤碼不同；兩種說法都必須有證據 |
| P3-I13 | K-coupling-cohesion 維持 draft，其餘 36 篇符合 Task 12 的八項條件改為 reviewed | 內聚的一般性定義沒有已登錄的可靠來源（知識衝突 #1 未解決） |
| P3-I14 | 範例與文章以 Code First 為主線（P3-D5），Database First 的 partial class + `[MetadataType]` 寫法以單元測試（UT-MB-07）驗證 MVC 繫結的部分，EDMX 流程不實作 | 沒有 EDMX 專案時不宣稱已驗證；比較教學仍需有可執行的部分 |

## 2026-12-10 Phase 4 實作決策（agent 提出，使用者可推翻）

| # | 決策 | 理由 |
|---|---|---|
| P4-D1 | 品牌常數：名稱 ARCHITECT、標語 “From Objects to Architecture.”、中文副標「從物件思維到 Web 架構」（Phase 4 指定，取代 D1 的「從物件到架構」作為網站顯示用副標；`W.SITE_TITLE` 維持不變，僅用於 `<title>`） | 使用者在 Phase 4 指令指定；不改動既有 Wiki 標題以免衍生檔與測試不一致 |
| P4-D2 | 品牌色（Midnight、Paper、Slate、Model、View、Controller）只當作基準色。淺色主題中 Model / View / Controller 的「文字用色」改為同色相的深色（#1D4ED8、#047857、#6D28D9），品牌原色只用於深色主題、填色、圖示 | 品牌原色在 Paper 背景上對比只有 1.8～2.6:1，不符合 WCAG 2.1 AA 4.5:1；在 Midnight 背景上為 6.5～9.2:1 |
| P4-D3 | 語法上色在建置時以 Python 完成（scripts/highlight.py），不使用前端或第三方上色函式庫；只上色，不改動字元（測試以去除標記後的往返比對保證） | 無外部 CDN；JavaScript 停用時仍有上色；程式碼內容不可因上色改變 |
| P4-D4 | 程式碼區塊狀態分四類顯示：已驗證（verified、verified-compile-fail、verified-browser）、依官方文件的示意（新旗標 `official`，需同時有 `sketch`）、不可單獨執行的片段（`sketch`、反例旗標 `antipattern`、對照 `core`/`efcore`/`modern`）、尚未驗證（其餘）。既有驗證標示全部保留 | Task 5 要求區分四類且不得移除既有標示 |
| P4-D5 | 全文搜尋：建置時產生 `assets/search-index.js`（NFKC、小寫、英數詞＋中日韓 bigram，單字以單字詞），前端 Vanilla JS 查詢並以 AND 合併、加權排序；以 `<script>` 載入而非 fetch JSON | 中文無空白分詞（G1）；`file://` 與子路徑都能載入；不引入第三方函式庫 |
| P4-D6 | 搜尋索引、知識圖資料只含本次建置輸出的文章：正式站只有 published，預覽站包含全部；validate 檢查 docs 的索引與 graph.json（`SITE_UNPUBLISHED_LEAK`、`SITE_INDEX_MODE`、`SITE_INDEX_FORMAT`） | Task 6、Task 10 的隔離要求；正式站不得透過資料檔洩漏未發布內容 |
| P4-D7 | Interactive Lab 定義放在 `wiki/practice/labs.yaml`（G4 的互動資料唯一來源），build 產生 lab.html 與 assets/labs.json；8 個實驗狀態一律 planned，Phase 4 不實作任何模擬 | Task 9 只要求規劃；避免提前進入 Phase 5 |
| P4-D8 | 學習路線圖的層級由 curriculum.yaml 的先修關係自動計算（無先修＝第 1 層，否則為最深先修＋1），以泳道 SVG 呈現，並附同內容的表格 | 不手動排版、不捏造關係；表格供螢幕閱讀器與窄螢幕使用 |
| P4-D9 | 路線上的單元區分「規劃中」（curriculum 有、尚無文章）與「尚未發布」（已有文章但非 published）；未上線的頁面只顯示文字，不產生連結 | 讀者能分辨內容是否存在；正式站不得連到不存在的頁面 |
| P4-D10 | 首頁統計全部由資料計算：curriculum.yaml、文章 front matter、registry.json、程式碼分類、reports/evidence。C# / Razor 區塊數涵蓋全部 Wiki 文章並在頁面上註明 | Task 3 要求不寫死數字 |
| P4-D11 | 文章頁三欄：左側章節樹（`<details>`，目前分類展開、目前頁 `aria-current`）、中間正文、右側目錄（scrollspy）；1279px 以下右欄改為正文內可收合目錄；1023px 以下左欄改為抽屜（焦點陷阱、Esc、焦點返回） | Task 4、Task 8 |
| P4-D12 | 「解析」「參考解答」開頭的引用區塊在網站上包成 `<details class="answer">`，列印時展開；Wiki 原文不變 | 練習題先思考再看答案；不改變單一知識來源 |
| P4-D13 | 需要 JavaScript 的按鈕（主題、抽屜、複製、回到頁首、篩選）在 JavaScript 停用時隱藏（`data-requires-js`），搜尋入口是連到 search.html 的連結 | 不出現無作用的假按鈕（Task 8） |
| P4-D14 | 網站瀏覽器測試（scripts/site_browser_test.py）以 `/architect/` 子路徑提供網站，模擬 GitHub Pages；任何跳出子路徑的請求視為失敗 | Task 10、Task 11 的子路徑安全要求 |

## 2026-12-10 Phase 4.1 設計重構決策（agent 提出，使用者可推翻）

| # | 決策 | 理由 |
|---|---|---|
| P4.1-D1 | 設計系統改為 V2（Premium Minimalism × Swiss Technical Editorial × Visual Learning）。以字體、間距、對齊與細線建立層級，移除工程格線背景、大部分卡片外框與實心徽章；V1 規格保留在 reports/design-system.md 作為比較 | 使用者人工驗收：首頁、設計感、文字、程式碼、學習路線 FAIL |
| P4.1-D2 | 色票以 Phase 4.1 指定值為起點（Obsidian、Surface、Structure、Ink White、Muted、Periwinkle；Model #88B5EE、View #84D6C0、Controller #BAAAFA）。淺色主題另行設計為暖白紙面與墨色，語意色降低明度（Model #1F5FAE、View #0D7360、Controller #5E43C9、連結 #3247BA），不是深色主題的反轉 | 指定色在淺色背景上對比不足；指令要求淺色模式不得機械式反轉 |
| P4.1-D3 | 首頁與學習路線使用五個 Learning Journey 階段（01 OOP、02 Web、03 MVC、04 Data Access、05 Comparison & Practice）。階段是呈現用的分組（build.py `JOURNEY`），每階段對應 curriculum.yaml 的一或多個 track；第 05 階段合併 comparisons 與 practice。curriculum.yaml 新增的 track 會自動成為新階段 | 使用者指定五階段；單元、順序、先修仍以 curriculum.yaml 為唯一來源 |
| P4.1-D4 | 首頁不再展開 17 個單元卡片，只顯示五個階段與「查看單元」連結；單元清單在 learn.html。測試「未發布單元顯示尚未發布且無連結」改在 learn.html 檢查，首頁仍檢查不得連到未發布頁面 | 使用者要求不在首頁密集展開全部單元；保留原測試的保證 |
| P4.1-D5 | 預覽站的審核狀態改由全站頂部提示說明（含篇數與狀態統計），首頁與路線不再在每個單元重複「已審查、待發布」；文章頁的中繼資料列仍標示本頁的審核狀態，學習路線表格保留「狀態」欄；正式站不顯示提示 | 降低重複標籤，同時不讓草稿被誤認為已發布 |
| P4.1-D6 | 學習路線頁分成「閱讀順序」（縱向旅程、空心節點）與「先修關係圖」（欄＝分類、列＝先修層級 L01～L12，由 curriculum.yaml 自動計算），並保留同內容的表格。連線先在來源欄向下、在目標上方的間隙轉向，同一目標的多條連線錯開入口 | 舊圖寬 2,274px，在 1440 寬時後半段看不到；指令要求區分閱讀順序與先修依賴 |
| P4.1-D7 | 閱讀順序中每個單元的圓點帶 `data-progress-slot="<ID>"`，保留給 Phase 5 的學習進度；Phase 4.1 不顯示任何進度或完成狀態 | 預留位置但不做假功能 |
| P4.1-D8 | 首頁新增兩張自撰 SVG 圖解：MVC 請求流程（Browser → Routing → Controller ⇄ Model；Controller → View → HTML 回應），以及 Model Binding（路由值 id 與表單 Name、Content 依名稱對應到 `Edit(int id, GuestbookFormViewModel input)`；`__RequestVerificationToken` 由 `[ValidateAntiForgeryToken]` 檢查，不繫結）。內容依 examples/mvc5 的 GuestbooksController 與 RouteConfig 核對，標示為靜態示意圖 | 指令要求有意義的圖解且不得畫錯資料流；不使用假互動 |
| P4.1-D9 | 程式碼區塊：語法色降為四個色相（關鍵字＝Controller 紫、型別＝Model 藍、字串＝View 綠、數字與屬性＝琥珀；Razor 另用粉紅），關鍵字不再粗體；標頭顯示語言、檔名（來自 src= 路徑）、狀態符號與文字、複製；完整狀態說明與範例路徑移到區塊下方的 figcaption | 指令要求較克制的語法色並保留語言、檔名、行號、複製、驗證狀態 |
| P4.1-D10 | 字級：介面 16px、文章正文 17px（手機 16px）、中文行高 1.85、正文寬 42rem；H1 32–42px、H2 24–28px、程式碼 14.5px（手機 13px）；首頁主標 40–104px；全部以 clamp() 依視窗縮放 | 指令建議值 |
| P4.1-D11 | 首頁兩張圖解在 639px 以下保持 30rem 最小寬度，於圖解區內水平捲動（可聚焦的 region，並顯示「圖解可左右滑動」提示），頁面本身不溢出 | 縮到手機寬度時圖中文字只剩約 8px，無法閱讀 |
| P4.1-D12 | 網站中文副標改為「從物件思維，到軟體架構。」（Phase 4.1 指定，取代 P4-D1 的「從物件思維到 Web 架構」）；`W.SITE_TITLE` 不變 | 使用者指定；AGENTS.md §1 的「從物件到架構」為原始規格，未修改 |
| P4.1-D13 | 新增 scripts/site_screenshots.py（固定 8 張比較截圖＋11 張補充）與 scripts/site_compare.py（以 Playwright 並排前後截圖）；截圖存於 reports/evidence/phase4.1/{before,round1～4,after,compare}/ | 指令要求每輪實際截圖檢查並保存前後比較 |

## 2026-12-11 Phase 4.2 視覺減法與字體規範決策（agent 提出，使用者可推翻）

| # | 決策 | 理由 |
|---|---|---|
| P4.2-D1 | 介面資訊分為 Primary／Secondary／Tertiary／Internal 四層（reports/design-system.md Part 0.1）。Internal（開發批次、P0～P2、Phase 編號、概念頁 ID、先修層級、資料檔名）不出現在一般介面，只留在網址、資料檔、原始碼與報告 | 使用者回饋：資訊過多、視覺焦點不明確 |
| P4.2-D2 | 課程單元編號（O01、M04）保留為次要資訊（側欄、學習路線、文章眉標、搜尋結果），概念頁的 K-… ID 不顯示 | 單元編號是課程順序，學習者會用來溝通；K-… 只是檔名 |
| P4.2-D3 | 學習路線的先修改寫為「建議先學：<文章名稱>」並保留連結；移除先修層級 L01～L12（閱讀清單、關係圖列標籤、表格欄位）。關係圖節點只寫名稱，SVG 以原尺寸（1:1）顯示，窄螢幕在區塊內水平捲動 | 使用者指定範例；層級是系統計算值；縮放會讓圖中文字小於 10px |
| P4.2-D4 | 預覽站的審核狀態只在三處出現：頂部提示（一句話）、文章中繼資料列（本頁狀態）、未發布單元的「尚未發布」。學習路線表格移除「狀態」欄（V2 的 P4.1-D5 保留此欄） | 37 列都是同一個「已審查、待發布」，屬重複資訊 |
| P4.2-D5 | 文章頁：眉標只留單元編號；中繼資料列為適用版本、程式碼驗證數（含示意／對照／未驗證的細項）、審核；更新日期移到文末；程式碼提示不再重複版本與數字，但「並未全部編譯驗證」的提示與 code_verified 的意義不變 | 同一頁出現三次版本資訊 |
| P4.2-D6 | 文章章節移除 01、02 編號與 OBJECTIVES 等英文標籤及 H2 上方分隔線；知識關聯、上下篇只顯示標題；本頁來源只在待處理或無法取得時標示狀態 | 使用者列出的「過多章節編號、不必要的英文眉標、無意義的分隔線」 |
| P4.2-D7 | 程式碼區塊：已驗證區塊的說明縮成「自製範例 · 範例檔 路徑」；示意、反例、對照、未驗證的區塊仍完整寫出限制。複製按鈕點擊區 ≥ 44 × 44 CSS px（實測 79.8 × 44） | 減少重複；不得隱藏未驗證的技術限制；Phase 4.1 未解問題 |
| P4.2-D8 | 首頁兩張圖解在 639px 以下改用直式版本（各自的 SVG，CSS 切換；無障礙名稱各自獨立），取代 P4.1-D11 的水平捲動 | 使用者要求手機版 MVC 流程圖使用直式排列 |
| P4.2-D9 | 首頁移除 8 個實驗的索引、五步流程與四個原則；互動實驗頁移除開發批次、證據編號，開發規格預設收合；知識庫列表移除每篇的四列關聯 ID | 這些資訊在 lab.html、文章頁或報告已有，首頁與列表只需導向 |
| P4.2-D10 | 字體 V2.1：Hero 桌面 48–64px（手機 36–44px，避免主標超出螢幕）、H1 32–40、H2 24–28（首頁區段標題同 H2）、H3 18–20、正文 17、程式碼 14.5、導覽 14、按鈕 15、輔助 12–14；10px 為絕對下限，不作為預設字級；移除等寬大寫眉標與大字距 | 使用者指定的 Typography System V2.1 |
| P4.2-D11 | 新增 ST-23（site_browser_test.py）與 scripts/site_font_audit.py：以 Playwright 量測實際渲染字級（computed font-size × transform／zoom；SVG 乘上 getScreenCTM 縮放；含 ::before/::after、表單控制項、展開的 details、手機抽屜），10 頁 × 3 種視窗 × 深淺色，任何可見文字 < 10px 即失敗 | 使用者要求不能只搜尋 CSS |
| P4.2-D12 | AGENTS.md §1 的中文副標統一為「從物件思維，到軟體架構。」；導覽的「Lab」改為「互動實驗」；來源狀態只用中文（已吸收、已驗證、待處理、無法取得），registry 的 unknown 在網站顯示為「未知」「未標示」 | 使用者確認副標；減少中英重複 |

## 2026-12-11 首頁 3D 書架決策（agent 提出，使用者可推翻）

| # | 決策 | 理由 |
|---|---|---|
| BS-D1 | 首頁「五個階段」清單改為五冊 CSS 3D 書（Vol. 01～05），不保留舊清單；每冊連到 `learn.html#stage-0N` | 使用者指定 |
| BS-D2 | 參考的 CodePen「3D Book Shelf」無法取得（web-fetch 回傳 403；以瀏覽器開啟被權限拒絕），所以沒有看過其程式碼、視覺或授權。書架為獨立實作，不宣稱重現，也不嵌入 iframe | 使用者要求查核授權並誠實記錄；授權未知時不得複製 |
| BS-D3 | 資料只來自 `journey_stages(curriculum)`：中文名稱、單元數、分類色由 curriculum.yaml 計算；英文主題與 SVG 圖示寫在 build.py（`JOURNEY`、`BOOK_ART`），屬於呈現層。第五冊英文改為「Compare & Build」 | 不新增資料來源；英文書名屬於版面文案 |
| BS-D4 | 封面只放 ARCHITECT、冊號、英文主題、自製 SVG；中文名稱與單元數放在書下方；不放單元 ID、說明段落 | 使用者指定的資訊減法 |
| BS-D5 | 移入效果只寫在 `@media (hover: hover)`；鍵盤 `:focus-visible` 套用相同效果；觸控裝置點一下就前往 | 手機不能依賴 hover；鍵盤必須有可見回饋 |
| BS-D6 | 靜止角度 rotateY(24deg)（手機 18deg）露出書脊；翻開角度 -38deg；不自動旋轉、不彈跳；reduced-motion 沿用全域規則 | 角度更大時封面文字的透視縮小會低於 12px；使用者禁止自動旋轉與彈跳 |
| BS-D7 | 版面：桌面 5 冊一列；≤1023px 3＋2；≤639px 2 欄（第五冊置中）。書色在兩個主題相同，書架、陰影與紙色依主題切換 | 使用者指定；書色是分類識別，不應隨主題改變 |
| BS-D8 | ST-23／site_font_audit 的 transform 縮放改為：有任何 transform 時，再取 `getBoundingClientRect` 與 offsetWidth／offsetHeight 比值的最小值，以量到 rotateY 造成的透視縮小。封面品牌字因此從 13px 調為 14px（實測靜止時最小 12px） | 原本只乘上 2D scale，量不到 3D 透視；不得降低 12px 輔助字標準 |
| BS-D9 | 新增 ST-24（首頁書架）：3 種視窗 × 深淺色的顯示、連結目標存在、移入翻開與恢復、移入時不重疊、字級、鍵盤 Enter、點擊、觸控、reduced-motion；ST-21 另檢查正式站書架只連到 learn.html、不含 lessons/ 連結 | 使用者列出的測試項目；正式站與預覽站隔離 |

## 2026-12-11 Design V3.0 與互動書本決策（使用者選定方向；細節由 agent 提出，使用者可推翻）

| # | 決策 | 理由 |
|---|---|---|
| V3-D1 | 視覺方向：Swiss Editorial 50%（版面、格線、字體、層級）、Modern Library 25%（書籍與紙面）、Japanese Minimalism 15%（留白、資訊減法）、Neo Bauhaus 10%（幾何封面、焦點）；以瑞士編輯風為骨架，其餘各負責一個層面 | 使用者指定的設計方向與權重；避免四種風格無區別混合 |
| V3-D2 | 色票採使用者提供的 Light／Dark Edition 起始色（Paper #F5F3ED、Ink #20211F、Cobalt #234BB8；Charcoal #171916、Warm White #F0EDE3、Cobalt Light #A5B9F2），次要文字與語意色依對比微調；深色不是淺色的反轉 | 使用者指定；ST-17 對比檢查 |
| V3-D3 | 五冊封面色採建議色（#254CA5、#3A726D、#655194、#526B46、#A35D3E），兩個主題共用；封面文字一律用 #FAF8F2，淺色強調色只用於圖形 | 分類識別不隨主題改變；第 5 冊的淺色強調字對比不足 4.5:1 |
| V3-D4 | MVC 角色以形狀加顏色區分：品牌標誌與 MVC 封面中方形＝Model、圓形＝View、三角形＝Controller；全系列共用一個訊號色 #E3A93B | 不得只依賴顏色；包浩斯幾何 |
| V3-D5 | 按鈕改為直角（3px）墨色外框、圓角 token 改為 3／4／6px、導覽目前頁改為底線、程式碼區塊頂端 2px 墨色線、Hero 去除光暈；不新增大型編號、卡片、徽章或雙語眉標 | 瑞士編輯風的精準與秩序；Phase 4.2 的減法不倒退 |
| V3-D6 | 每冊書拆成三個獨立操作：button.book-toggle（翻開／闔上）、div.book-spread 內的章節 a（每章一個連結）、a.book-stage（前往學習階段）；舊版整本書是一個 a 的結構取消 | 不得在 a 內嵌 a、button 內嵌互動元件；三種操作責任明確 |
| V3-D7 | 攤開的左右頁是 2D HTML，疊在 3D 紙面上，在封面翻完後淡入；3D 書本全部 aria-hidden 且 pointer-events: none | 文字清晰、可點擊、可被輔助科技讀取；避免 3D 變換中的連結命中偏差 |
| V3-D8 | 立體書以攤開尺寸繪製（一頁 16rem × 22rem），闔上時 scale 縮小；每列上方預留攤開所需的高度 | 攤開後文字是原尺寸（≥ 12px），攤開不推動版面 |
| V3-D9 | 狀態：一次只開一冊；滑鼠進入 140ms 翻開、離開整冊（含雙頁）300ms 後闔上；點擊／觸控／鍵盤開啟的書不因滑鼠離開而闔上；Esc 與「闔上」把焦點還給書本；焦點離開才闔上；「點外面闔上」用 click | 使用者列出的穩定性要求；手機上 pointerdown 先闔上會造成版面移動、點擊落空（實測發現） |
| V3-D10 | 攤開時書本浮起 2.5rem 離開書架；雙頁會蓋住相鄰的書，但書下方的說明與「前往學習階段」永遠不被遮住，滑鼠移到被蓋住的書的書名即可切換 | 第一版浮起 14px 時，第 1 冊攤開後完全蓋住第 2 冊，滑鼠無法移到第 2 冊（ST-25 實測發現） |
| V3-D11 | 手機（≤639px）不做雙頁攤開：點書本後該冊占整列，左頁與右頁改為上下連續的紙頁；「闔上」放在目錄之後（Tab 順序與視覺一致） | 使用者允許的手機替代方案；Tab 先進入章節 |
| V3-D12 | 正式站書內目錄：未發布單元只列 curriculum 的單元名稱與「尚未發布」，不輸出文章標題、摘要或連結（與學習路線頁相同）；ST-21 檢查 | 預覽站與正式站隔離 |
| V3-D13 | 測試：ST-24 改為預設狀態檢查；新增 ST-25 以實際滑鼠移動、點擊、鍵盤、觸控驗證翻開、保持、切換、闔上、焦點、遮擋、字級（含翻開途中）、書頁對比；FONT_JS 新增「祖先透明度 < 0.02 視為不可見」。只安裝 Chromium，Firefox 與 WebKit 未驗證 | 使用者要求以實際操作測試，不只檢查 class；不得宣稱未測試的瀏覽器 |


## 2026-12-12 V1.0 Beta 首次公開發布決策（使用者授權 Git 與部署）

| # | 決策 | 理由 |
|---|---|---|
| R1-D1 | 移除首頁書本下方的灰色承托線（`.book-item::after` 書架層板與 `--shelf`、`--shelf-shadow` 變數），只保留書本自身的地面陰影；其他版面不變 | 使用者指定；比較圖 `reports/evidence/release-v1/public/shelf-line-before-after.png` |
| R1-D2 | 37 篇 reviewed 文章（17 lesson + 20 concept）經使用者批次核准，一次改為 published；`tests/test_phase2_rules.py` 的 `APPROVED_BATCHES` 記錄批次「2026-12-12 V1.0 Beta」，核准外的 published 會讓測試失敗；`updated` 日期不變（內容未改） | AGENTS.md §6 D14 階段性批次審核；使用者選擇「Approve all 37」 |
| R1-D3 | Commit 作者使用 GitHub noreply 信箱，只設定在本專案的 repo-local git config；全域設定不變 | 使用者選擇；個人信箱不得進入公開歷史 |
| R1-D4 | 測試證據的截圖、影片與比較圖只保留在本機（.gitignore `reports/evidence/*/`），只提交 build 需要的 `*-latest.json`、文字紀錄與一張承托線前後比較圖 | 避免大型二進位檔與可能含本機路徑的影像進入公開倉庫 |
| R1-D5 | Repository 由使用者手動建立（https://github.com/whitetine/ARCHITECT，Public）；agent 只設定 origin 與 push，不重新建立、不 force push | 使用者指定 |
| R1-D6 | GitHub Pages 採 main 分支 `/docs`（含 `.nojekyll`），不使用 GitHub Actions；公開網址 https://whitetine.github.io/ARCHITECT/ | AGENTS.md §10 建議；避免與分支部署衝突 |
| R1-D7 | 分支策略：main 只放已驗證的穩定版本；日常開發在 develop，驗證後合併回 main；發布點以 annotated tag 標記（第一版 `v1.0.0-beta`） | 使用者指定 main 保持穩定 |
| R1-D8 | ST-21 改寫為「有內容的正式站」檢查：lessons 等於已發布 ID、未發布 ID 不外洩、書內章節連結數等於已發布 lesson 數、搜尋／知識庫／學習路線可用、無 noindex、有 .nojekyll；另以 scratchpad 腳本對公開網址做 10 項線上驗收（結果 `reports/evidence/release-v1-live.json`） | 原 ST-21 假設正式站沒有文章；Push 成功不等於網站上線，必須驗證實際網址 |

## 2026-12-14 Phase 5.1B 後端基礎建設決策（V2.0 Azure；使用者指定架構，細節由 agent 提出）

| # | 決策 | 理由 |
|---|---|---|
| P51B-D1 | V2.0 正式資料來源為 Azure SQL Database + ASP.NET Core 10 Web API，取代 Supabase／IndexedDB-only 方案；IndexedDB 只作離線草稿與快取。公開教材仍以 LLM Wiki 為唯一來源，不搬進資料庫 | 使用者指定；避免兩套正式資料來源 |
| P51B-D2 | 後端放在 `backend/`（`ARCHITECT.slnx`、`Architect.Api`、`Architect.Tests`），與 `examples/mvc5/` 完全獨立；使用 controllers，不引入額外抽象層 | .NET 10 SDK 的 `dotnet new sln` 預設產生 .slnx；教學專案與正式後端版本不同（MVC 5／EF6 vs Core 10／EF Core 10） |
| P51B-D3 | `GET /api/health` 不連資料庫 | 避免公開請求喚醒 Serverless 資料庫、消耗免費額度 |
| P51B-D4 | 套件：EF Core SqlServer 10.0.16 + Microsoft.Data.SqlClient 6.1.8（明確指定）。6.x 內建 Azure.Identity，Managed Identity 不需要 `Microsoft.Data.SqlClient.Extensions.Azure`；升級到 7.x 以上時必須加入該套件 | 查核 nuspec 相依；雲端實測成功 |
| P51B-D5 | 資料庫診斷 `GET /api/diagnostics/database`：預設 404；需要 App 設定開關、≥ 32 字元金鑰、相同的 `X-Diagnostics-Key`；固定時間比對；結果快取 30 秒；回應不含名稱或錯誤細節。驗證完成後刪除設定 | 使用者要求受限制、驗證後移除或限制存取；不讓公開請求不斷喚醒資料庫 |
| P51B-D6 | 探測失敗一律回 503（攔所有例外，呼叫端取消除外），細節只寫入伺服器日誌；開啟免費的檔案系統容器日誌（3 天、100 MB） | 第一次部署時未預期的例外變成 500；沒有日誌就無法得知原因 |
| P51B-D7 | 不開 `InvariantGlobalization`；由測試防範 | 第一次雲端診斷實際失敗：SqlClient 丟出「Globalization Invariant Mode is not supported」 |
| P51B-D8 | 連線字串只來自環境（App Service 設定／User Secrets／環境變數）；Connect Timeout 少於 60 秒時提高到 60 秒 | 不提交秘密；Serverless 從暫停恢復實測約 40 秒以上 |
| P51B-D9 | CORS 正式只允許 `https://whitetine.github.io`（不含路徑）、只開放 GET；Development 另允許 localhost:8000／8001；不使用 AllowAnyOrigin。CORS 不是身分驗證或權限 | 使用者指定；Origin 不包含路徑 |
| P51B-D10 | `architect-api` 只有 CONNECT（agent 未授權）；之後 Runtime 身分只給應用程式 schema 的 DML，Migration 由另一個身分執行，不在啟動時自動 Migrate；`AllowAllWindowsAzureIps` 暫時保留，收斂需使用者核准 | 使用者的最小權限規範；避免為了方便授予 db_owner |

## 2026-12-14 Phase 5.0 多章節知識架構決策

| # | 決策 | 理由 |
|---|---|---|
| P50-D1 | 新增 `wiki/chapters.yaml` 作為 Chapter → Volume → Lesson → Concept 的唯一來源；CH08 的五冊從 build.py 的 JOURNEY 常數逐字搬入，封面圖形與顏色成為資料欄位（art、color）；SVG 圖形仍在 build.py | 使用者要求以資料驅動生成章節與書本；冊是教學結構，圖形是呈現層 |
| P50-D2 | CH08 保留既有 lesson ID、網址、錨點與書本 ID（lesson_id_prefix、anchor_prefix 為空字串）；之後的章節一律使用 `CHnn-` 與 `chnn-` 前綴 | 不破壞 V1.0 已公開的網址；避免各章都有 O01 而衝突 |
| P50-D3 | 章節有 draft／published 狀態；正式站只呈現 published 章節，未發布章節的單元名稱、冊名與文章都不輸出；已發布文章屬於 draft 章節時 validate 報錯 | 與文章的發布規則一致；虛構或未審核的教材不得進入正式站 |
| P50-D4 | 只有一章時輸出與 V1.0 逐位元組相同；兩章以上時首頁每章一個書架、學習路線每章一組階段，並加章節標題。不重新設計首頁；多章節的文案與標題樣式等第二章實際上線時再決定 | 使用者要求不得重新設計已驗收的首頁 |
| P50-D5 | 概念頁（K-*）全站共用，不屬於任何章節，可以跨章節引用；lesson 的先修也可以跨章節 | 同一概念在多章出現，只維持一份 |
| P50-D6 | 以虛構的 CH99（tests/fixtures/chapter2，標明測試用）在暫存複本中驗證第二章節；validate 只接受 wiki/ 內的 curriculum。CH08 的章名未提供，title 為 null，不自行命名 | 使用者要求以 fixture 驗證且不得捏造其他章節教材或名稱 |

## 2026-12-14 Phase 5.1C 資料庫 Schema 與權限決策（設計與本機驗證；套用 Azure 需使用者核准）

| # | 決策 | 理由 |
|---|---|---|
| P51C-D1 | 14 張表（Identity 1、Library 4、Snippet 4、Learning 3、Workspace 2），全部在 `app` schema；文章、章節、題目只存穩定 ID，不存全文 | 使用者列出的模組；Wiki 是教材唯一來源；不建立沒有需求的表 |
| P51C-D2 | 建議 ASP.NET Core Identity（Guid）＋只用外部登入（GitHub／Microsoft）＋ API 簽發的短效 Bearer 與輪替式 refresh token；本次不建立身分資料表，UserProfiles.UserId 等於日後的使用者 ID | 前端（github.io）與 API（azurewebsites.net）跨站，第三方 Cookie 不可靠；F1 不支援自訂網域；避免預先建立與最終方案不相容的表。需使用者決定 |
| P51C-D3 | 主鍵為 EF Core 產生的循序 GUID；時間為 datetime2(3) UTC，由 DbContext 設定 | 避免可列舉的 ID 與索引分裂；時間一致 |
| P51C-D4 | 每張表都有 UserId；子表以 (UserId, 父Id) 複合外鍵參照父表的替代鍵 | 資料庫層級保證父子同一使用者；查詢篩選與日後的 RLS 一致簡單 |
| P51C-D5 | UserProfiles 到各根表為 NO ACTION；CASCADE 只在同一聚合內；刪除帳號依 delete-user-data.sql 在單一交易內完成；Collections→Bookmarks 用 NO ACTION | 避免誤刪連鎖清空、避開多重連鎖路徑限制；複合外鍵不能 SET NULL |
| P51C-D6 | EF 全域查詢篩選（未登入時查不到任何資料）＋ SaveChanges 拒絕寫入他人資料並禁止修改 UserId；API 不接受前端傳入 UserId | 跨使用者隔離的縱深防禦 |
| P51C-D7 | Row-Level Security 列為後續選項，不在本次實作 | 三層隔離已足夠；RLS 需要每條連線設定 session context |
| P51C-D8 | rowversion 樂觀並行控制（UserProfiles、Collections、Notes、Snippets、PlaygroundProjects）；ClientRequestId 唯一索引防重複提交（作答必填） | 多分頁編輯與冷啟動重試 |
| P51C-D9 | Runtime 角色 app_runtime：app schema 的 SELECT／INSERT／DELETE，UPDATE 只給 10 張可修改的表；作答紀錄、作品版本、SnippetTags 不可修改；dbo（含 Migration 歷史）無權限；無 DDL、無 db_owner | 最小權限；LocalDB 以同名 WITHOUT LOGIN 使用者驗證 |
| P51C-D10 | Migration 以 `dotnet ef migrations script --idempotent` 產生 SQL，連同 rollback 放在 database/schema/，經使用者審查後由 Migration 身分執行；API 不在啟動時 Migrate；設計階段連線只指向 LocalDB | 可審查、可重複、與 Runtime 身分分離 |
| P51C-D11 | 本機 Entra（Active Directory Default）可連線，但身分是 dbo；日常開發與測試用 LocalDB，不以管理員身分開發 | 管理員身分會掩蓋權限問題，且可能誤改 Schema |
| P51C-D12 | LocalDB 整合測試在 CI（環境變數 CI）與非 Windows 自動略過；GitHub Actions 後端 CI 只做 restore／build／test／弱點掃描／Migration 一致性，無 secrets、不部署 | CI 不得連正式資料庫或持有憑證 |
| P51C-D13 | 全文檢索第一版用 LIKE（只在使用者自己的資料中），需要時再以 Migration 建立 Azure SQL 全文索引（1028） | 個人資料量小；LocalDB 不支援全文檢索；已確認 Azure 支援 |
| P51C-D14 | 防火牆建議：先補 18 條 possible IP 規則，測試後再移除 AllowAllWindowsAzureIps；本次只提計畫 | 只靠 13 條規則在平台換 IP 時會中斷；不得未經核准移除規則 |

## 2026-12-14 V2.0 Interactive Learning Foundation：使用者決策（IL-D1～IL-D5）

| # | 決策 | 本階段的處理 |
|---|---|---|
| IL-D1 | 原則上接受 GitHub 與 Microsoft 第三方登入；開發前須完成架構審查：OAuth/OIDC、Token 簽發、驗證、更新、撤銷、登出、帳號連結，並區分 ASP.NET Core Identity 與 OAuth/OIDC 授權伺服器的責任；不得自創不安全的 Token 協定 | 只列出審查範圍（reports/auth-review-scope.md），不實作會員功能 |
| IL-D2 | 資料庫 Migration 延到第一個真正需要會員資料的功能 | 本階段不對正式 Azure SQL 套用 Schema |
| IL-D3 | 防火牆採選項 A（建議方案）；實際變更需使用者另外明確核准 | 2026-12-14 唯讀重查：差異未變（13／31／缺 18）；指令與復原見 azure-firewall-review.md §7；沒有變更 |
| IL-D4 | 以唯讀方式釐清自動暫停延遲（文件 15 分鐘、資源 60 分鐘）；確認安全且保留免費方案才提出變更 | 免費方案文件寫明延遲固定 15 分鐘、不能變更；不提出變更（azure-firewall-review.md §8） |
| IL-D5 | Chapter 08 暫定顯示名稱「物件導向與 MVC 架構」，是暫定教學分類，不得呈現為課程正式章名 | chapters.yaml 加 title 與 title_note；凡顯示章名之處同時顯示附註（知識圖譜；多章節時的首頁與學習路線）；單一章節時首頁與學習路線不顯示章名，輸出不變 |

## 2026-12-14 Phase 5.5 Visual Debugger 決策（agent 提出，使用者可推翻）

| # | 決策 | 理由 |
|---|---|---|
| P55-D1 | 實驗資料以 YAML 存在 `wiki/practice/experiments/`（唯一來源）。每步只寫變化（delta），建置時編譯成每一步的完整狀態；瀏覽器只顯示已計算好的狀態 | 新增實驗＝新增資料檔＋重建；前進、後退、跳轉在建構上就一致，不需在瀏覽器模擬執行 |
| P55-D2 | 程式碼不寫在 YAML，一律取自 examples/ 的 `#region wiki:*`。驗證狀態由證據計算：編譯（證據 PASS 且雜湊相同）＋至少一項執行比對（expected-output、IIS Express 流程紀錄依序出現、KV／UT／HT／BT 測試 PASS），全部通過才標「已驗證」 | 區分編譯驗證、實際執行結果與預定義的教學模擬；不能只因「能編譯」就宣稱步驟正確 |
| P55-D3 | 每個實驗宣告需要的面板（locals、stack、heap、console、http、modelstate、db），建置時檢查：宣告了沒用到、用到沒宣告都報錯 | 只顯示實驗需要的面板，避免頁面雜亂 |
| P55-D4 | 物件與參考（heap）、呼叫堆疊以「簡化的概念模型」呈現並在頁面說明；JavaScript 只用 textContent，不使用 eval、不執行使用者輸入的程式碼 | 不得宣稱 JavaScript 是 C# 執行環境或除錯器；安全 |
| P55-D5 | 實驗頁為 `lab/<id>.html`；`lab.html` 改為互動實驗入口（workspace）；移除 `wiki/practice/labs.yaml` 規劃清單，規格移到 reports/visual-debugger-spec.md；不列出尚未開發的功能 | 已實作的實驗資料取代規劃清單；不放假按鈕 |
| P55-D6 | 為「封裝」實驗新增 examples/oop/Architect.Oop/O03/EncapsulationDemo.cs，並納入 expected-output | 讓封裝實驗的主控台輸出也有實際執行紀錄可比對 |
| P55-D7 | 手機版控制列固定在畫面底部；順序為說明 → 程式碼 → 面板；文章頁的「相關知識」加入「互動實驗」群組 | 單手操作；先讀說明再看程式碼；從文章可以進入實驗 |

## 2026-12-14 Phase 5.7 Knowledge Graph 決策（agent 提出，使用者可推翻）

| # | 決策 | 理由 |
|---|---|---|
| P57-D1 | 採用 SVG + Vanilla JS，不使用 D3.js（ISC）或 Cytoscape.js（MIT） | 43 個節點不需要函式庫；SVG 節點可取得焦點並帶 aria-label；樣式沿用 Design System；沒有授權、版本與 CDN 問題（比較見 knowledge-graph-spec.md §2） |
| P57-D2 | `assets/graph.json` 改為 schema v2，由 chapters.yaml、curriculum、front matter、backlinks 推導；只收本次建置收錄的文章與可見章節，未收錄的文章不產生節點也不出現在關聯中；移除 v1 的來源節點（cites） | 不另外維護節點清單；比 v1 更嚴格地防止未發布內容外洩；來源已有 sources.html |
| P57-D3 | 版面在建置時以確定性的力導向配置計算，橫式（x、y）與直式（tx、ty）各一份；手機直式畫面使用直式版面 | 瀏覽器不需物理模擬；重建結果相同；手機不必把橫向的圖擠進 390px |
| P57-D4 | 節點圖形與文字以螢幕像素為單位（像地圖標記），縮放只改變距離；預設只顯示章節與冊的名稱、關聯線低對比、「內文連結」預設關閉；選取後標亮一階鄰居 | 預設資訊量適中；文字永遠 ≥ 12px |
| P57-D5 | 先修（實線箭頭）、相關（虛線）、內文連結（點線）、屬於（細線）分開篩選與呈現；節點類型以形狀區分（長方形、方形、圓、菱形） | 使用者要求先修與一般相關分開；不只依賴顏色 |
| P57-D6 | 頁面為根目錄的 `graph.html`，主導覽標示在「互動實驗」；入口在互動實驗頁與知識庫頁；首頁不加入口以外的內容 | 首頁維持簡潔；知識庫原本的「規劃中」區段改為入口 |
| P57-D7 | 伺服端產生的「關聯清單（文字版）」作為非圖形替代介面，沒有 JavaScript 也可讀 | 鍵盤與螢幕閱讀器使用者不必操作圖形 |
| P57-D8 | validate 新增 `SITE_GRAPH_DANGLING`（關聯端點不存在），並把 `SITE_UNPUBLISHED_LEAK` 擴大到所有課程單元與概念頁節點 | 正式站不得出現未發布文章 |

## 2026-12-15 Phase 5.5R Visual Debugger 人工驗收改善（agent 提出，使用者可推翻）

| # | 決策 | 理由 |
|---|---|---|
| P55R-D1 | schema_version 維持 1；新增的鍵都是選填：實驗的 `view`（memory／flow／binding／ef，未寫時依面板推定）、步驟的 `stage`／`carry`、情境的 `binding` | 舊資料不必改就能編譯；新增實驗不需要一次學會全部欄位 |
| P55R-D2 | 每個實驗只有一個主要視覺化（依 view），其餘面板放在「詳細資料」或收合 | 人工驗收：資訊太多、看不出重點；依主題呈現（參考箭頭、分層流向、值與參數對應、記憶體與資料庫） |
| P55R-D3 | 「之前 → 之後」的變化由編譯器從相鄰兩步的完整狀態計算（diff），不手寫 | 與狀態保證一致；前進、後退結果相同 |
| P55R-D4 | 每步的主要說明 ≤ 60 字，其餘移到可展開的 note（由測試檢查） | 人工驗收：說明太長；直接進入的讀者仍看得到完整說明 |
| P55R-D5 | Model Binding 的值狀態依 MVC 5 DefaultModelBinder 的順序（表單 → 路由 → 查詢字串，不分大小寫）推導；新增「路由與表單同名」情境，以 HT-25 的 IIS Express 紀錄驗證 | 同名時誰優先是常見誤解，而且有實際執行證據可比對 |
| P55R-D6 | MVC 流向圖固定 6 層，Service 以虛線框標示並註明「MVC 本身不要求 Service 或 Repository」 | 範例用了 Service，但不能把它教成 MVC 的必要元素 |
| P55R-D7 | 桌面以步驟按鈕列跳步，窄螢幕保留範圍滑桿；控制列不得比畫面寬（否則行動版瀏覽器會把固定控制列推出畫面） | 直接跳到任一步；本次測試發現的手機問題 |

## 2026-12-15 Phase 5.7R Knowledge Graph 人工驗收改善（agent 提出，使用者可推翻）

| # | 決策 | 理由 |
|---|---|---|
| P57R-D1 | 改為三種檢視：焦點（預設）、學習路徑、全覽；不再一次畫出全部節點 | 人工驗收：密度過高、看不出教學意義；三種檢視各回答一個問題（這一頁與誰有關／先學什麼／全部有哪些） |
| P57R-D2 | 畫面上一對頁面只畫一條線，依「先修 > 相關 > 內文連結」取最強的一種，其餘列為原因；「屬於」以分組表示；graph.json（schema v2）資料不刪減 | 372 條關聯只連接 146 對頁面，重複的線是密度的主因 |
| P57R-D3 | 版面固定（建置後依文字寬度排列），節點不可拖曳；拖曳背景平移 | 拖動節點沒有教學意義，且會造成重疊；固定版面才能保證名稱不重疊（KG-08 檢查 148 個畫面） |
| P57R-D4 | 一般滾輪捲動頁面，只有 Ctrl／⌘＋滾輪、雙指或按鈕縮放；縮放下限讓名稱 ≥ 12px | 避免滾輪陷阱；字級規範 |
| P57R-D5 | 學習路徑只使用「建議先學」關聯；「相關」不放進路徑；資料不足時顯示說明，不推測 | 不把相關當成先修 |
| P57R-D6 | 深層連結 `#focus=ID`、`#path=ID`、`#atlas`；章節篩選只在多章節時出現 | 可分享；減少單一章節時的控制項 |
| P57R-D7 | 手機版焦點檢視為直式一欄（分組標題代替連線），畫布高度隨內容，節點名稱也是點擊目標 | 手機不需要平移；本次測試發現點名稱沒有反應 |

## 2026-12-15 Compact Editorial UI Refinement（agent 提出，使用者可推翻）

只改 `templates/assets/style.css`；HTML、JS、Python 建置與資料都沒有變更（docs/ 的 HTML 逐位元相同）。詳見 reports/compact-ui-report.md。

| # | 決策 | 理由 |
|---|---|---|
| CE-D1 | `--section-y` 由 64–120px 改為 40–64px；Footer 上外距由 `--section-y` 改為 32px，內距縮小；首頁最後一個區段底部只留 24px | 首頁統計與 Footer 之間的空白來自「區段底部 120px＋Footer 上外距 120px＋Footer 內距 48px」三層疊加，不是單一規則 |
| CE-D2 | 正文寬 `--measure` 42rem → 45rem（720px）；文章三欄的間距與最大寬度縮小 | 參考網站正文寬 660–800px；16px 時約 44 個中文字 |
| CE-D3 | 文章正文 17 → 16px（行高 1.8）；導言 18 → 17px；首頁導言改用 16px | 使用者建議 15–16px；參考網站正文多為 16px |
| CE-D4 | Hero 顯示字 48–64 → 40–48px；階段編號 40–64 → 28–40px；統計數字改用 H1 字級 | 減少裝飾性大字；資訊層級靠字重與位置，不靠尺寸 |
| CE-D5 | 移除膠囊形（`--radius-pill`）：標籤、搜尋框、篩選、解答按鈕、圖示按鈕、VD 階段標示改為 3px 圓角或左側細線；眉標不再全大寫、大字距 | 使用者列為 AI 網站特徵；瑞士編輯風以直角與細線為主 |
| CE-D6 | 書架上方保留空間少 16px（攤開時可蓋過標題下方外距）；其餘保留，因為攤開的書需要這個高度 | 首頁剩下的 150px 空白就是這個保留區；再縮會讓攤開的書蓋過標題文字 |
| CE-D7 | Visual Debugger：控制按鈕、步驟按鈕、情境按鈕改為透明底；縮小頁首與區塊間距。Knowledge Graph：圖譜框改為上下細線、工具列與詳細面板變窄、詳細資訊的關聯改為左側細線清單、畫布高度隨視窗（30–40rem） | 減少重複外框，讓程式碼、視覺化與圖譜成為主體；不新增操作或面板 |

## 2026-12-15 Obsidian-inspired Knowledge Graph 改版（agent 提出，使用者可推翻）

使用者指示：Knowledge Graph 像固定流程圖、少量節點占大量空間、側欄文字過多、缺乏探索感。只重建圖譜的前端視覺化與互動；知識資料（graph.json schema v2、43 個節點、414 條關聯）不變。詳見 reports/obsidian-graph-redesign.md。

| # | 決策 | 理由 |
|---|---|---|
| OG-D1 | 只採用 d3-force 3.0.0（含相依的 d3-dispatch、d3-quadtree、d3-timer 3.0.1，ISC），以 npm 原始 min 檔串接成本機檔 `assets/vendor/d3-force-3.0.0.bundle.min.js`，sha256 與授權記錄在 `vendor/third-party.json`、`LICENSE-d3.txt`；不使用 d3-selection、d3-drag、d3-zoom | 物理模擬（link、many-body、center、x／y、collide、冷卻後自動停止）是本次需要、自行實作成本最高的部分；拖曳、平移、縮放以 Pointer Events 自行實作（約 150 行），才能保留「一般滾輪不攔截」的規範，也少 3 個套件。d3-force 3.0.1 只差 UMD 包裝，固定 3.0.0。不使用 CDN |
| OG-D2 | 三種模式改為：全域圖譜（預設，力導向、全部 43 個節點）／局部圖譜（以一頁為中心，深度 1～3，力導向）／學習路徑（保留原本的方向性分欄）；連按兩下或按 L 進入局部圖譜 | 規格要求預設為全域知識網絡；局部圖譜取代原本的「焦點」與「展開第二層」；學習路徑只用先修，維持階層版面 |
| OG-D3 | 移除「全覽」分頁：全域圖譜加上伺服端產生的文字版關聯清單取代它；舊網址 `#atlas` 轉到 `#global`、`#focus=ID` 轉到 `#local=ID` | 全覽的工作（看到全部頁面、依冊分組）由全域圖譜與清單完成；舊連結仍可用 |
| OG-D4 | 全域圖譜預設也畫「只有內文連結」的節點對（最淡、點線）；「屬於」畫成最淡的實線；先修 → 相關 → 內文連結 → 屬於依序變淡 | 規格要求所有關聯都可看見、次要關聯預設低透明度；一對頁面仍只畫一條線（146 對 + 42 條屬於 = 188 條），graph.json 不刪減；可在設定中關閉 |
| OG-D5 | 節點大小依實際畫出的關聯數放大（上限 1.9 倍）；形狀區分類型：課程單元＝實心圓、概念頁＝空心菱形、冊＝方形、章節＝橫向長方形（外框）；顏色為低彩度的冊色 | 規格：不只靠顏色區分；章節原本是墨色實心方塊，深色主題中過重 |
| OG-D6 | 名稱固定 14px（不隨縮放變小），依縮放、滑過／選取與碰撞漸進顯示；每個名稱依序嘗試下、上、右、左四個位置，必須完整在畫布內、不壓在其他名稱與節點上、不被浮動面板蓋住；局部圖譜的中心頁與目前滑過／選取的頁面一定顯示名稱，必要時可蓋在淡化（不透明度 0.2）的背景節點上 | 規格：名稱漸進顯示、不可縮到看不清楚；人工驗收要求 14–15px。中心頁在密集的深度 3 局部圖譜中找不到空位時，蓋在淡化節點上比隱藏中心頁名稱更好（測試 KG-08 的例外只限這兩種名稱） |
| OG-D7 | 工具列只放：模式、搜尋、設定、縮小、放大、符合畫面、重設、最大化；其餘集中在可收合的設定面板（篩選／局部圖譜／顯示／力四段，只有「篩選」預設展開）；詳細資訊預設收合，選取時才出現 | 規格的 UI 減法 |
| OG-D8 | 最大化以 CSS（fixed、占滿視窗、Esc 還原）實作，不使用 Fullscreen API；最大化時滾輪直接縮放、單指拖曳平移 | Fullscreen API 在 iOS Safari 不支援一般元素；最大化時沒有頁面可捲動，不會形成滾輪陷阱 |
| OG-D9 | 拖曳節點時以 fx／fy 固定在指標位置並以 alphaTarget 0.3 重新加熱，放開後解除固定、冷卻後計時器自動停止；prefers-reduced-motion 時同步算完再顯示，沒有自動移動與鏡頭動畫 | 規格要求真實物理模擬、穩定後不耗用 CPU；KG-09／18 量測冷卻後 2 秒 CPU ≈ 0 |
| OG-D10 | 浮動的詳細資訊在畫布右側時，「符合畫面」與「移到中央」都扣掉面板寬度；局部圖譜的其他頁面往中心頁聚集（forceX／forceY 以中心頁為目標） | 測試發現名稱跑到面板下方、窄畫面中心頁貼在邊緣 |

## 2026-12-15 閱讀容器與字級密度調整（agent 提出，使用者可推翻）

人工驗收：左右留白過多、正文字級太小、部分資訊過於密集、容器寬度不符用途、圖譜側欄文字密集。只改 `templates/assets/style.css`（與上方圖譜改版同一次提交）。

| # | 決策 | 理由 |
|---|---|---|
| UI-D1 | 三種容器：Reading 800px（文章正文 `--measure`）、Browse 1248px（學習路線、知識庫、互動實驗入口、搜尋）、Wide 1408px（知識圖譜、Visual Debugger、來源）；依 `body` 的頁面類別設定 `--container`。首頁維持 1184px | 使用者指定的三種寬度與分配；首頁的互動書本依原寬度設計，不在本次範圍 |
| UI-D2 | 左右內距 `--gutter` 改為 clamp(20px, 8px + 2.2vw, 40px)：1440px 時 40px、1024px 時約 30px、手機 20px | 使用者：桌面 32–40px，響應式調整 |
| UI-D3 | 文章正文 17–18px（手機 17px）、導言 18–19px；清單標題 18–20px、清單摘要 16px；次要資訊 `--fs-xs` 13 → 14px、`--fs-sm` 14 → 15px（表格 15px）；圖譜名稱 14px；放大清單與表格的行距與列間距 | 使用者建議值；CE-D3 把正文縮為 16px，本次人工驗收認為太小，因此推翻 CE-D3 |
| UI-D4 | 知識圖譜詳細資訊：寬 19 → 22rem、內距加大、標題 18–20px、原因標籤 12 → 14px、各組之間加大間距、操作列下加細線 | 人工驗收：側欄文字過於密集；不刪減摘要、關聯原因與文章連結 |
| UI-D5 | 互動書本內維持原本的 `--fs-xs`／`--fs-sm`（以元件層級 token 覆寫） | 書頁尺寸固定，字級變大會讓目錄溢出；書本不在本次調整範圍 |
