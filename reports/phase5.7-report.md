# Phase 5.7 報告：Knowledge Graph

> 2026-12-14。ARCHITECT V2.0 Interactive Learning Foundation 的第二項功能。
> 規格見 [knowledge-graph-spec.md](knowledge-graph-spec.md)，Phase 5.5（Visual Debugger）見 [phase5.5-report.md](phase5.5-report.md)。
> **本階段到此停止，等待使用者人工驗收。** 只推送 develop：未合併 main、未更新 GitHub Pages、未開始下一個功能階段。

## 1. 狀態分類

| 項目 | 狀態 |
|---|---|
| 圖譜資料、頁面、互動、文字版清單、入口、驗證規則 | **已完成並在本機驗證** |
| 多章節 | **已驗證**：以虛構 CH99 fixture 在暫存複本中驗證，正式倉庫沒有 CH99 |
| 部署 | **未部署**：只推送 develop；公開網站（main，`924a613`）仍為 V1.0 Beta |
| Azure | 知識圖譜不呼叫任何 API（KG-12）；另做唯讀審查，**沒有任何變更**（§8） |
| 會員登入 | **未實作**：只列出架構審查範圍（auth-review-scope.md） |

## 2. 實際功能

- **頁面**：`graph.html`。入口在「互動實驗」頁與「知識庫」頁；主導覽標示在「互動實驗」；首頁沒有加入圖譜介面。
- **節點**：章節 1、冊 5、課程單元 17、概念頁 20，共 43 個。等於正式站的 37 篇已發布文章，加上章節與冊。
- **關聯**：共 414 條，四種類型如下。

  | 類型 | 數量 | 備註 |
  |---|---|---|
  | 先修 | 36 | |
  | 相關 | 110 | 其中 51 條雙向 |
  | 屬於 | 42 | |
  | 內文連結 | 226 | 預設關閉 |

- **操作**：
  - 拖曳節點、平移、滾輪與雙指縮放、−／＋／重設。
  - 搜尋標題、單元編號與摘要。
  - 依節點類型、關聯類型、章節篩選。
  - 選取節點後標亮一階鄰居並顯示摘要、分組關聯與「前往文章」。
  - 鍵盤：Tab 進入、方向鍵移動、Enter 選取或開啟、Esc 取消、`+`／`-`／`0`。
- **替代介面**：伺服端產生的「關聯清單（文字版）」。沒有 JavaScript 時互動圖隱藏，清單照常可讀。
- **預設資訊量**：
  - 只顯示章節與冊的名稱，關聯線低對比。
  - 單元與概念的名稱在放大、懸停、取得焦點、選取或符合搜尋時才出現。
  - 節點圖形與文字以螢幕像素為單位，縮放不會讓文字變小。
- **手機**：
  - 使用建置時另外算好的直式版面，從上方開始往下瀏覽。
  - 詳細資訊在圖下方。
  - 控制項 ≥ 44px，節點有 44px 點擊範圍。
- **Chapter 08 暫定名稱（IL-D5）**：
  - 圖譜的章節節點與文字版清單顯示「物件導向與 MVC 架構」，並附註「暫定的教學分類名稱，不是課堂教材的正式章名」。
  - 只有一章時，首頁與學習路線不顯示章名，輸出不變；兩章以上時章名與附註一起顯示。

## 3. 技術選型

採用 SVG + Vanilla JS，沒有第三方套件。D3.js（ISC）與 Cytoscape.js（MIT）的比較見規格 §2：

- 43 個節點不需要函式庫。
- SVG 節點可以取得鍵盤焦點並帶 `aria-label`。
- 不需要處理固定版本與 CDN。

版面在建置時以確定性的力導向配置計算（Python，無亂數），重建結果完全相同。

## 4. 資料 Schema

`assets/graph.json` schema v2，欄位與來源見規格 §3、§4。重點：

- 不另外維護節點清單，全部由 chapters.yaml、curriculum、front matter、backlinks 推導。
- 只收錄本次建置收錄的文章與可見章節，未收錄的文章不產生節點也不出現在關聯中。這比 v1 嚴格：v1 會保留未發布單元的節點。
- 跨章節的關聯標 `cross_chapter`。

## 5. 測試結果（本機，2026-12-14 最終回歸）

| 測試 | 結果 |
|---|---|
| Python unittest（全部） | **181 OK**：原 139、Phase 5.5 新增 23、Phase 5.7 新增 19 |
| `validate.py --site build/preview` | **PASS**（errors 0、warnings 0） |
| 既有瀏覽器測試 `site_browser_test.py` | **25／25 PASS**，含截圖項目 ST-20、ST-22，涵蓋首頁、書本 ST-24／25、搜尋、37 篇文章、手機、字級 ST-23 |
| Visual Debugger VD-01～14 | **14／14 PASS** |
| Knowledge Graph KG-01～15 | **15／15 PASS**（`reports/evidence/feature-browser-latest.md`）。第一次最終回歸時 KG-05 失敗：版面拉高後，測試選用的節點在縮放、平移後位於可見範圍外。修正為先重設視角、再選可見節點，重跑 29／29 PASS |
| 600 節點效能（KG-09，合成資料只在測試中） | 636 個節點、1,680 條關聯：初次繪製 51 ms，載入至可操作 366 ms，每次滾輪縮放 54 ms，搜尋 22 ms |
| Backend `dotnet test` | **34／34 通過**（後端未修改） |
| GitHub Actions | Backend CI 手動執行於 develop：success（§12） |

KG 測試涵蓋以下項目：

- 節點數等於公開 Wiki、未發布內容不外洩、篩選與線型、搜尋、選取與一階鄰居、文章導覽。
- 拖曳、平移、縮放與重設，以及鍵盤操作。
- 文字版清單與無 JavaScript 的情況。
- 預設資訊量。
- 字級與對比：桌面／手機 × 淺色／深色 × 預設／選取，最小 12px、對比不足 0 處。
- 手機觸控、reduced-motion、不呼叫外部 API、入口，以及多章節。

## 6. 多章節驗證（虛構 CH99，tests/fixtures/chapter2）

在暫存複本加入 CH99（published），其中 CH99-O01 為 published，CH99-O02 為 draft。

| 檢查 | 結果 |
|---|---|
| 章節節點與章節篩選 | CH08、CH99 兩個；只勾選 CH99 時只剩 CH99 的節點 |
| 跨章節先修 | O01 → CH99-O01（prerequisite，`cross_chapter`） |
| 跨章節相關 | CH99-O01 ↔ K-model-binding（related，`cross_chapter`） |
| draft 單元 | CH99-O02 不在正式站的 graph.json、圖譜與文字版清單；草稿預覽站中存在 |
| draft 章節 | 整個 CH99 為 draft 時，正式站 graph.json 沒有任何 CH99、測試冊、測試單元 |
| 版面 | 每章一列，不重疊 |

單元測試：`MultiChapterGraphTests`（6 項）。瀏覽器測試：KG-15。

## 7. 截圖與影片（本機，不提交）

`reports/evidence/phase5.7/`（依 R1-D4 不進 Git）：

| 檔案 | 內容 |
|---|---|
| `kg-desktop-light.png`、`kg-desktop-dark.png` | 桌面預設狀態 |
| `kg-desktop-light-selected.png`（M04）、`kg-desktop-dark-selected.png`（Model Binding） | 選取節點後 |
| `kg-mobile-light.png`、`kg-mobile-dark-selected.png`（O03） | 手機 390×844 |
| `kg-operation-desktop.webm`、`kg-operation-mobile.webm` | 搜尋、選取、放大、拖曳、鍵盤、重設 |

Phase 5.5 的截圖與影片在 `reports/evidence/phase5.5/`；既有網站的截圖在 `reports/evidence/screenshots/`。

## 8. Azure 安全設定審查（唯讀，沒有任何變更）

- **防火牆（IL-D3，azure-firewall-review.md §7）**：
  - 2026-12-14 重新查詢：outbound 13 個，都有規則；possible 31 個，其中 18 個沒有規則；沒有多餘的規則。與上次相同。
  - 選項 A 的指令範本與復原方式已寫好。
  - **`AllowAllWindowsAzureIps` 仍保留，等你明確核准才執行。**
- **自動暫停（IL-D4，§8）**：
  - 資源欄位：`autoPauseDelay` 是 60。
  - Microsoft Learn 免費方案頁（2026-11-18 更新）：延遲固定 15 分鐘、不能變更。60 是一般 Serverless 的預設值。
  - **不提出變更**。成本估算仍以 60 分鐘保守計算。
  - 查詢時資料庫為 Paused，沒有喚醒資料庫。
- **Schema（IL-D2）**：沒有套用到正式 Azure SQL。沒有 db_owner、沒有新資源、沒有方案變更。

## 9. 變更的檔案

- **新增**：
  - `scripts/knowledge_graph.py`、`templates/assets/graph.js`
  - `scripts/graph_browser_test.py`、`tests/test_phase57_graph.py`
  - `reports/knowledge-graph-spec.md`、`reports/auth-review-scope.md`
  - `reports/phase5.7-progress.md`、本報告
- **修改**：
  - `scripts/build.py`：graph.html、graph.json v2、入口、`chapter_note`
  - `scripts/validate.py`：`SITE_GRAPH_DANGLING`、擴大的 `SITE_UNPUBLISHED_LEAK`
  - `templates/assets/style.css`：§17、`.chapter-note`
  - `wiki/chapters.yaml`：CH08 title、title_note
  - `tests/test_phase4_site.py`、`tests/test_phase5_chapters.py`
  - `reports/azure-firewall-review.md`：§7、§8
  - `reports/v2-roadmap.md`
  - `AGENTS.md`、`README.md`、`decisions.md`（IL-D1～D5、P55-D1～D7、P57-D1～D8）、`wiki/log.md`
- **建置產物**：`docs/` 在 develop 重建（新增 graph.html、assets/graph.js；graph.json 改為 v2；lab.html、explore.html 入口）。

## 10. 已知限制

- **連線少的節點會被推到外圍**，選取中央密集區的節點時，部分鄰居名稱可能互相重疊。可以放大、或改用右側的分組關聯與文字版清單。
- **滾輪在圖上會縮放**，不會捲動頁面。要捲動頁面時，把游標移到圖外。
- **「相關」關聯直接來自文章的 related 欄位**，有些概念頁的相關較多（例如 Controller 深入有 13 條），選取時線條較密。這反映 Wiki 資料，沒有在圖譜中刪減。
- **只在 Chromium 測試**，Firefox 與 WebKit 未安裝、未驗證。只用 Playwright 測試鍵盤操作，沒有實際螢幕閱讀器測試。
- **章節數很多時（例如 10 章以上）**，橫式版面會變得很高。屆時可改為預設只顯示目前章節。

## 11. 下一步（需你決定）

1. 人工驗收 Phase 5.5 與 5.7（develop）。核准後再決定是否合併 main 並更新 GitHub Pages。
2. 防火牆選項 A 的實際變更（需明確核准）。
3. 會員登入架構審查（auth-review-scope.md），以及下一個功能階段的選擇。

## 12. 提交與 CI

- develop：`0501b59`，已推送。Phase 5.5 為 `0e9b838`。
- **Backend CI**：這次的提交沒有修改 backend/ 或 database/，依 workflow 的 paths 設定不會自動觸發。為確認目前的 develop 仍然通過，手動執行（workflow_dispatch）run 49235468032：**success**，38 秒。這個 workflow 只做建置與測試，不部署、沒有 secrets。
- main 仍為 `924a613`（V1.0 Beta）；GitHub Pages 未更新。
