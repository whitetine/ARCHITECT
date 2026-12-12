# Phase 2 執行報告：知識庫建置

- 日期：2026-12-06（Asia/Taipei）
- 狀態：**Phase 2 完成，等待使用者批次審核。** 未進入 Phase 3；未執行 git init、commit、push 或部署。
- 全部文章為 `draft`，只出現在草稿預覽站 `build/preview/`；正式站 `docs/` 沒有任何文章。

## 1. 已完成事項

| Task | 內容 | 結果 |
|---|---|---|
| 1 Ingest | 三批取得、完整閱讀、核對作者／日期／版本／授權，存入 raw/、計算 sha256、撰寫自撰筆記、更新 registry | 34 個教學／官方來源 verified 後 absorbed；MS08、MS14 維持 pending 並說明原因；S01、S03、S05 維持 blocked |
| 2 Absorb | 跨來源整合撰寫；以 `sources_tool.py record-absorb` 記錄 | 34 筆吸收紀錄；重跑不重複寫入 |
| 3 單元草稿 | O01–O05、W01–W02、M01–M06、D01、C01、P01–P02 | 17 / 17 完成（draft） |
| 4 必備章節 | 12 個 H2 章節（I15）＋程式碼＋練習＋引用 | validate 檢查通過 |
| 5 常見疑問 | 17 題 | 全部納入，見 §7 |
| 6 Guestbook 演進 | 10 步 | 見 §8；Code First 暫定，並列 Database First |
| 7 概念關聯 | 20 個概念頁、backlinks | 225 條反向連結，沒有孤立頁 |
| 8 Lint / validate / test | 新增規則 I17、I18；22 項新測試 | validate PASS；83 項測試通過 |
| 9 草稿預覽 | `build/preview/` | 39 頁，本機 HTTP 實測 200 |
| 10 驗收 | 12 項 | 見 §12 |

## 2. 新增與修改的檔案

**新增**
- `sources/notes/`：S02、S02-01～S02-08、S04、S06、S07、MS01～MS07、MS09～MS13、MS15～MS24，共 34 份自撰摘要。
- `wiki/oop/`：O01-oop-intro、O02-class-object、O03-encapsulation-abstraction、O04-inheritance-polymorphism、O05-object-collaboration、K-class-object、K-constructor、K-encapsulation、K-interface、K-composition、K-coupling-cohesion。
- `wiki/web/`：W01-web-basics、W02-why-architecture、K-http-request-response、K-separation-of-concerns。
- `wiki/mvc/`：M01-mvc-concept、M02-request-lifecycle、M03-model-deep-dive、M04-controller-deep-dive、M05-view-deep-dive、M06-async-update、K-routing、K-model-entity-viewmodel、K-model-binding、K-modelstate-validation、K-bind-overposting、K-prg-redirecttoaction、K-csrf-antiforgery、K-razor、K-partialview-ajax。
- `wiki/data-access/`：D01-data-access-ef6、K-dbcontext-change-tracking、K-code-first-vs-database-first。
- `wiki/comparisons/`：C01-architecture-comparison、K-mvc-vs-three-tier。
- `wiki/practice/`：P01-guestbook、P02-assessment。
- `tests/test_phase2_rules.py`（22 項）。
- `reports/phase2-report.md`（本檔）。

**修改**
- `sources/registry.json`：41 筆（新增 MS15～MS24、S06、S07）；狀態、雜湊、授權、notes 更新。
- `wiki/curriculum.yaml`：只改 `planned_sources`（I30）；單元 ID 與先修關係未變更。
- `scripts/wikilib.py`、`scripts/validate.py`、`scripts/build.py`：新增章節規則、程式碼掃描、授權轉載比對、正式站隔離、程式碼提示、本頁章節、知識關聯區塊。
- `templates/assets/style.css`、`templates/wiki-article.md`。
- `tests/test_registry.py`、`tests/fixtures/`（O01-intro、M01-mvc 補章節）。
- `AGENTS.md` §6（章節、`code_verified`、程式碼旗標）、`decisions.md`（I15–I30）、`README.md`、`wiki/log.md`。
- 生成檔：`wiki/index.md` 目錄區段、`wiki/_backlinks.json`、`wiki/_absorb_log.json`（工具寫入）、`docs/`、`build/preview/`、`reports/validate-latest.md`。

## 3. Ingest 與 Absorb 結果

- **Ingest**：每個來源都以 HTTP GET 取得完整 HTML 存入 `raw/`（gitignore），轉成文字後完整閱讀，計算 `sha256` 填入 `content_hash`。作者與日期取自頁面中的作者欄位、`ms.date` 或 `article:published_time`；授權依頁面或 GitHub repo 的 LICENSE 實際查證。
- **核對後更正的筆記**：
  - S02 前言：原以為以遊戲範例為主軸，原文其實是新人訓練筆記。
  - S02-01 與 S02-03：更正範例內容（卡牌、Dog）。
  - MS09：更正主鍵慣例的描述。
  - MS10：精靈選項更正為「Generate from Database」。
- **Absorb**：34 個來源各自對應到實際引用它的文章後，才執行 `record-absorb`。重跑 `record-absorb MS05` 時，工具回應「已存在相同雜湊的紀錄，未變更」，紀錄維持 34 筆。

## 4. 來源狀態統計

| 狀態 | 數量 | 來源 |
|---|---|---|
| absorbed | 34 | S02、S02-01～S02-08、S04、S06、S07、MS01～MS07、MS09～MS13、MS15～MS24 |
| verified | 2 | MT01、MT02（方法來源，不計入發布門檻） |
| pending | 2 | MS08（與已吸收來源大量重疊，延後，I25）、MS14（ASP.NET Web Pages，版本不符，I11） |
| blocked | 3 | S01（HTTP 403）、S03（無字幕或逐字稿）、S05（Notion 需 JavaScript 載入） |

發布門檻：已吸收教學／官方來源 33 篇（不含系列入口 S02 與 MT），OOP 主線（S02-01～08、MS12、MS13）與 MVC 主線（MS01～MS07 等）都有。

授權：
- MS 系列為 CC-BY-4.0。
- S06、S07（MDN）為 CC-BY-SA-2.5。
- S02 系列與 S04 為 unknown，只寫自撰摘要並附出處；`LIC_VERBATIM` 比對結果沒有 50 字元以上的轉載。

## 5. 各來源對應的教學單元

| 來源 | 主題 | 引用文章 |
|---|---|---|
| S02 | 物件導向系列前言 | O01 |
| S02-01 | 類別、物件 | O01、O02、K-class-object |
| S02-02 | 建構式、多載 | O02、K-constructor |
| S02-03 | 封裝 | O02、O03、K-encapsulation |
| S02-04 | 繼承 | O04、O05、K-composition、K-coupling-cohesion、K-encapsulation |
| S02-05 | 多型 | O04 |
| S02-06 | 抽象、覆寫 | O03、O04、K-interface |
| S02-07 | 介面 | O03、O04、O05、K-composition、K-interface、K-separation-of-concerns |
| S02-08 | 內聚、耦合 | O05、K-coupling-cohesion |
| S04 | MVC、SPA、SSR | W02、M01、M06、K-partialview-ajax、K-separation-of-concerns |
| S06 | HTTP 概觀（MDN） | W01、K-http-request-response |
| S07 | 傳送表單資料（MDN） | W01、W02、M04、K-http-request-response、K-model-binding、K-modelstate-validation |
| MS01 | MVC 5 入門 | M01、C01 |
| MS02 | 加入 Controller | M01–M05、K-model-binding、K-model-entity-viewmodel、K-routing |
| MS03 | 加入 View | W02、M01、M02、M03、M05、K-razor、K-model-entity-viewmodel、K-separation-of-concerns |
| MS04 | 加入 Model | M03、D01、C01、K-model-entity-viewmodel |
| MS05 | Edit 方法與 View | W01、M02–M06、P01、P02、K-bind-overposting、K-csrf-antiforgery、K-model-binding、K-modelstate-validation、K-prg-redirecttoaction、K-razor |
| MS06 | 驗證 | M03、M04、M05、D01、P01、K-modelstate-validation |
| MS07 | CSRF 防護 | M04、M06、P01、P02、K-csrf-antiforgery |
| MS09 | EF6 Code First | D01、K-code-first-vs-database-first |
| MS10 | EF6 Database First | D01、K-code-first-vs-database-first |
| MS11 | 實體狀態 | M04、D01、P01、P02、K-bind-overposting、K-dbcontext-change-tracking |
| MS12 | C# 物件導向 | O01–O04、K-constructor、K-encapsulation |
| MS13 | C# 類別與物件 | O01–O04、K-class-object、K-encapsulation、K-interface |
| MS15 | DbContext | M03、D01、K-dbcontext-change-tracking |
| MS16 | 查詢與 Find | M04、D01、P01、P02、K-dbcontext-change-tracking |
| MS17 | EF6 vs EF Core | D01、C01、K-code-first-vs-database-first |
| MS18 | ASP.NET Core MVC 概觀（只取概念與對照） | M01、M03、C01、K-model-entity-viewmodel、K-mvc-vs-three-tier、K-razor、K-routing、K-separation-of-concerns |
| MS19 | RedirectToAction | M02、M04、P01、P02、K-prg-redirecttoaction |
| MS20 | Controller.PartialView | M05、M06、P02、K-partialview-ajax |
| MS21 | BindAttribute | M04、P01、K-bind-overposting |
| MS22 | Web 應用程式架構 | O05、W02、M01、M03、C01、P02、K-mvc-vs-three-tier、K-separation-of-concerns |
| MS23 | DefaultModelBinder | M02、M04、K-model-binding、K-modelstate-validation |
| MS24 | PartialViewResult | M02、M06、K-partialview-ajax |

## 6. 17 個單元的完成狀態

全部為 `draft`，12 個必備章節齊全，皆含程式碼與練習（附解析），也都有 verified／absorbed 來源的引用。

| 單元 | 行數 | 程式碼區塊 | 練習 | 引用來源數 |
|---|---|---|---|---|
| O01 物件導向入門 | 202 | 3 | 3 | 4 |
| O02 類別與物件 | 189 | 2 | 3 | 5 |
| O03 封裝與抽象 | 205 | 3 | 3 | 5 |
| O04 繼承與多型 | 196 | 2 | 3 | 6 |
| O05 物件協作 | 202 | 2 | 3 | 4 |
| W01 Web 基礎 | 153 | 4 | 3 | 3 |
| W02 為何需要架構 | 183 | 1 | 3 | 4 |
| M01 MVC 概念 | 175 | 3 | 3 | 6 |
| M02 請求生命週期 | 186 | 2 | 3 | 6 |
| M03 Model 深入 | 247 | 3 | 3 | 8 |
| M04 Controller 深入 | 360 | 6 | 4 | 10 |
| M05 View 深入 | 225 | 4 | 4 | 5 |
| M06 非同步更新 | 198 | 3 | 3 | 5 |
| D01 資料存取 | 245 | 5 | 4 | 8 |
| C01 架構比較 | 225 | 4 | 4 | 5 |
| P01 留言板實作 | 320 | 4 | 5 | 7 |
| P02 綜合評量 | 261 | 3 | 13 題 | 7 |

為什麼不標 `reviewed`（I28）：已逐篇自查引用、版本與 API 範圍，但每篇都含標為 SELF、待 Phase 3 驗證的行為，程式碼也尚未編譯，因此不完全符合 AGENTS §6 對 reviewed 的「事實自查完成」要求。

## 7. 概念頁、知識關聯與常見疑問

**20 個概念頁**：
- OOP（6）：K-class-object、K-constructor、K-encapsulation、K-interface、K-composition、K-coupling-cohesion。
- Web（2）：K-http-request-response、K-separation-of-concerns。
- MVC（9）：K-routing、K-model-entity-viewmodel、K-model-binding、K-modelstate-validation、K-bind-overposting、K-prg-redirecttoaction、K-csrf-antiforgery、K-razor、K-partialview-ajax。
- 資料存取（2）：K-dbcontext-change-tracking、K-code-first-vs-database-first。
- 比較（1）：K-mvc-vs-three-tier。

**知識關聯**：`_backlinks.json` 共 225 條反向連結。被引用最多的是 M04（14）、M03（12）、O05（11）、M01（10）；最少的 K-encapsulation 也有 2 條。所有概念頁都有反向連結（`ART_ORPHAN` 通過），先修關係沒有循環（`ART_PREREQ_CYCLE` 通過）。預覽站每頁有「知識關聯」區塊，列出先修、相關與被引用頁面。

**17 個常見疑問的位置**：

| # | 問題 | 主要位置 |
|---|---|---|
| 1、2 | 為什麼需要 MVC？不用 MVC 能建網站嗎？ | W02 |
| 3 | Model 是否等於資料庫？ | M01、M03 |
| 4 | Model、Entity、ViewModel、Service、Repository 的差異 | M03、K-model-entity-viewmodel |
| 5 | DbContext 會載入整個資料庫嗎？ | D01、K-dbcontext-change-tracking |
| 6、7 | EF 如何追蹤變更、為什麼 SaveChanges 才寫入 | D01、K-dbcontext-change-tracking |
| 8、9 | Action 參數從哪裡來、Model Binding 為何能先建立物件 | M04、K-model-binding |
| 10 | Data、UpdateData、ReplyData 是內建名稱嗎？ | M04、K-model-entity-viewmodel、P02 |
| 11 | Bind(Include = "Name,Content") 的作用 | M04、K-bind-overposting、P01 |
| 12 | GET Edit 與 POST Edit 為何分開 | M04、W01 |
| 13 | 為何用 RedirectToAction("Index") | M04、K-prg-redirecttoaction |
| 14 | PartialView 是否等於 AJAX | M06、K-partialview-ajax |
| 15 | View 能直接操作資料庫嗎？ | M01、C01、P02 |
| 16 | MVC 是否等於三層式架構 | C01、K-mvc-vs-three-tier |
| 17 | OOP 與 MVC 的關聯 | M01、P02 |

各篇說明都區分三種性質：框架實際行為、教學簡化、開發者自行設計。例如 C01 與 P02 明確指出 Service 層、Guestbooks 命名都是本課程的設計選擇，不是 MVC 的規定。

## 8. Guestbook 10 步演進

| 步驟 | 單元 |
|---|---|
| 1 純 C# 類別 | O02 |
| 2 封裝與驗證 | O03 |
| 3 Service 與組合 | O05 |
| 4 拆分職責 | O05、W02 |
| 5 第一個 Controller | M01（M02 說明流程） |
| 6 Model / ViewModel | M03 |
| 7 Razor View | M01 初次出現，M05 深入 |
| 8 表單與 Model Binding | M04 |
| 9 EF6 | D01 |
| 10 CRUD 與回覆 | P01（回覆的 AJAX 部分在 M06） |

- **EF6 工作流程**：Code First 為暫定方案；K-code-first-vs-database-first 並列 Database First（EDMX）的差異，不宣稱課堂採用哪一種（D8、I23）。
- **模擬使用者**：每次出現 `SimulatedCurrentUser` 都標示「模擬方案不可用於正式環境，正式環境應使用 ASP.NET Identity / OWIN」，並區分 Authentication 與 Authorization。

## 9. 內容審查結果

validate 通過不代表內容正確，因此另外以原文逐條核對。審查中發現並修正的問題：

- **XSS 與 CSRF 的說法超出原文**：原寫「XSS 能讀到 token」，改為 MS07 的原意「XSS 漏洞會破壞 CSRF 防禦」（K-csrf-antiforgery、M04）。
- **O03 練習的解析錯誤**：`AsReadOnly` 的說明有誤，已修正。
- **引用位置錯誤**：
  - D01 的 MS15 生命週期引用改為 §Lifetime。
  - K-dbcontext-change-tracking 的 MS16 段落名稱，依原文改為 §Finding entities using primary keys。
- **引用的來源未列在 front matter**：O02 補上 S02-03，M03 補上 MS05。
- **C01 的定義超出來源**：MS01 沒有提到 System.Web，該定義改標 SELF；MS04 原用來支持「Model ≠ DAL」，但原文沒有這個說法，改為描述 MS04 實際的資料夾組織方式。
- **程式碼註解超出來源**：K-code-first-vs-database-first 原寫「名為 Id 即主鍵」，但 MS09 只說依慣例找出主鍵，已改為「細節待 Phase 3 驗證」。
- **P01 斷言了未經來源支持的細節**：
  - 刪除流程原寫「302」，改為「重新導向（來源未寫明狀態碼）」。
  - 練習 1 的攻擊情境改寫得更精確。
- **程式碼不完整**：M01 Razor 範例補上命名空間註解；M06 補上 `ViewBag.ParentId` 與 `TrySkipIisCustomErrors`。
- **版本混用**：所有 C# 範例以 C# 7.3 撰寫，validate 的版本掃描通過。Core／EF Core 只出現在加上 `core` 旗標的對照區塊中（C01、P02）。

## 10. 知識衝突與處理

| 衝突 | 處理 |
|---|---|
| 內聚的定義：S02-08 的說法與一般定義不同 | K-coupling-cohesion 並列兩種說法；一般定義暫無已驗證來源，標為 SELF |
| SSR 一詞：S04 的用法 | M06 說明 S04 的語境，以及它與 MVC 5 伺服器渲染的關係 |
| 驗證時機：MS06 與 MS23 描述角度不同 | K-modelstate-validation 並列兩者，說明分別在描述哪一層 |
| Model 的範圍：MS02／MS04 與 MS18 | M03 說明 Model 的範圍依架構而異 |
| RedirectToAction 的 HTTP 狀態碼 | MS19 沒有寫明，K-prg-redirecttoaction 與 P01 不做斷言，留待 Phase 3 實測 |

## 11. 真實測試結果

執行指令（PowerShell 寫法；本次在 Git Bash 以對應路徑執行）：

```powershell
.venv\Scripts\python scripts\build.py
.venv\Scripts\python scripts\build.py --mode preview
.venv\Scripts\python scripts\validate.py --site build/preview --report reports/validate-latest.md
.venv\Scripts\python -m unittest discover -s tests -t tests
.venv\Scripts\python scripts\sources_tool.py status
```

- **build**：
  - production：`pages=2 articles_included=0/37`，docs/ 只有首頁與來源頁。
  - preview：`pages=39 articles_included=37/37`。
- **validate**：`PASS（errors 0、warnings 0）`。
  - 來源 41 筆：verified 2、absorbed 34、pending 2、blocked 3。
  - 發布門檻 33/5。
  - 報告存於 `reports/validate-latest.md`。
- **unittest**：`Ran 83 tests ... OK`。Phase 1 有 59 項，Phase 2 新增 22 項規則測試，並更新了 registry 測試。
- **吸收冪等**：重跑 `record-absorb MS05` 輸出「已存在相同雜湊的紀錄，未變更」，紀錄前後都是 34 筆。
- **本機瀏覽**：以 `http.server 8001` 實測 `/`、`/lessons/P01.html`、`/lessons/K-code-first-vs-database-first.html`、`/sources.html`、`/assets/style.css`，全部回傳 200；頁面都有草稿預覽橫幅，含程式碼的頁面都有「尚未編譯驗證」提示。
- **過程中發生的失敗**：validate 曾回報 `SITE_RAW_LEAK`，原因是 MS08、MS14 的 notes 寫了 raw/ 內的檔名。已改寫 notes 並記錄為 I29，重跑後通過。
- **未執行**：Playwright 瀏覽器測試（依 D7 排在 Phase 4）、C# 編譯（Phase 3）。

## 12. Phase 2 驗收標準

| # | 標準 | 結果 |
|---|---|---|
| 1 | 17 個單元皆有實質草稿 | ✅ 每篇 153–360 行 |
| 2 | ≥ 5 篇教學來源已驗證並吸收（不含 MT） | ✅ 33 篇 |
| 3 | OOP 與 MVC 主線皆有已吸收來源 | ✅ |
| 4 | MVC 5 與 EF6 的框架說明有官方依據 | ✅ 依據 MS01～MS24。沒有官方來源的行為標為 SELF 待驗證（I27），不算已有依據 |
| 5 | 每個單元有引用、程式碼、練習 | ✅（validate 與 RealWikiRules 測試） |
| 6 | 合理的概念關聯 | ✅ 225 條反向連結，沒有孤立頁或循環 |
| 7 | index、log、backlinks、吸收紀錄已更新 | ✅ |
| 8 | 重複吸收測試通過 | ✅（實際重跑與單元測試） |
| 9 | 草稿預覽可建置與瀏覽 | ✅ |
| 10 | 所有測試實際執行 | ✅ 83 / 83 |
| 11 | 授權與隱私檢查 | ✅ LIC_VERBATIM、SITE_RAW_LEAK 通過；raw/ 在 gitignore；沒有個資與密碼 |
| 12 | 正式站未提前發布 | ✅ docs/ 0 篇文章，SITE_UNPUBLISHED_LEAK 通過 |

## 13. 草稿網站建置與瀏覽

```powershell
cd <專案根目錄>
.venv\Scripts\python scripts\build.py --mode preview
.venv\Scripts\python -m http.server 8001 --directory build/preview
# 瀏覽 http://localhost:8001/ ，按 Ctrl+C 停止
```

## 14. 尚未驗證的 C# 範例

所有文章都沒有設定 `code_verified`，含 C# / Razor 程式碼的頁面都會顯示「尚未編譯驗證」。程式碼主要集中在：

- **純 C#**：O01～O05 的 `Guestbooks`、`IGuestbookStore`、`MemoryGuestbookStore`、`EntryFormatter`。
- **MVC 5**：
  - M01、M02、M04、M05、M06、P01 的 `GuestbooksController`（Index、Create、Edit、Delete、Reply）。
  - M03 的 `GuestbookService`、ViewModel。
  - M05 的 Razor View（`Index`、`_GuestbookItem`、`_Layout`、`_ReplyForm`、`_ReplyItem`、`Delete`）。
- **EF6**：D01 的 `GuestbookContext`、連線字串，以及 Code First 的 Migrations 指令。

待 Phase 3 實測的 SELF 行為（I27）：
- Razor `@` 預設 HTML 編碼；
- `Html.Partial`；
- `Json()` 與 JsonRequestBehavior；
- `Request.IsAjaxRequest`；
- `TrySkipIisCustomErrors`；
- `EntityState.Modified` 產生的 UPDATE 欄位；
- 修改被追蹤實體時只更新變更的欄位；
- Code First 的主鍵慣例；
- `RemoveRange` 刪除回覆；
- RedirectToAction 的狀態碼；
- Database First 搭配 partial class 與 metadata 類別加上驗證屬性。

## 15. 已知限制與待補充來源

- **S01、S03、S05 仍 blocked**：
  - S05 會影響 EF6 主線（D8）與課堂舊寫法的對照，需要使用者提供公開匯出或教材。
  - S03 需要可核對的字幕或逐字稿。
  - S01 需要可閱讀的副本，例如列印的 PDF。
- **MS08 延後**：Contoso University 多篇教學，篇幅長，可在 Phase 3 補充 CRUD 與關聯資料。
- **缺少已驗證官方來源的主題**：Razor 輸出編碼（XSS）、AJAX 判斷與 JSON 回傳、內聚的一般定義、EF6 從既有資料庫產生 Code First 類別的做法。
- 文章長度方面，M04（360 行）與 P01（320 行）超過約 150 行的建議。目前已把子題拆成概念頁，審核時可決定是否再拆。
- 文章全部為 draft；Phase 4 的 UI（搜尋、互動、Playwright）尚未開始。

## 16. Phase 3 執行建議

1. **建立可編譯專案**：在 `examples/mvc5/` 以 VS2022 建立 .NET Framework 4.8 MVC 專案與 EF6，依 P01 的「實作計畫」實作 8 個 Action 與 View，記錄 MSBuild 實際輸出，並註明「VS2019 未測」。
2. **實測 SELF 行為**：逐項實測 §14 的行為（以 SQL Profiler 或 `Database.Log` 觀察 SQL、以瀏覽器觀察狀態碼），把結果回寫文章並移除「Phase 3 驗證」標記；通過的文章再設定 `code_verified: true`。
3. **補官方來源**：Razor 編碼、`Html.Partial`、`Json`、`IsAjaxRequest` 等，以 MVC 5.2 API 參考補登錄並 ingest。
4. **處理 blocked 來源**：取得 S05 後決定 EF6 主線（D8），並更新 K-code-first-vs-database-first 與 P01。
5. **整理文章狀態**：完成以上驗證後，把通過自查的文章改為 `reviewed`，提交使用者批次審核，經確認後才標 `published`。

## 17. 待使用者審核的事項

- 37 篇草稿內容（建議從預覽站的 O01 → P02 依序瀏覽）。
- 決策 I15–I30，尤其是：
  - I19：`Guestbooks` 命名；
  - I20：不使用 Repository；
  - I22：刪除時一併刪除回覆；
  - I28：全部維持 draft。
- 是否提供 S01、S03、S05 的內容。
