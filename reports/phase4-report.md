# Phase 4 交付報告：網站 UI/UX 設計與開發

- 日期：2026-12-09～2026-12-10（Asia/Taipei）
- 範圍：Phase 4 Task 0～12。沒有發布任何文章，沒有進入 Phase 5，也沒有執行 git、commit、push 或部署。
- 進度紀錄：`reports/phase4-progress.md`。指令摘要：`reports/phase4-instruction.md`。
- 決策：decisions.md 的 P4-D1～P4-D14。設計規格：`reports/design-system.md`。

---

## 1. 完成的 Task

| Task | 內容 | 狀態 | 證據 |
|---|---|---|---|
| 0 | 持久化進度文件 | 完成 | reports/phase4-progress.md |
| 1 | Phase 3 遺留問題 | 完成 | 第 2 節 |
| 2 | Design System | 完成 | style.css 與 design-system.md |
| 3 | 首頁（12 個元素） | 完成 | index.html；截圖 site-home-* |
| 4 | 文章三欄版面 | 完成 | lessons/*.html；ST-02、ST-12、ST-13 |
| 5 | 程式碼閱讀體驗 | 完成 | highlight.py；ST-11；截圖 site-code-block-light |
| 6 | Bigram 全文搜尋 | 完成 | searchindex.py、app.js；ST-05～08、ST-21 |
| 7 | 學習路線與知識庫頁 | 完成 | 知識圖只產生資料與入口，完整視覺化屬於 Phase 5 |
| 8 | 基礎網站功能 | 完成 | ST-09～16、ST-18 |
| 9 | Interactive Lab 介面規劃 | 完成（只有規劃） | wiki/practice/labs.yaml、lab.html、labs.json |
| 10 | LLM Wiki 建置整合 | 完成 | build.py、validate.py 隔離檢查、ST-03、ST-21 |
| 11 | Playwright 網站測試 | 完成 | site_browser_test.py，PASS 22/22 |
| 12 | 驗收與本報告 | 完成 | 第 7 節 |

## 2. Phase 3 遺留問題的處理（Task 1）

| 問題 | 處理 | 結果 |
|---|---|---|
| 已審查的文章不得發布 | 維持 reviewed 37 篇、published 0 篇 | 正式站 0 篇文章頁；搜尋索引 0 篇（ST-21） |
| K-coupling-cohesion 缺少可靠來源 | ingest 並 absorb S08（SWEBOK Guide v4.0a，IEEE Computer Society，第 3 章 §1；定義引用 ISO/IEC/IEEE 24765:2017） | 知識衝突 #1 已處理；文章 draft → reviewed |
| `[NonAction]` 沒有執行測試 | 新增 UT-NA-01：`ControllerActionInvoker.InvokeAction` 對 `[NonAction]` 方法回傳 false | PASS |
| 沒有無參數建構式的 Controller | 新增 UT-CF-01～03：預設 factory 拋出 InvalidOperationException（內含 MissingMethodException）；一般 Controller 可以建立；自訂 DependencyResolver 可以建立 | PASS |
| EDMX、Migrations | 維持只有文件依據，**沒有實際執行**，報告與文章都如此標示 | 不宣稱已驗證 |
| Bind、OwnerId、Modified 結論的適用範圍 | M04、K-bind-overposting、P01 加上「結論的適用範圍」說明（KV-SCOPE-01 標為 PARTIAL） | 已標示 |
| 瀏覽器行為 | 以 Playwright 測試 BT-01～08（guestbook.js 的 fetch 回覆、驗證失敗片段、PartialView AJAX、fetch 遇到 302、PRG 重新整理、對照組、console） | 8/8 PASS。BT-02 發現 bug：第一則回覆插入後，「尚無回覆。」沒有移除，已修正 guestbook.js |
| 報告 | knowledge-validation.md 的 Phase 4 段落：140 項中 PASS 105、FAIL 13（皆已修正）、PARTIAL 13、NOT_RUN 5、NOT_APPLICABLE 4；code-validation.md 已重新產生 | — |

最新範例驗證：`verify_examples.py mvc5` PASS 43/43 步驟（單元測試 43、HTTP 28、瀏覽器 8）。oop 的 14/14 證據沿用 Phase 3，因為範例沒有變更、雜湊仍相符。

## 3. 設計系統

詳見 `reports/design-system.md`。重點如下：

- **風格**：Modern Technical Editorial × Engineering Blueprint。細格線（`.blueprint`）只用在 Hero 與頁首。圓角最大 10px，不使用漸層或玻璃效果。只用系統字型，不使用外部 CDN。圖示是自製的 inline SVG。
- **品牌**：名稱 ARCHITECT，標語「From Objects to Architecture.」，中文副標「從物件思維到 Web 架構」。標誌是自製的 M／V／C 三節點 SVG。
- **顏色**：六個指定的品牌色都保留為 tokens。這些品牌色在淺色背景上對比只有 1.8～2.6:1，所以淺色主題的文字改用同色相的深色（P4-D2）。主要文字組合的對比是 5.0～17:1，完整數值見設計文件。
- **主題**：淺色與深色兩套語意 tokens，另有分類色 `.t-*` 與程式碼 tokens。
- **其他 tokens**：字體、間距（4px 基準）、圓角、陰影、動畫（reduced-motion 時歸零）、版面、層級、斷點（1280、1024、640）。

## 4. 新增與修改的檔案

| 類別 | 檔案 |
|---|---|
| 新增：建置 | `scripts/highlight.py`（語法上色）、`scripts/searchindex.py`（bigram 索引）、`scripts/site_browser_test.py`（ST-01～22）、`scripts/report_code_validation.py`、`scripts/resync_wiki_code.py`（後兩者由 scratchpad 移入專案） |
| 新增：版型與資產 | `templates/assets/app.js`、`templates/assets/favicon.svg` |
| 改寫 | `templates/page.html`、`templates/assets/style.css`（整套設計系統）、`scripts/build.py`（全部頁面與資料檔） |
| 修改 | `scripts/validate.py`（SITE_UNPUBLISHED_LEAK 擴及搜尋索引與 graph.json；新增 SITE_INDEX_MODE、SITE_INDEX_FORMAT）、`scripts/wikilib.py`（verified-browser、sketch-official、sketch-antipattern） |
| 資料 | `wiki/practice/labs.yaml`（新增）、`sources/registry.json`（S08）、`sources/notes/S08.md`、`wiki/_absorb_log.json`（由工具寫入）、`wiki/log.md`，以及文章 13 篇（Task 1） |
| 範例 | `examples/mvc5/Guestbook.Tests/ControllerPipelineTests.cs`（新增）、`examples/mvc5/tools/mvc5_browser.py`（新增）、`mvc5_verify.py`、`Program.cs`、`Guestbook.Tests.csproj`、`Scripts/guestbook.js` |
| 測試 | `tests/test_phase4_site.py`（新增，18 項）、`tests/test_build.py` 與 `tests/test_phase3_sync.py`（各調整一處斷言以配合新 HTML，原本的檢查目的不變） |
| 文件 | `reports/design-system.md`、`reports/phase4-progress.md`、`reports/phase4-instruction.md`、`reports/phase4-report.md`、`decisions.md`（P4-D1～14）、`AGENTS.md` §6（新旗標說明與修訂紀錄）、`README.md`、`requirements-dev.txt` |
| 證據 | `reports/evidence/site-browser-latest.{json,md}`、`reports/evidence/mvc5-latest.*`、`reports/evidence/screenshots/site-*.png`（15 張）、`mvc5-ajax-reply.png`、`reports/validate-latest.md`、`reports/code-validation.md`、`reports/knowledge-validation.md` |
| 產物（由 build 產生） | `docs/`、`build/preview/` |

## 5. 頁面清單

| 頁面 | 內容 | 正式站（docs/） | 預覽站 |
|---|---|---|---|
| `index.html` | 導覽、Hero、標語、目的、MVC SVG 圖、CTA、可點擊的學習路線、分類、資料驅動統計（8 項）、Lab 入口、LLM Wiki 介紹、含 GitHub 資訊的 footer | ✔（路線卡片皆標示「尚未發布」） | ✔ |
| `learn.html` | 依 curriculum.yaml 自動分層的泳道先修關係圖（SVG），以及同內容的表格 | ✔ | ✔ |
| `explore.html` | 分類、篩選（關鍵字與類型）、每篇的先修、相關、反向連結與來源；知識圖入口（規劃中）與 graph.json 下載 | ✔（空狀態） | ✔ |
| `lab.html` | 模擬與真實 C# 的界線、8 個實驗規格（皆為規劃中）、統一介面區域圖、共用元件，以及取自實測紀錄的情境資料範例 | ✔ | ✔ |
| `search.html` | 搜尋頁，支援 `?q=` 參數 | ✔（索引 0 篇） | ✔（37 篇） |
| `sources.html` | 來源表（含「本站引用」欄）、程式碼驗證四類說明與數量 | ✔ | ✔ |
| `lessons/<ID>.html` | 三欄文章頁 | 0 頁 | 37 頁 |
| 資料檔 | `assets/search-index.js`、`assets/graph.json`、`assets/labs.json` | 只含已發布文章 | 全部 |

建置結果：preview 43 頁（37 篇）；production 6 頁（0 篇）。

## 6. 功能狀態

| 功能 | 狀態 | 說明 |
|---|---|---|
| 主題切換 | 完成 | 依系統偏好，記錄在 localStorage `architect-theme`；head 的 inline script 避免畫面閃爍；`aria-pressed` 同步 |
| 響應式導覽與抽屜 | 完成 | 1023px 以下改為抽屜，有焦點陷阱；Esc 關閉，焦點回到按鈕；非文章頁也有抽屜 |
| 章節樹收合與目前頁高亮 | 完成 | 使用 `<details>` 與 `aria-current="page"` |
| 本頁目錄與 scrollspy | 完成 | 1280px 以上為右欄，以下改為可收合目錄 |
| 麵包屑、上一篇／下一篇 | 完成 | 順序為 curriculum 的單元，之後是概念頁 |
| 搜尋快速鍵 | 完成 | `/`、Ctrl／⌘ + K |
| 程式碼複製 | 完成 | 不含行號；有文字回饋與 aria-live 宣告；無法存取剪貼簿時顯示「複製失敗」 |
| 回到頁首 | 完成 | 右欄按鈕與浮動按鈕 |
| reduced-motion | 完成 | — |
| 空狀態與錯誤狀態 | 完成 | 搜尋：空白、只有符號、無結果、索引載入失敗、正式站無文章；知識庫：無文章、無符合結果 |
| 程式碼：語言標籤、上色、行號、水平捲動、驗證狀態 | 完成 | 狀態分四類，既有標示全部保留 |
| 解答收合 | 完成 | 以「解析」或「參考解答」開頭的引用區塊；列印時展開 |
| 無 JavaScript 時 | 可閱讀 | 需要 JavaScript 的按鈕會隱藏；搜尋入口退回連結；`<noscript>` 提供說明 |
| 知識關聯圖（互動） | **規劃中（Phase 5）** | 已有資料檔 graph.json（節點與連線）與入口 |
| 8 個 Interactive Lab | **規劃中（Phase 5）** | 只有規格，沒有模擬 |
| 學習進度、測驗 | **未做** | 屬於 P1，Phase 5 |

## 7. 瀏覽器測試結果

**網站測試**：`scripts/site_browser_test.py`，PASS **22/22**。執行環境：Chromium 159.0.8154.6、Playwright 1.65.3。網站以 `/architect/` 子路徑提供。完整結果見 `reports/evidence/site-browser-latest.md`。

| ID | 項目 | 結果 |
|---|---|---|
| ST-01 | 43 頁 × 4 視窗（1920×1080、1440×900、768×1024、390×844）：HTTP 200、無 console error、無頁面水平溢出 | PASS |
| ST-02 | 長文章 M04、P01（手機、平板）：程式碼在區塊內捲動，頁面不溢出 | PASS |
| ST-03 | 子路徑：深層網址加錨點後重新整理、導覽、目錄網址；沒有任何請求跳出子路徑 | PASS |
| ST-04 | 斷鏈：所有站內連結、資源與錨點 | PASS |
| ST-05 | 12 個指定搜尋詞都有結果，結果含標題、分類、片段（標記位置正確）與連結；M04 的第一筆是 M04 | PASS |
| ST-06 | 搜尋邊界：空白、只有符號、HTML 注入（不產生元素）、大小寫一致、無結果、↓ 與 Enter | PASS |
| ST-07 | 搜尋頁的 `?q=` 與表單送出 | PASS |
| ST-08 | 搜尋對話框的焦點管理 | PASS |
| ST-09 | 主題：依系統偏好、保存、換頁保持、aria-pressed | PASS |
| ST-10 | 行動版抽屜：開啟、焦點陷阱、Esc、焦點返回、非文章頁可用 | PASS |
| ST-11 | 複製：剪貼簿內容與原始碼一致、不含行號、按鈕回饋 | PASS |
| ST-12 | 目錄高亮、回到頁首、平板以下的可收合目錄 | PASS |
| ST-13 | 章節樹、目前頁、麵包屑、下一篇、相關連結、來源 | PASS |
| ST-14 | 來源頁錨點，並列出 blocked 來源 | PASS |
| ST-15 | 知識庫篩選與空結果 | PASS |
| ST-16 | 鍵盤：第一個 Tab 停在跳到主要內容的連結；首頁連按 40 次 Tab，每個焦點都可見 | PASS |
| ST-17 | 文字對比估算（9 頁 × 淺色、深色） | PASS |
| ST-18 | prefers-reduced-motion | PASS |
| ST-19 | 語意結構：每頁一個 h1 與一個 main、lang、可存取名稱、圖片 alt、無重複 id | PASS |
| ST-20 | 截圖 | PASS |
| ST-21 | 正式站：模式為 production、沒有草稿橫幅、搜尋與知識庫顯示「沒有已發布文章」的說明 | PASS |
| ST-22 | 正式站首頁截圖 | PASS |

**測試過程中發現並修正的問題**（第一次執行為 18/22）：

- 抽屜的焦點陷阱失效：Chromium 對收合的 `<details>` 內的連結仍回傳 offsetParent，因此被誤判為可聚焦。
- 複製比對失敗：Windows 剪貼簿會把換行轉成 CRLF。這是測試的比對方式問題，已在測試中正規化換行，網站本身沒有錯誤。
- 目錄高亮與回到頁首的判定失敗：平滑捲動尚未結束就檢查。這也是測試的問題，已改為等待條件成立。
- 搜尋結果以 Enter 開啟時，測試沒有等待換頁完成（測試的問題）。

另外，在人工檢查截圖時發現並修正：

- 手機版頁面水平溢出：來源，包括引文、chip、來源清單。
- 搜尋片段的標記錯位：NFKC 正規化把「…」轉成「...」，字串長度改變。
- 側欄概念頁的 ID 與標題擠在同一行。
- 標題列半透明，捲動時底下的內容透出。
- 學習路線圖被縮小，文字過小。
- 淺色主題的程式碼行號對比只有 4.03:1：CSS 偽元素不在自動檢查範圍內，因此由人工計算發現，已改為 5.02:1。

**其他驗證**：
- unittest：120/120 OK（Phase 3 結束時 102 項，增加 18 項）。
- validate（含 `--site build/preview`）：PASS，error 0、warning 0。
- mvc5：43/43；oop：14/14（Phase 3 的證據）。

## 8. 截圖（`reports/evidence/screenshots/`）

**桌機與手機**

| 檔案 | 內容 |
|---|---|
| `site-home-desktop-light.png` | 首頁，1440 |
| `site-home-mobile-light.png` | 首頁，390 |
| `site-chapter-desktop-light.png` | M04 三欄，1440 |
| `site-chapter-xl-light.png` | P01，1920 |
| `site-chapter-tablet-light.png` | M04，768（單欄、可收合目錄） |
| `site-chapter-mobile-dark.png` | M04，390 |
| `site-mobile-drawer.png` | 手機抽屜導覽 |
| `site-code-block-light.png` | 程式碼區塊（語言、狀態、複製、行號） |
| `site-search-dialog-light.png` | 搜尋對話框 |
| `site-learn-desktop-light.png` | 學習路線圖 |
| `site-lab-desktop-light.png` | Lab 規劃頁 |
| `site-production-home-light.png` | 正式站首頁（0 篇已發布） |
| `mvc5-ajax-reply.png` | Guestbook 的 AJAX 回覆（BT-02） |

## 9. 深色與淺色截圖

| 淺色 | 深色 |
|---|---|
| `site-home-desktop-light.png` | `site-home-desktop-dark.png` |
| `site-chapter-desktop-light.png` | `site-chapter-desktop-dark.png` |
| `site-chapter-tablet-light.png` | `site-chapter-mobile-dark.png` |
| `site-learn-desktop-light.png` | `site-explore-desktop-dark.png` |

截圖以預覽站拍攝，所以頁面上方有「草稿預覽」橫幅。

## 10. 已知 UI/UX 問題

1. **正式站沒有文章**：37 篇都是 reviewed，必須經使用者批次審核並標為 published，正式站才會出現文章、搜尋結果與知識庫卡片。這是規則要求的結果，不是錯誤。
2. **學習路線圖的連線**：跨泳道的長曲線（例如 W02 → M01、C01 → P01）會穿過其他泳道。資訊正確，但版面還沒有最佳化。窄螢幕上需要水平捲動，表格提供相同資訊。
3. **搜尋排序**：使用簡單加權（ID、標題、標籤、標題列、摘要、正文），不是 TF-IDF。一般詞（例如「MVC」）會回傳大部分文章。單一中文字的查詢改用全文掃描。
4. **搜尋索引大小**：預覽站 471 KB（gzip 後約 159 KB），第一次開啟搜尋時才載入。文章增加後需要重新評估。
5. **首頁內容較長**：路線區塊列出全部 17 個單元。在手機上需要較長的捲動。
6. **Footer 的 GitHub 資訊**：儲存庫尚未建立，所以只寫「尚未建立／尚未部署」，沒有放假的連結。
7. **列印樣式**：只做基本處理（隱藏導覽、展開解答），沒有逐頁檢查。
8. **Hero 的 MVC 圖**：在手機上排在文字下方，SVG 文字較小，可以放大閱讀。

## 11. 可及性與限制

- **目標**：WCAG 2.1 AA。
- **自動測試涵蓋的範圍**：
  - 文字對比估算（ST-17），包含兩種主題與 9 個代表頁。
  - 焦點可見與跳到主要內容（ST-16）。
  - 抽屜與對話框的焦點管理（ST-08、ST-10）。
  - 鍵盤選擇搜尋結果（ST-06）。
  - reduced-motion（ST-18）。
  - 語意結構（ST-19）。
  - 可捲動的區塊可以聚焦。
  - 主要按鈕（`.btn`、`.icon-btn`）的點擊區是 44×44px；複製按鈕為 36px 高，篩選按鈕與主導覽為 40px 高。WCAG 2.1 AA 沒有點擊區大小的要求（2.5.5 屬於 AAA），列為後續改善項目。
- **不能宣稱完全符合 WCAG 2.1 AA**，原因如下：
  - 沒有用螢幕閱讀器（NVDA、VoiceOver）實測。
  - 對比估算不包含 CSS 偽元素、SVG 文字與藍圖格線上的文字。行號就是由人工計算後發現並修正的。
  - 200% 縮放與 1.4.10、1.4.12 等文字間距準則沒有系統化測試。
  - 只測試 Chromium，Firefox 與 Safari 未測。
- **網站的界線**：網站是靜態的。瀏覽器不執行 C#、ASP.NET 或 SQL Server。Lab 頁面也明確區分 JavaScript 模擬與真實 C# 驗證。
- **輸出安全**：
  - 建置輸出不含原始資料路徑、絕對路徑或使用者名稱（test_phase4_site 測試，加上 validate 的 SITE_RAW_LEAK、SITE_ROOT_URL）。
  - 證據檔中的路徑已改寫為 `<ROOT>`。
- **未執行的部分**：EDMX、Migrations、VS2019 都沒有執行，相關內容維持文件依據。

## 12. 效能（本機 http.server、Chromium，未限速，僅供參考）

| 項目 | 數值 |
|---|---|
| style.css | 57.6 KB（gzip 11.2 KB） |
| app.js | 22.8 KB（gzip 7.2 KB） |
| M04.html | 80.2 KB（gzip 19.4 KB），1,571 個 DOM 節點 |
| 首頁 HTML | 33.2 KB |
| 搜尋索引（預覽站） | 471 KB（gzip 159 KB），使用時才載入；本機載入約 26 ms |
| graph.json（預覽站） | 66.7 KB，頁面不載入，只供下載 |
| DOMContentLoaded（有快取） | 首頁約 20 ms、M04 約 37～82 ms、P01 約 37～65 ms；第一次（冷啟動）首頁約 394 ms |
| 外部請求 | 0 個（無 CDN、字型或追蹤） |

沒有在真實網路與行動裝置上測試，以上數字不代表 GitHub Pages 上的實際表現。

## 13. 如何啟動預覽

```powershell
# 建置兩個網站
.venv\Scripts\python scripts\build.py --mode preview
.venv\Scripts\python scripts\build.py

# 草稿預覽站（含 37 篇 reviewed 文章；有「草稿預覽」橫幅與 noindex，不得部署）
.venv\Scripts\python -m http.server 8001 --directory build/preview
# 瀏覽 http://localhost:8001/

# 正式站（目前 0 篇已發布）
.venv\Scripts\python -m http.server 8000 --directory docs
# 瀏覽 http://localhost:8000/

# 重跑測試
.venv\Scripts\python -m unittest discover -s tests -t tests
.venv\Scripts\python scripts\validate.py --site build/preview --report reports/validate-latest.md
.venv\Scripts\python scripts\site_browser_test.py
```

建議檢視的頁面：
- 首頁
- `learn.html`
- `explore.html`
- `lessons/M04.html`（長文章與程式碼）
- `lessons/P01.html`
- `lessons/K-model-binding.html`
- `lab.html`
- `sources.html#verification`
- 試試搜尋快速鍵 `/`
- 縮小視窗檢查手機版

## 14. Phase 5 建議（未開始，需使用者同意）

1. **先做文章批次審核**：決定哪些 reviewed 文章可以改為 published。正式站目前是空的，Phase 5 的互動要放在已發布的文章旁才有意義。
2. **第一批互動（AGENTS §9）**：
   - Request Flow：直接使用 labs.yaml 中取自 `mvc5-flow-*.log` 的步驟。
   - Model Binding 模擬器：依 UT-MB 與 HT 的實測結果設計。
   - 章節小測驗與 localStorage 學習進度（含重設）。
   - 共用 labs.yaml 的 spec 元件：SimulationBadge、StepPlayer、StateTable、CodePane、HttpPane、EvidenceLink。
3. **第二批**：
   - 以 graph.json 製作互動知識關聯圖，需支援鍵盤在節點間移動。
   - 封裝與多型沙盒、類別實例化模擬、CRUD 模擬。
4. **改善**：
   - 學習路線圖的連線繞線。
   - 搜尋改用 TF-IDF 或 BM25 排序，並在文章增加時考慮分片索引。
   - 首頁路線區塊在手機上改為可收合。
5. **可及性**：
   - 以 NVDA 實測主要流程。
   - 測試 200% 縮放與文字間距。
   - 補上 Firefox 測試（Playwright 可以加入）。
6. **部署準備（Phase 6）**：
   - 建立儲存庫後更新 footer 與 README 的實際網址。
   - 在真實的 GitHub Pages 子路徑重跑 ST-03 與 ST-04。

---

**停止點**：Phase 4 到此結束。正式站沒有任何文章被發布，沒有進入 Phase 5，也沒有執行 git、commit、push 或部署。請檢視實際網站畫面。
