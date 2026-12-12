# Phase 1 執行報告（2026-12-06）

## 結論

Phase 1 的 10 項驗收標準均已實際執行並通過（見〈驗收對照〉）。尚未撰寫教學文章，教學來源也尚未 ingest，這些依規劃屬於 Phase 2。

## 驗收對照

| # | 驗收項目 | 結果 | 證據 |
|---|---|---|---|
| 1 | 專案目錄建立完成 | 通過 | 目錄樹見下方；空分類目錄以 .gitkeep 保留 |
| 2 | AGENTS.md 依決策更新 | 通過 | §1–§12 已納入 D1–D14、C1–C5、G1–G9 |
| 3 | 來源登錄格式驗證通過 | 通過 | `validate.py`：errors 0；測試 `test_real_registry_has_no_errors` |
| 4 | blocked 來源狀態正確 | 通過 | S01、S03、S05 為 blocked 並附原因；測試 `test_blocked_sources_are_blocked`、`test_no_teaching_source_is_verified_yet` |
| 5 | Wiki 索引與 log 已建立 | 通過 | `wiki/index.md`（目錄區段自動產生並驗證同步）、`wiki/log.md` |
| 6 | build.py 可實際執行 | 通過 | production 與 preview 都輸出 `BUILD OK` |
| 7 | validate.py 可實際執行 | 通過 | `PASS（errors 0、warnings 0）`，結束碼 0 |
| 8 | 基礎測試有真實執行結果 | 通過 | `Ran 59 tests ... OK`（.venv 與全新 venv 各執行一次） |
| 9 | README 執行方式與實際環境一致 | 通過 | README 的 PowerShell 指令已逐一實際執行；以 pip 24.0 全新安裝 requirements.txt 成功 |
| 10 | 無未授權原始資料進入公開目錄 | 通過 | raw/ 已列入 gitignore；在暫存副本做 git dry-run，raw/ 為 0 筆；測試 `test_docs_contains_no_raw_material` 比對雜湊 |

## 測試明細（59 項，全部通過）

| 測試檔 | 數量 | 涵蓋 |
|---|---|---|
| test_registry.py | 18 | 真實 registry 與 curriculum 有效；blocked 狀態；S02-01～08 獨立登錄；MT 改名；verified 缺雜湊、未知狀態、重複 ID、缺欄位、blocked 缺原因、absorbed 缺吸收紀錄、raw 雜湊不符、raw_path 公開、未知單元；先修循環與不存在的先修 |
| test_articles.py | 18 | fixture 文章有效；程式碼區塊內的引文會被忽略；缺 front matter 或欄位；錯誤狀態；重複 ID；未登錄單元；檔名；斷鏈；根目錄絕對路徑；未知參照；未知引文；引文未列入 sources；已發布引用 pending 來源；sources 為空；reviewed 缺章節；已發布參照草稿；孤立概念頁 |
| test_build.py | 15 | production 排除草稿；preview 含草稿、橫幅與 noindex 且不寫入 docs/；連到未發布頁時正式站不產生連結；引文連到來源頁；原始 HTML 被跳脫；資產複製；可重複建置；拒絕非法輸出目錄；建置後完整驗證通過；衍生檔過期偵測；根目錄 URL 偵測；斷鏈偵測；預覽站誤入 docs/ 偵測；發布門檻阻擋；**/ARCHITECT/ 子路徑 HTTP 爬行**，所有連結皆為 200 |
| test_repo.py | 8 | .gitignore；docs/ 無 raw 內容；docs/ 為 production；真實倉庫完整驗證無 error；registry 為 UTF-8 JSON；record-absorb 冪等、拒絕 pending 來源、拒絕不存在的文章 |

## 遇到的問題與修正

1. **requirements.txt 在全新環境安裝失敗**：Python 3.12.4 內建的 pip 24.0 以系統碼頁 cp950 讀取檔案，遇到中文註解即拋出 UnicodeDecodeError。專案的 .venv 先升級過 pip，所以沒有發生。修正：改為純 ASCII 註解，並以全新 venv 重測通過。
2. **一個測試本身寫錯**：`test_generated_files_detected_as_stale` 修改的是文章標題，但索引區段不含標題，所以本來就不會過期。修正：改為修改 `related`，這會改變反向連結。
3. **Farzaa 方法與 AGENTS 的衝突**：MT02 規定不得修改 `_absorb_log.json`，AGENTS 卻要求 absorb 要記錄狀態。處理：只能由 `sources_tool.py record-absorb` 寫入（決策 I7）。
4. **中文錨點**：markdown-it 會把非 ASCII 網址百分比編碼。處理：validate 比對錨點前先解碼，並新增標題 id 規則（決策 I14）。

## 尚未完成或未測試

- 教學來源都未 ingest：24 筆 pending，屬 Phase 2 工作。
- S01、S03、S05 為 blocked，需要使用者提供內容。
- Playwright 未安裝，也未執行瀏覽器測試：Phase 1 沒有互動 UI（決策 I13）。
- 全文搜尋、知識圖、程式碼複製、主題切換：Phase 4 的 P0 項目。
- MVC 5 範例專案未建立，沒有編譯結果：Phase 3。
- 網站頁面只做了 HTTP 200 與連結檢查，未做可及性（WCAG）檢測。
