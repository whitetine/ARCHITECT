# Phase 5.5R／5.7R 進度：人工驗收改善

> 每完成一個主要工作就更新本檔。狀態：☐ 未開始／◐ 進行中／☑ 完成。
> 開始條件：Phase 5.5／5.7 已推送 develop（`0e9b838`、`0501b59`、`c2f67cd`），第一次人工驗收 VD 3/8、KG 1/8。
> 完成後停止，等待使用者第二次人工驗收；人工驗收項目一律不由 agent 標為通過。

| # | 工作 | 狀態 | 證據 |
|---|---|---|---|
| 1 | UX 審查：Playwright 實際操作、改版前截圖與量測 | ☑ | `scripts/ux_capture.py`；`reports/evidence/phase5.5r/before/`（本機）；phase5.5r-ux-audit.md、phase5.7r-ux-audit.md |
| 2 | 關聯審查（414 條：重複、雙向、屬於與內文連結） | ☑ | phase5.7r-ux-audit.md §4 |
| 3 | VD 資料與編譯器：view、stage、carry、binding、diff、db 同步 | ☑ | `scripts/experiments.py`；8 個 YAML；8 個實驗仍為 verified |
| 4 | VD Model Binding「路由與表單同名」情境（HT-25） | ☑ | `model-binding.yaml`；流程紀錄 5 個標記依序出現 |
| 5 | VD 說明拆短（≤ 60 字）＋note | ☑ | 0 步超過 60 字；`test_every_explanation_is_short` |
| 6 | VD 頁面、debugger.js、style.css §16 | ☑ | `scripts/debugger_pages.py`、`templates/assets/debugger.js` |
| 7 | KG 頁面三種檢視、graph.js、style.css §17 | ☑ | `scripts/knowledge_graph.py`、`templates/assets/graph.js` |
| 8 | 測試更新：VD-01～14、KG-01～17、UX-01～12、單元測試 16 項 | ☑ | `feature-browser-latest.md` 43/43；unittest 197 |
| 9 | 測試發現的問題修正：手機控制列被推出畫面、圖譜名稱無法點擊、縮放後字級 | ☑ | phase5.5r-report.md §2 #3；phase5.7r-report.md §2 #6、#8 |
| 10 | 改版後截圖、操作影片（本機） | ☑ | `reports/evidence/phase5.5r/after/`、`phase5.5/vd-operation-*.webm`、`phase5.7/kg-operation-*.webm` |
| 11 | 全部回歸：unittest、validate、site 25、feature 43、dotnet 34 | ☑ | phase5.5r-report.md §5 |
| 12 | 文件：報告、decisions（P55R、P57R）、AGENTS.md §9、規格 §8、roadmap、log | ☑ | 本次提交 |
| 13 | 提交並推送 develop；停止，等待第二次人工驗收 | ☑ | `2dcd269`（develop）；main 與 GitHub Pages 未變更 |
