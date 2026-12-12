# Phase 4 進度紀錄（可恢復工作的唯一依據）

> Phase 4：網站 UI/UX 設計與開發。指令全文保存於 `reports/phase4-instruction.md`（若不存在，見使用者 Phase 4 訊息）。
> 本檔每完成一個主要 Task 即更新。未完成的項目不得標為完成。日期採 Asia/Taipei。

## 目前狀態

- 目前執行：無。Phase 4 全部完成，已停止，等待使用者檢視網站畫面（不得自行進入 Phase 5）
- 已完成：Task 0～12（2026-12-10）
- 2026-12-09（歷程）：templates/assets/style.css（全部 tokens 與元件）、templates/assets/app.js（主題、抽屜、TOC、複製、搜尋、篩選）、scripts/highlight.py（語法上色，87 區塊往返 0 差異）、scripts/searchindex.py（bigram 索引）、wiki/practice/labs.yaml（8 個實驗＋統一規格）
- 2026-12-09 更新：templates/page.html 已改寫（header、搜尋對話框、footer、主題初始化 inline script）；scripts/build.py 已重構（index/learn/explore/lab/search/sources/lessons 三欄、search-index.js、graph.json、labs.json）；validate.py 新增搜尋索引與 graph.json 的未發布洩漏檢查（SITE_UNPUBLISHED_LEAK、SITE_INDEX_MODE、SITE_INDEX_FORMAT）；tests/test_phase4_site.py（+18 測試）；test_build / test_phase3_sync 兩處斷言隨新 HTML 調整。
- 驗證：unittest 120/120 OK；build preview 43 頁（37 篇）、production 6 頁（0 篇）；validate（含 --site build/preview）PASS 0/0。
- 2026-12-10 更新：瀏覽器畫面檢查後修正：手機水平溢出（引文、chip、來源清單、長字串換行）、側欄概念頁排版、標題列不透明、學習路線圖不縮放、註解不用斜體、抽屜焦點陷阱（收合 details 內連結被誤判可聚焦）、搜尋片段標記錯位（NFKC 改變長度）。新增 scripts/site_browser_test.py（ST-01～22），結果 PASS 22/22，證據 reports/evidence/site-browser-latest.{json,md} 與 screenshots/site-*.png（15 張）。unittest 120 OK；validate PASS。
- 2026-12-10 完成：reports/design-system.md、decisions.md P4-D1～14、README／AGENTS §6、wiki/log.md、code-validation.md 重產、reports/phase4-report.md。
- 開始日期：2026-12-09

## Task 清單

| Task | 內容 | 狀態 |
|---|---|---|
| 0 | 持久化進度文件 | 完成 |
| 1 | Phase 3 遺留問題（cohesion 來源、NonAction、Controller 建構式、Bind 說明範圍、Playwright 瀏覽器測試） | 完成 |
| 2 | Design System（tokens、reports/design-system.md） | 完成 |
| 3 | 首頁 | 完成 |
| 4 | 文章三欄版面 | 完成 |
| 5 | 程式碼閱讀體驗 | 完成 |
| 6 | 全文搜尋 | 完成 |
| 7 | 學習路線與知識庫頁面 | 完成 |
| 8 | 基礎網站功能 | 完成 |
| 9 | Interactive Lab 介面規劃 | 完成 |
| 10 | LLM Wiki 建置整合 | 完成 |
| 11 | Playwright 網站測試 | 完成 |
| 12 | 驗收與 phase4-report.md | 完成 |

## 修改檔案

### Task 1
- 新增：examples/mvc5/Guestbook.Tests/ControllerPipelineTests.cs（UT-NA-01、UT-CF-01～03）；examples/mvc5/tools/mvc5_browser.py（BT-01～08）；requirements-dev.txt；sources/notes/S08.md；scripts/report_code_validation.py、scripts/resync_wiki_code.py（由 scratchpad 移入）；reports/phase4-instruction.md
- 修改：Guestbook.Tests/Program.cs、Guestbook.Tests.csproj；tools/mvc5_verify.py（呼叫瀏覽器測試）；Guestbook.Mvc5/Scripts/guestbook.js（修正「尚無回覆。」未移除）；scripts/wikilib.py、build.py（新 kind verified-browser）；tests/test_phase3_sync.py（+1 測試）；sources/registry.json（S08）；wiki/_absorb_log.json（record-absorb）
- 文章：K-coupling-cohesion（S08，draft→reviewed）、M01、M02、M04、M06、K-constructor、K-interface、C01、K-bind-overposting、K-prg-redirecttoaction、P01、P02
- 報告：reports/knowledge-validation.md（Phase 4 更新段落）、reports/code-validation.md、reports/evidence/mvc5-latest.*、reports/evidence/screenshots/mvc5-ajax-reply.png

## 已執行指令與結果

- `pip install playwright pypdf`（.venv）→ playwright 1.65.3、greenlet 3.5.6、pypdf 7.3.1
- `PLAYWRIGHT_BROWSERS_PATH=0 python -m playwright install chromium` → Chromium 159.0.8154.6 裝在 .venv 內
- `scripts/verify_examples.py mvc5` → PASS 43/43 步驟；單元測試 43/43；HTTP 28/28；瀏覽器 BT 8/8
- `sources_tool.py record-absorb S08 --articles K-coupling-cohesion --date 2026-12-09`

## 測試結果

- Task 1 結束時：Python unittest 102/102；mvc5 43/43 步驟（UT 43、HT 28、BT 8）；oop 未變更（14/14，Phase 3 證據仍有效）；validate PASS（0/0）；文章 37 reviewed、0 published；正式站 0/37。

## Blocker / 未解決問題

- 無 blocker。已知限制見 phase4-report.md §10、§11（未以螢幕閱讀器實測、只測 Chromium、EDMX/Migrations/VS2019 未執行）。

## 最終驗證（2026-12-10）

- build：preview 43 頁（37 篇）；production 6 頁（0 篇、搜尋索引 0 篇）
- unittest 120/120 OK；validate（--site build/preview）PASS 0/0
- site_browser_test.py PASS 22/22；verify mvc5 43/43（Task 1）；oop 14/14（Phase 3 證據仍有效）
- 報告：reports/phase4-report.md（14 項）、reports/design-system.md

## 下一步

1. 等待使用者檢視網站畫面與 phase4-report.md；文章批次審核（published）由使用者決定。
2. Phase 5 只在使用者明確要求後開始（建議見 phase4-report.md §14）。

## 恢復工作的方法

1. 讀本檔「目前狀態」與「下一步」。
2. 讀 AGENTS.md、decisions.md（P4-* 決策）、reports/phase3-report.md。
3. 執行：`.venv\Scripts\python -m unittest discover -s tests -t tests`、`scripts\build.py --mode preview`、`scripts\validate.py --site build/preview` 確認現況。
