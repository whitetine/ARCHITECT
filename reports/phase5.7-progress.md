# Phase 5.7 進度：Knowledge Graph

> 每完成一個主要工作就更新本檔。狀態：☐ 未開始／◐ 進行中／☑ 完成。
> 開始條件：Phase 5.5 Visual Debugger 已驗證並推送 develop（`0e9b838`）。完成後停止，等待使用者人工驗收。

| # | 工作 | 狀態 | 證據 |
|---|---|---|---|
| 0 | Chapter 08 暫定名稱（IL-D5） | ☑ | `wiki/chapters.yaml` title、title_note；`chapter_note()`（多章節時的首頁與學習路線）；測試 `test_provisional_chapter_title_is_annotated_when_shown` |
| 1 | 技術選型：SVG + Vanilla JS／D3.js／Cytoscape.js 比較 | ☑ | `knowledge-graph-spec.md` §2；decisions P57-D1 |
| 2 | 圖譜資料（schema v2）：由 chapters.yaml、curriculum、front matter、backlinks 推導；建置時確定性版面（橫式與直式） | ☑ | `scripts/knowledge_graph.py`；`build.py` 的 `build_graph` |
| 3 | 頁面 graph.html、文字版關聯清單、入口（互動實驗、知識庫） | ☑ | `knowledge_graph.page_body`、`list_html`；explore.html 原「規劃中」改為入口 |
| 4 | 前端 graph.js：拖曳、平移、縮放、搜尋、篩選、選取、一階鄰居、鍵盤 | ☑ | `templates/assets/graph.js` |
| 5 | 樣式 §17（深淺色、手機、44px、reduced-motion） | ☑ | `templates/assets/style.css` §17 |
| 6 | validate：未發布節點與懸空關聯 | ☑ | `SITE_UNPUBLISHED_LEAK`（擴大）、`SITE_GRAPH_DANGLING`（新增） |
| 7 | 單元測試 | ☑ | `tests/test_phase57_graph.py` 19 項；`test_phase4_site` 改為更嚴格的檢查 |
| 8 | 瀏覽器測試 KG-01～KG-15（含 CH99 多章節、600 節點效能） | ☑ | `scripts/graph_browser_test.py`；`feature-browser-latest.md` |
| 9 | 截圖與操作影片（本機） | ☑ | `reports/evidence/phase5.7/`（不提交，R1-D4） |
| 10 | Azure 唯讀檢查：防火牆（IL-D3）、自動暫停（IL-D4） | ☑ | `azure-firewall-review.md` §7、§8；沒有任何變更 |
| 11 | 會員登入審查範圍（IL-D1，不實作） | ☑ | `auth-review-scope.md` |
| 12 | 文件：AGENTS.md、README、decisions、log、roadmap、規格、報告 | ☑ | 見 phase5.7-report.md §9 |
| 13 | 最終回歸：unittest、validate、site_browser_test（含截圖）、feature_browser_test、dotnet test | ☑ | phase5.7-report.md §5 |
| 14 | 提交並推送 develop；確認 GitHub Actions | ☑ | 見 phase5.7-report.md §12 |
