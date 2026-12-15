# ARCHITECT Wiki 操作日誌

append-only。條目格式：`## [YYYY-MM-DD] <task> | <標題>`，日期採 Asia/Taipei 時區。查最近 5 筆：`grep "^## \[" wiki/log.md | tail -5`

## [2026-12-06] plan | Phase 0 規格審查

- 任務：審查 AGENTS.md 的衝突與缺漏，檢查來源可否存取，規劃 Wiki 分類、UI/UX、工作流程與分階段計畫。
- 來源：MT01、MT02 可讀；S01 回傳 403；S02 可讀，取得系列 0–15 篇與 Ex1 的清單；S03 只取得標題；S04 的 Medium 版回傳 403，作者網站版可讀；S05 只取得 JS 空殼；MS01 可讀。
- 檔案：無（Phase 0 不建立檔案）。
- 驗證：本機環境檢查結果為 Python 3.12.4、git 2.51.1、VS Community 2022、.NET Framework 4.8。
- 待辦：使用者決策 D1–D14（已於 Phase 1 指令中確認）。

## [2026-12-06] setup | Phase 1 基礎建設

- 任務：修訂 AGENTS.md（C1–C5、G1–G9、D1–D14）；建立目錄結構、README、decisions、.gitignore、requirements.txt；建立來源登錄、Wiki 機制、build/validate/sources_tool 與測試。
- 來源：
  - MT01、MT02 透過 gist raw 下載全文存入 raw/methodology/，計算 sha256 並完整閱讀，標為 verified；寫入 sources/notes/MT01.md、MT02.md。
  - S02 與 S02-01～S02-08 共 9 頁皆回傳 HTTP 200，篇名與日期取自頁面 title 和 meta，標為 pending（尚未閱讀）。
  - MS01～MS14 皆回傳 HTTP 200，標為 pending；授權依 GitHub repo LICENSE 查證為 CC-BY-4.0。
  - S04 改用 life.huli.tw（HTTP 200），標為 pending。
  - S01、S03、S05 標為 blocked。
  - 不登錄 MVC Routing Overview（older-versions-1）。
- 檔案：AGENTS.md（修訂）、README.md、decisions.md、.gitignore、requirements.txt、sources/registry.json、sources/notes/MT01.md、MT02.md、wiki/index.md、wiki/log.md、wiki/curriculum.yaml、wiki/_backlinks.json、wiki/_absorb_log.json、scripts/{wikilib,build,validate,sources_tool}.py、templates/{page.html,assets/style.css,wiki-article.md}、tests/（4 個測試檔、helpers、fixtures）、examples/mvc5/README.md、docs/（生成）、reports/validate-latest.md、reports/phase1-report.md。
- 驗證：
  - build（production 與 preview）成功。
  - validate 為 PASS，errors 0、warnings 0。
  - unittest 共 59 個，全部通過。
  - 在全新 venv（pip 24.0）以 requirements.txt 重建，輸出逐位元組相同。
  - 在 git dry-run 暫存副本中，raw/ 與 build/ 的檔案數皆為 0。
  - 本機 http.server 實測 3 個網址皆回傳 200。
- 問題與修正：
  - requirements.txt 含中文註解時，pip 24.0 以 cp950 解碼失敗，已改為純 ASCII。
  - 測試 test_generated_files_detected_as_stale 原本修改的欄位不會影響索引，已改為修改 related。
- 待辦（Phase 2）：逐篇 ingest S02-01～S02-08、S04、MS 系列；等待使用者提供 S01、S03、S05；開始撰寫 O01～O05 草稿。

## [2026-12-06] ingest | Phase 2 來源取得與核對

- 任務：依三批 ingest 教學與官方來源。
- 來源：
  - S02（前言）與 S02-01～S02-08：取得完整 HTML、存入 raw/、計算 sha256、完整閱讀；授權未標示（unknown），只寫自撰摘要。
  - S04（life.huli.tw 版本）：同上；範例為 PHP，只用於概念。
  - MS01～MS07、MS09～MS13：取得並完整閱讀，CC-BY-4.0。
  - 新增並 ingest MS15～MS24、S06、S07（MDN，CC-BY-SA-2.5）。
  - MS08 延後（I25）、MS14 版本不符不 ingest（I11、I25），兩者維持 pending。
  - S01、S03、S05 維持 blocked，未引用其內容。
- 檔案：sources/registry.json、sources/notes/（新增 34 份自撰摘要）。
- 修正：S02 前言、S02-01、S02-03、MS09、MS10 的筆記在核對原文後更正（見 phase2-report）。

## [2026-12-06] absorb | Phase 2 撰寫 17 個單元與 20 個概念頁

- 任務：跨來源整合撰寫 O01–O05、W01–W02、M01–M06、D01、C01、P01–P02（lesson）與 20 個概念頁（K-*）；全部 status: draft（I28）。
- 來源：34 個 verified 來源全部至少被一篇文章引用；以 `sources_tool.py record-absorb` 記錄 34 筆吸收紀錄，重跑 MS05 確認冪等（仍為 34 筆）。
- 檔案：wiki/oop/、wiki/web/、wiki/mvc/、wiki/data-access/、wiki/comparisons/、wiki/practice/ 共 37 篇；wiki/curriculum.yaml（只改 planned_sources，I30）；wiki/_absorb_log.json（工具寫入）；wiki/_backlinks.json、wiki/index.md（build 產生）。
- 常見疑問 17 題皆已納入對應單元或概念頁；知識衝突 5 項並列處理（I26）。
- 待辦：Phase 3 驗證標為 SELF 的行為（I27）與編譯全部範例。

## [2026-12-06] lint | Phase 2 驗證規則、建置與測試

- 任務：新增 lint 規則（I15–I18）、lesson 頁的程式碼提示、本頁章節與知識關聯區塊；更新 AGENTS §6、templates/wiki-article.md、decisions.md（I15–I30）。
- 檔案：scripts/wikilib.py、scripts/validate.py、scripts/build.py、templates/assets/style.css、tests/test_phase2_rules.py（新增 22 項）、tests/test_registry.py、tests/fixtures/。
- 驗證：
  - `build.py`：production 0/37 篇（docs/ 只含首頁與來源頁）；preview 37/37 篇、39 頁。
  - `validate.py --site build/preview`：PASS，errors 0、warnings 0；發布門檻 33/5（OOP 與 MVC 主線皆有）。
  - unittest：83 項全部通過。
- 問題與修正：sources.html 顯示 MS08、MS14 notes 中的 raw/ 檔名，觸發 SITE_RAW_LEAK；改寫 notes（I29）。
- 待辦：使用者批次審核；Phase 3（examples/mvc5 實際建置、SELF 行為驗證）。

## [2026-12-06] status | Phase 2 交付報告

- 任務：撰寫 reports/phase2-report.md（完成事項、檔案、來源統計與對應、單元狀態、內容審查、知識衝突、真實測試結果、預覽方式、未驗證範例、限制與 Phase 3 建議）。
- 驗證：最終 build（production 0/37、preview 37/37）、validate PASS（0/0）、unittest 83 項通過；本機 http.server 實測 5 個網址回傳 200。
- 待辦：停止於 Phase 2，等待使用者批次審核；不進入 Phase 3。

## [2026-12-08] ingest | Phase 3 新增官方來源 MS25～MS53

- 任務：為 Phase 2 標為 SELF、待驗證的框架行為補上官方依據（2026-12-07～08 進行）。
- 來源：MS25～MS29、MS35（EF6 交易、No-Tracking、Code First 慣例與 Data Annotations、關聯、攔截）；MS30～MS34、MS45、MS47（MVC 5.2 API 參考）；MS33、MS36、MS52（System.Web）；MS37～MS43、MS48、MS49（C# 參考）；MS44（LINQ to Entities 查詢執行）；MS46（Web API 2 驗證與授權概念）；MS50、MS51（ASP.NET Web Stack v3.2.9 原始碼節錄）；MS53（ASP.NET Core ControllerBase，只用於 C01 對照）。全部取得全文、計算 content_hash、撰寫 sources/notes/，再以 record-absorb 記錄吸收。
- 檔案：sources/registry.json、sources/notes/MS25.md～MS53.md、wiki/_absorb_log.json（工具寫入）。
- 驗證：registry 70 筆；official absorbed 51、pending 2（MS08、MS14）；teaching absorbed 12、blocked 3（S01、S03、S05）；validate 無 error。
- 待辦：S01、S03、S05 仍需使用者提供內容。

## [2026-12-08] verify | Phase 3 範例建置與執行

- 任務：建立 examples/oop（主控台程式 + 預期編譯失敗練習）與 examples/mvc5（Guestbook.Mvc5 + Guestbook.Tests + tools/mvc5_verify.py）；新增 scripts/verify_examples.py；Wiki 程式碼區塊以 `src=` 與範例檔的 `#region wiki:` 同步（P3-I1～P3-I4）。
- 環境：VS2022 Community、MSBuild 17.14.40.60911、Roslyn 4.14.0、.NET Framework 4.8.1 執行環境、IIS Express、LocalDB 2019；VS2019 未測。資料庫只使用 `ArchitectGuestbook_*`。
- 驗證（2026-12-08 03:39 最後一次 `verify_examples.py all`）：oop 14/14 步驟、行為斷言 21/21、三個 compile-fail 檔案的錯誤碼（含 O03 跨組件）全部相符；mvc5 35/35 步驟、單元測試 39/39、HTTP 整合測試 28/28。證據：reports/evidence/。
- 問題與修正：O05 排序錯誤（時間相同時順序相反）；W01 POST 回應寫成 200；M04 / P01 課堂舊寫法的實際行為（被 Bind 排除的 `[Required]` 屬性仍被驗證）；P02 刪除主留言的結果。詳見 reports/knowledge-validation.md。
- 待辦：guestbook.js 與瀏覽器行為需在 Phase 4 以 Playwright 驗證。

## [2026-12-08] absorb | Phase 3 逐篇技術審查與修正

- 任務：37 篇文章逐篇核對技術敘述（138 項，PASS 98、FAIL 12、PARTIAL 15、NOT_RUN 9、NOT_APPLICABLE 4），FAIL 全部修正；知識衝突 #3、#5 結案，#1 未解決。
- 檔案：wiki/ 下 37 篇文章、reports/knowledge-validation.md、reports/code-validation.md。
- 狀態：36 篇 reviewed（其中 14 篇 `code_verified: true`），K-coupling-cohesion 維持 draft（內聚的一般性定義沒有已登錄來源），published 0。
- 待辦：使用者批次審核。

## [2026-12-08] lint | Phase 3 規則、建置與測試

- 任務：wikilib / validate / build 新增程式碼同步規則（ART_CODE_SRC_DRIFT、ART_CODE_SRC_MISSING、ART_CODE_UNLABELED、ART_CODE_UNVERIFIED、ART_CODE_VERIFIED_CLAIM）與區塊狀態標示（含 JavaScript 的 synced-script）；更新 AGENTS.md §6、templates/wiki-article.md、README.md、decisions.md（P3-I1～P3-I14）、examples/*/README.md。
- 驗證：`build.py --mode preview` 37/37 篇、39 頁；`build.py` production 0/37 篇（docs/ 只有首頁、來源頁、樣式與 .nojekyll）；`validate.py --site build/preview` PASS（errors 0、warnings 0）；unittest 101 項全部通過。
- 待辦：無。

## [2026-12-08] status | Phase 3 交付報告

- 任務：撰寫 reports/phase3-report.md（18 項內容與 16 項驗收標準）。
- 待辦：停止於 Phase 3，等待使用者批次審核；不進入 Phase 4，不執行 git 或部署。

## [2026-12-09] verify | Phase 4 Task 1：Phase 3 遺留問題

- 任務：K-coupling-cohesion 補上可靠來源 S08（SWEBOK Guide v4.0a，Chapter 3 §1；ingest、absorb）後改為 reviewed；新增 [NonAction] 與預設 Controller Factory 的單元測試（UT-NA-01、UT-CF-01～03）；新增 Playwright 瀏覽器測試 BT-01～08（guestbook.js、fetch 跟隨 302、PRG 重新整理、PartialView AJAX）；M04、K-bind-overposting、P01 的 Bind / OwnerId / Modified 結論加上「只適用本案例」的範圍說明；sketch 新增 `official`、`antipattern` 旗標，JavaScript 區塊新增 verified-browser。
- 來源：S08（raw 原檔不公開；sources/notes/S08.md）。
- 檔案：examples/mvc5/Guestbook.Tests/ControllerPipelineTests.cs、examples/mvc5/tools/mvc5_browser.py、Guestbook.Mvc5/Scripts/guestbook.js（修正第一則回覆插入後「尚無回覆。」未移除，由 BT-02 發現）、scripts/wikilib.py、scripts/build.py、requirements-dev.txt、sources/registry.json、wiki 文章 13 篇、reports/knowledge-validation.md、reports/code-validation.md。
- 驗證：`verify_examples.py mvc5` PASS 43/43 步驟（單元測試 43、HTTP 28、瀏覽器 8）；unittest 102 OK；validate PASS（0/0）；reviewed 37、published 0。EDMX 與 Migrations 維持文件依據，未實際執行。
- 待辦：Task 2～12。

## [2026-12-10] build | Phase 4 網站 UI/UX 與建置整合

- 任務：設計系統（templates/assets/style.css，tokens 與元件；reports/design-system.md）、版型（templates/page.html）、前端功能（templates/assets/app.js：主題、抽屜導覽、目錄高亮、回到頁首、複製、bigram 搜尋、知識庫篩選）、語法上色（scripts/highlight.py）、搜尋索引（scripts/searchindex.py）、Lab 定義（wiki/practice/labs.yaml）；scripts/build.py 重構，產生首頁、學習路線、知識庫、Lab、搜尋、來源與三欄文章頁，以及 assets/search-index.js、graph.json、labs.json。
- 檔案：上列檔案、scripts/validate.py（搜尋索引與 graph.json 的未發布洩漏檢查）、tests/test_phase4_site.py（18 項）、tests/test_build.py 與 tests/test_phase3_sync.py（各調整一處斷言）、decisions.md（P4-D1～P4-D14）、AGENTS.md §6（旗標說明）、README.md。
- 驗證：build preview 43 頁（37 篇）、production 6 頁（0 篇，搜尋索引 0 篇）；validate（含 --site build/preview）PASS 0/0；unittest 120 OK。
- 待辦：使用者檢視網站畫面；文章仍未發布。

## [2026-12-10] validate | Phase 4 網站瀏覽器測試

- 任務：scripts/site_browser_test.py 以 /architect/ 子路徑提供網站，在 1920×1080、1440×900、768×1024、390×844 測試 22 項（載入、溢出、子路徑、斷鏈、搜尋 12 詞與邊界、主題、抽屜、複製、目錄、導覽、來源頁、篩選、鍵盤、對比估算、reduced-motion、語意結構、正式站隔離、截圖）。
- 修正：手機水平溢出（引文、chip、來源清單）、抽屜焦點陷阱（收合的 details 內連結被當成可聚焦）、搜尋片段標記錯位（NFKC 改變字串長度）、淺色程式碼行號對比 4.03:1 → 5.02:1。
- 驗證：PASS 22/22（Chromium 159.0.8154.6、Playwright 1.65.3）；證據 reports/evidence/site-browser-latest.{json,md}、screenshots/site-*.png。自動測試不等於完整符合 WCAG 2.1 AA；未以螢幕閱讀器實測。
- 待辦：無。

## [2026-12-10] build | Phase 4.1 網站視覺重構（Design System V2）

- 任務：依使用者的人工驗收結果（首頁、設計感、文字、程式碼高亮、學習路線為 FAIL），以 Premium Minimalism × Swiss Technical Editorial × Visual Learning 方向重構網站外觀。分四輪進行，每輪都用 Playwright 截圖並檢視：
  1. 首頁與學習路線
  2. 文章與程式碼
  3. 知識庫、搜尋、來源、Lab
  4. 深淺色、手機、平板、可及性
- 來源：無新增來源；Wiki 文章內容與發布狀態未變更（37 篇 reviewed、0 篇 published）。
- 檔案：
  - templates/assets/style.css（改寫）、templates/page.html
  - scripts/build.py（首頁、學習路線、知識庫、Lab、文章標頭、程式碼區塊、預覽提示）
  - scripts/site_screenshots.py、scripts/site_compare.py（新增）
  - tests/test_build.py（未發布單元的斷言改在 learn.html）、scripts/site_browser_test.py（ST-03、ST-18 的 selector）
  - reports/design-system.md（V2 與 V1）、decisions.md（P4.1-D1～D13）、README.md
  - reports/phase4.1-{instruction,progress,report}.md
- 驗證：
  - build preview 43 頁、37 篇；production 6 頁、0 篇
  - unittest 120 OK；validate（含 --site build/preview）PASS 0/0
  - site_browser_test PASS 22/22
  - 前後比較截圖：reports/evidence/phase4.1/compare/（8 張）
- 待辦：使用者檢視網站畫面；不進入 Phase 5、不發布文章、不執行 git 或部署。

## [2026-12-11] build | Phase 4.2 視覺減法與字體精修（Design System V2.1）
- 任務：依使用者回饋（資訊過多、文字雜亂、輔助文字過小），延續 V2 做減法：移除開發批次、Phase 編號、概念頁 ID、先修層級等內部資訊；去掉重複的審核狀態、版本、章節編號與英文眉標；建立 Typography V2.1 與 10px 絕對下限。
- 來源：無新增來源；Wiki 文章內容與發布狀態未變更（37 篇 reviewed、0 篇 published）。
- 檔案：scripts/build.py、templates/assets/style.css、templates/assets/app.js、templates/page.html、scripts/site_browser_test.py（ST-23 最小字級；ST-05、ST-16 調整）、scripts/site_font_audit.py（新增）、scripts/site_screenshots.py、scripts/site_compare.py、tests/test_phase3_sync.py、AGENTS.md（§1 副標、§9 字級與資訊呈現）、README.md、decisions.md（P4.2-D1～D12）、reports/design-system.md（Part 0）、reports/phase4.2-{progress,report}.md
- 驗證：unittest 120 OK；validate（含 --site build/preview）PASS 0/0；site_browser_test PASS 23/23；字級稽核修改前最小 7.88px（<10px 354 個）→ 修改後最小 12px（<12px 0 個）；複製按鈕 79.8 × 44px；前後比較 reports/evidence/phase4.2/compare/（8 張）
- 待辦：使用者確認；不進入 Phase 5、不發布文章、不執行 git 或部署。

## [2026-12-11] build | 首頁 3D 書架（Bookshelf）
- 任務：首頁「五個階段」清單改為五冊 CSS 3D 書（Vol. 01～05）；移入或鍵盤聚焦時浮起並翻開封面，觸控點擊直接前往；支援 reduced-motion、深淺色與手機 2 欄。
- 來源：無新增來源。參考的 CodePen「3D Book Shelf」無法取得（403；瀏覽器開啟被權限拒絕），授權未知，因此獨立實作、未複製、未嵌入。Wiki 文章內容與發布狀態未變更（37 篇 reviewed、0 篇 published）。
- 檔案：scripts/build.py（BOOK_ART、book_html、首頁階段區段、JOURNEY 第 5 冊英文）、templates/assets/style.css（§15 Bookshelf，移除 .journey*）、scripts/site_browser_test.py（ST-24、ST-21 書架隔離、FONT_JS 3D 透視量測）、reports/design-system.md（0.4）、decisions.md（BS-D1～BS-D9）、reports/bookshelf-refinement.md
- 驗證：unittest 120 OK；validate（含 --site build/preview）PASS 0/0；site_browser_test PASS 24/24；字級稽核最小 12px（<10px 0、<12px 0）；截圖 reports/evidence/bookshelf/{before,after,compare}/
- 待辦：使用者在瀏覽器檢視動畫與實際效果；不進入 Phase 5、不發布文章、不執行 git 或部署。

## [2026-12-12] build | Design System V3.0 與互動書本
- 任務：使用者選定 Swiss Editorial × Modern Library × Japanese Minimalism × Neo Bauhaus 方向：更新 Light／Dark Edition 色彩、品牌標誌、按鈕、導覽、程式碼區塊等全站細節；首頁五冊書改為可完整攤開（左頁冊名與簡介、右頁章節目錄連結），書下方保留「前往學習階段」；支援滑鼠移入、鍵盤、觸控、reduced-motion。2026-12-11 實作與測試，因使用額度中斷，2026-12-12 補完截圖、影片檢查與文件。
- 來源：無新增來源。Wiki 文章內容與發布狀態未變更（37 篇 reviewed、0 篇 published）；正式站書內目錄只列 curriculum 單元名稱並標示「尚未發布」。
- 檔案：templates/assets/style.css（V3 tokens、§15 書本）、templates/assets/app.js（書本狀態）、templates/page.html（品牌標誌）、scripts/build.py（book_html、book_toc、BOOK_ART）、scripts/site_browser_test.py（ST-24 改寫、ST-25 新增、FONT_JS 祖先透明度）、scripts/site_font_audit.py（輸出資料夾參數）、reports/design-system.md（Part V3）、decisions.md（V3-D1～V3-D13）、AGENTS.md（§9）、README.md、reports/design-v3-{progress,report}.md
- 驗證：unittest 120 OK；validate（含 --site build/preview）PASS 0/0；site_browser_test PASS 25/25；字級稽核 39,720 個元素最小 12px；Firefox／WebKit 未安裝、未驗證；證據 reports/evidence/design-v3/{before,round2,after,compare,video}/
- 待辦：使用者檢視實際網站與翻書動畫、驗收美術風格；不進入 Phase 5、不發布文章、不執行 git 或部署。

## [2026-12-12] release | V1.0 Beta 首次公開發布
- 任務：移除首頁書本下方灰色承托線；使用者批次核准 37 篇 reviewed 文章改為 published；以 build.py 重建 docs/；發布前隱私與安全檢查；提交並推送到使用者手動建立的 Repository；啟用 GitHub Pages（main /docs）並驗證公開網址；建立 v1.0.0-beta tag 與 develop 分支。
- 來源：無新增來源。已發布文章只引用 absorbed 來源；S01、S03、S05 仍為 blocked，MS08、MS14 仍為 pending，皆未被已發布文章引用。
- 檔案：templates/assets/style.css、wiki/*/*.md（37 篇 status）、tests/test_phase2_rules.py（APPROVED_BATCHES）、scripts/site_browser_test.py（ST-21）、.gitignore、docs/、README.md、AGENTS.md（§10）、decisions.md（R1-D1～R1-D8）、reports/release-v1-beta.md、reports/evidence/release-v1-live.json
- 驗證：unittest 120 OK；validate（含 --site build/preview）PASS 0/0；site_browser_test PASS 25/25；正式站 43 頁、37/37 篇；公開網址線上驗收 PASS 10/10（Chromium）；Pages build 狀態 built。
- 待辦：使用者檢視公開網站；Phase 5 尚未開始，等待使用者指示。

## [2026-12-14] build | Phase 5.1B 後端基礎建設與 Azure SQL 連線驗證
- 任務：在 develop 新增 `backend/`（ASP.NET Core 10 Web API、EF Core 10、xUnit），部署最小版 API 到既有的 App Service `architect-api`，以受保護的臨時診斷端點驗證 Managed Identity → Azure SQL 的 `SELECT 1`；更新 V2.0 架構規格。
- 來源：無新增教學來源；Wiki 文章與網站未變更（37 篇 published）。
- 檔案：backend/、database/、reports/azure-architecture.md、reports/azure-deployment-guide.md、reports/phase5.1b-{progress,report}.md、reports/evidence/phase5.1b-azure.json、AGENTS.md（§2、§4、§10）、README.md、decisions.md（P51B-D1～D10）
- 驗證：dotnet build 0 警告；dotnet test 24/24；部署 RuntimeSuccessful；https://architect-api-ejfnd3aqe3ayhxhg.eastasia-01.azurewebsites.net/api/health 200；診斷第 3 次部署後 SELECT 1 成功（資料庫使用者 architect-api，1,806 ms；Serverless 喚醒時第一次 44.6 秒失敗後重試成功）；臨時設定已刪除、診斷端點回 404；日誌洩漏掃描 0 筆；GitHub Pages 未更新（仍為 924a613）。
- 待辦：防火牆收斂（AllowAllWindowsAzureIps 需使用者核准）、資料表與權限設計、會員系統、Phase 5.0 前端規格；都要等使用者核准。不合併 main、不開始 Phase 5.1C。

## [2026-12-14] build | Phase 5.0 多章節知識架構與 Phase 5.1C 資料庫設計
- 任務：新增章節 registry（wiki/chapters.yaml，Chapter → Volume → Lesson → Concept），冊改由資料驅動；validate 新增 CHAP_* 規則；以虛構 CH99 fixture 在暫存複本驗證第二章節。後端加入 EF Core 10 模型（14 張表）、Migration、審查用 SQL 與 rollback、Runtime 最小權限角色、刪除使用者腳本、LocalDB 整合測試、GitHub Actions 後端 CI；唯讀檢查 Azure 防火牆與本機 Entra 連線。
- 來源：無新增來源。Wiki 文章內容與發布狀態未變更（37 篇 published）；正式站 docs/ 輸出與 V1.0 逐位元組相同。
- 檔案：wiki/chapters.yaml、scripts/{wikilib,build,validate,site_browser_test}.py、tests/test_phase5_chapters.py、tests/fixtures/chapter2/、backend/（Models、Data、Migrations、LocalDB 測試、dotnet-tools.json）、database/、.github/workflows/backend-ci.yml、reports/{phase5.0-progress,phase5.0-report,phase5.1c-schema-proposal,database-erd,database-data-dictionary,azure-firewall-review,chapter-authoring-guide,v2-roadmap}.md、AGENTS.md、README.md、decisions.md（P50-D1～D6、P51C-D1～D14）
- 驗證：unittest 139 OK；validate PASS 0/0；site_browser_test 25/25；dotnet test 34/34（含 LocalDB 10 項）；GitHub Actions Backend CI 成功（LocalDB 10 項略過）；docs/ 無差異。Azure：只執行唯讀 CLI 與 SELECT 查詢，沒有任何變更。
- 待辦（需使用者核准）：會員方案、套用 0001／0002 到 Azure SQL、防火牆選項 A、自動暫停延遲、CH08 章名。不合併 main、不更新 GitHub Pages、不開始六大功能。

## [2026-12-14] build | Phase 5.5 Visual Debugger
- 任務：實作資料驅動的 Visual Debugger 與第一批 8 個實驗（類別與物件、物件參考、封裝、多型、MVC 請求流程、Model Binding、EF6 變更追蹤、CRUD 與 PRG）。
- 來源：自撰範例（SELF）；程式碼取自 examples/ 的 #region；執行結果取自 reports/evidence（expected-output、IIS Express 流程紀錄、KV／UT／HT／BT）。
- 檔案：wiki/practice/experiments/*.yaml（新增，唯一來源）、scripts/experiments.py、scripts/debugger_pages.py、templates/assets/debugger.js、style.css §16、build.py（lab.html、lab/<id>.html、文章「互動實驗」）、validate.py（EXP_*）；移除 wiki/practice/labs.yaml（規劃清單改由實驗資料取代，規格移到 reports/visual-debugger-spec.md）；新增 examples/oop/Architect.Oop/O03/EncapsulationDemo.cs。
- 驗證：verify_examples.py oop PASS；experiments.py 8/8 verified；unittest 162 OK；validate PASS（0/0）；site_browser_test 23/23（--no-shots）；feature_browser_test VD-01～14 PASS；backend dotnet test 34/34。
- 待辦：Phase 5.7 Knowledge Graph；main 與 GitHub Pages 未更新。

## [2026-12-14] build | Phase 5.7 Knowledge Graph 與 V2.0 使用者決策 IL-D1～D5
- 任務：
  - 實作資料驅動的知識圖譜 graph.html：SVG＋Vanilla JS；graph.json schema v2 由 chapters.yaml、curriculum、front matter、backlinks 推導。
  - 互動：拖曳、平移、縮放、搜尋、篩選、一階鄰居、鍵盤；附伺服端產生的文字版關聯清單。
  - 入口在互動實驗頁與知識庫頁。
  - 依 IL-D5 設定 Chapter 08 暫定名稱並在顯示處附註。
  - Azure 防火牆與自動暫停只做唯讀審查；會員登入只列審查範圍。
- 來源：
  - 無新增教學來源；Wiki 文章與發布狀態未變更（37 篇 published）。
  - Microsoft Learn 的 Azure SQL free tier 與 serverless 頁面只用於 Azure 審查，未寫入 Wiki。
- 檔案：
  - 程式與測試：scripts/{knowledge_graph,graph_browser_test}.py（新增）、scripts/build.py、scripts/validate.py（SITE_GRAPH_DANGLING）、templates/assets/graph.js（新增）、style.css §17、tests/test_phase57_graph.py（新增）、tests/test_phase4_site.py、tests/test_phase5_chapters.py。
  - Wiki：wiki/chapters.yaml。
  - 報告：reports/{knowledge-graph-spec,auth-review-scope,phase5.7-progress,phase5.7-report}.md（新增）、azure-firewall-review.md §7–§8、v2-roadmap.md。
  - 文件：AGENTS.md、README.md、decisions.md（IL-D1～D5、P55-D1～D7、P57-D1～D8）。
- 驗證：
  - unittest 181 OK；validate PASS 0/0。
  - site_browser_test 25/25（含截圖）；feature_browser_test 29/29（VD 14、KG 15，含 CH99 多章節與 636 節點效能）。
  - dotnet test 34/34。
  - Azure 只執行唯讀 CLI，資料庫維持 Paused，沒有任何變更。
- 待辦（需使用者）：
  - 人工驗收 Phase 5.5／5.7。
  - 是否合併 main 與更新 GitHub Pages。
  - 防火牆選項 A 的實際變更。
  - 會員登入架構審查。
  - 下一個功能階段。

## [2026-12-15] build | Phase 5.5R／5.7R：Visual Debugger 與 Knowledge Graph 人工驗收改善
- 任務：
  - 依第一次人工驗收（VD 3/8、KG 1/8）先做 UX 審查（Playwright 實際操作、改版前截圖與量測、414 條關聯審查），再改版。
  - VD：每個實驗依 view 只有一個主要視覺化（記憶體箭頭、MVC 分層流向、Model Binding 對應、EF 記憶體與資料庫）；每步短說明＋「之前 → 之後」變化；桌面步驟按鈕列；Model Binding 新增「路由與表單同名」情境（HT-25）。
  - KG：改為焦點（預設）／學習路徑／全覽；一對頁面只畫一條線（資料不刪減）；固定版面、名稱不重疊；一般滾輪不被攔截。
  - 人工驗收項目沒有由 agent 標為通過。
- 來源：無新增教學來源；Wiki 文章與發布狀態未變更（37 篇 published）。實驗 YAML 只改呈現欄位與說明長度，證據檔未變更。
- 檔案：
  - 程式：scripts/{experiments,debugger_pages,knowledge_graph,build,feature_browser_test,graph_browser_test}.py、scripts/{ux_capture,ux_scenario_test}.py（新增）、templates/assets/{debugger,graph}.js、style.css §16–§17。
  - 資料：wiki/practice/experiments/*.yaml（8 個）。
  - 測試：tests/test_phase55r_57r.py（新增 16 項）。
  - 報告：reports/{phase5.5r-ux-audit,phase5.7r-ux-audit,phase5.5r-report,phase5.7r-report,phase5.5r-5.7r-progress}.md（新增）、visual-debugger-spec.md §8、knowledge-graph-spec.md §8、v2-roadmap.md。
  - 文件：AGENTS.md §9、decisions.md（P55R-D1～D7、P57R-D1～D7）。
- 驗證：unittest 197 OK；validate PASS 0/0（preview 與正式站）；site_browser_test 25/25；feature_browser_test 43/43（VD 14、KG 17、UX 12）；dotnet test 34/34。
- 測試期間發現並修正：手機長型別名稱撐寬版面，使底部控制列被推出畫面；圖譜手機版點節點名稱沒有反應；縮到最小時圖譜名稱小於 12px。
- 待辦（需使用者）：第二次人工驗收；是否合併 main 與更新 GitHub Pages；防火牆選項 A 的實際變更；下一個功能階段。

## [2026-12-15] build | Compact Editorial UI Refinement：全站介面減法與資訊密度
- 任務：
  - 先做全站 UI 審查：實際瀏覽 7 個參考網站，並以 Playwright 量測本站 8 頁 × 4 模式；把每個排版問題對應到實際 CSS 規則。
  - 再調整 design tokens、間距與可重用樣式；不以全域覆蓋強制修正。
  - 首頁統計與 Footer 之間的空白，原因是「區段底部內距＋Footer 上外距＋Footer 內距」三層疊加。
- 來源：無新增；Wiki 文章、實驗軌跡、圖譜資料都未變更（37 篇 published）。
- 檔案：
  - templates/assets/style.css（docs/assets/style.css 由建置產生）、scripts/ui_capture.py（新增）。
  - 文件：AGENTS.md §9（字級 token 與版面密度）、decisions.md（CE-D1～D7）、reports/design-system.md、reports/compact-ui-report.md（新增）。
- 驗證：
  - docs/ 的 HTML 與改版前逐位元相同，代表沒有刪除內容或功能。
  - unittest 197 OK；validate PASS 0/0（preview 與正式站）。
  - site_browser_test 25/25；feature_browser_test 43/43；dotnet test 34/34。
  - 測試通過不作為美術驗收證據。
- 量測：
  - 頁高：首頁 −22%、知識庫 −23%、課程頁 −17%。
  - 首頁空白帶 1132 → 150px（剩下的是書本攤開需要的保留區）。
  - Footer 高：桌面 315 → 243px、手機 653 → 389px。
- 待辦（需使用者）：人工驗收；是否接受正文 16px；是否合併 main 與更新 GitHub Pages。

## [2026-12-15] build | Obsidian-inspired Knowledge Graph 改版＋閱讀容器與字級調整
- 任務：
  - 知識圖譜前端重建為全域圖譜（預設，d3-force 力導向）／局部圖譜（深度 1～3）／學習路徑；拖曳節點帶動鄰居、滑過突顯、設定面板、最大化；舊網址 `#focus`、`#atlas` 可用。
  - 依人工驗收調整容器（Reading 800／Browse 1248／Wide 1408px）、左右內距 32–40px 與字級（正文 17–18px、清單標題 18–20、摘要 16、表格 15、圖譜名稱 14）；圖譜詳細資訊加寬並放寬間距。
- 來源：無新增；Wiki 文章與 graph.json 資料不變（37 篇 published、43 個節點、414 條關聯）。
- 檔案：
  - templates/assets/{graph.js,style.css}、templates/assets/vendor/（d3-force 3.0.0 本機檔、授權、third-party.json，新增）。
  - scripts/{knowledge_graph,build,graph_browser_test,feature_browser_test,ux_scenario_test,ui_capture}.py；tests/test_phase55r_57r.py、test_phase57_graph.py。
  - 文件：AGENTS.md §9、decisions.md（OG-D1～D10、UI-D1～D5）、reports/{obsidian-graph-redesign（新增）,knowledge-graph-spec,design-system,v2-roadmap}.md。
- 驗證：
  - unittest 197 OK；validate PASS 0/0（正式站與 preview）。
  - site_browser_test 25/25；feature_browser_test 44/44（KG-01～KG-18）；最終 CSS 再跑 site 23/23（不含截圖）與 feature 42/42（不含影片）。
  - dotnet test 34/34（backend 未修改）。
  - 636 個節點合成資料：載入至可操作 776 ms（舊版 305 ms），約 6.8 秒冷卻，之後 CPU ≈ 0。
- 測試變更與理由：見 reports/obsidian-graph-redesign.md §7。
- 待辦（需使用者）：人工驗收；是否合併 main 與更新 GitHub Pages。

