# Phase 5.5 進度：Visual Debugger

> 每完成一個主要工作就更新本檔。狀態：☐ 未開始／◐ 進行中／☑ 完成。
> 範圍與停止條件見使用者指示「ARCHITECT V2.0 — Interactive Learning Foundation」。完成 Visual Debugger 並驗證通過後，才開始 Phase 5.7（Knowledge Graph）。

| # | 工作 | 狀態 | 證據 |
|---|---|---|---|
| 0 | 確認工作區與 Git 狀態（develop＝origin/develop＝4dd4359；main＝924a613；工作區乾淨） | ☑ | `git status -sb`、`git rev-parse` |
| 1 | 補齊經驗證的 C# 範例（封裝實驗需要可執行的 Main） | ☑ | 新增 `examples/oop/Architect.Oop/O03/EncapsulationDemo.cs`；`verify_examples.py oop` PASS（VS2022 MSBuild 17，輸出與 expected-output.txt 一致） |
| 2 | 實驗資料 Schema 與編譯器（YAML → 每一步完整狀態） | ☑ | `scripts/experiments.py` |
| 3 | 八個實驗資料檔 | ☑ | `wiki/practice/experiments/*.yaml`；`python scripts/experiments.py` 8／8 verified |
| 4 | 建置：實驗頁、互動實驗入口、文章內的實驗入口 | ☑ | `scripts/debugger_pages.py`、`build.py`（lab.html、lab/<id>.html、文章「知識關聯 › 互動實驗」） |
| 5 | 前端播放器（debugger.js）與樣式 | ☑ | `templates/assets/debugger.js`、style.css §16 |
| 6 | 單元測試（資料與 C# 範例結果一致、前進後退一致） | ☑ | `tests/test_phase55_debugger.py` 23 項；全部 162 OK |
| 7 | 瀏覽器測試（切換、鍵盤、手機、reduced-motion、字級、對比） | ☑ | VD-01～14 PASS（`feature-browser-latest.md`） |
| 8 | 既有回歸測試（Python、Browser 25、Backend 34、CI） | ☑ | Python 162 OK、validate PASS、site_browser_test 23/23（--no-shots；截圖項目於最終回歸執行）、Backend 34/34 |
| 9 | 截圖與操作影片（本機） | ☑ | `reports/evidence/phase5.5/`（不提交，R1-D4） |
| 10 | 報告與規格文件 | ☑ | `phase5.5-report.md`、`visual-debugger-spec.md` |
