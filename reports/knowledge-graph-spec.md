# Knowledge Graph 規格（Phase 5.7）

> 2026-12-14。ARCHITECT V2.0 Interactive Learning Foundation 的第二項功能。靜態網站功能：不呼叫 Azure API、不連資料庫。

## 1. 目的

用一張圖回答三個問題：

1. 這篇要先學什麼？
2. 學完可以接著讀什麼？
3. 哪些頁面彼此相關？

圖譜只是導覽工具。每個節點都連回文章，文章本身仍是內容的唯一來源。

## 2. 技術選型

| 方案 | 授權 | 優點 | 缺點 | 結論 |
|---|---|---|---|---|
| **SVG + Vanilla JS（採用）** | 自撰 | 沒有任何依賴；SVG 元素可以取得焦點、帶 `aria-label`，鍵盤操作與螢幕閱讀器支援由我們掌控；樣式直接使用 Design System 的 CSS 變數，深淺色免費支援；版面在建置時以 Python 算好，瀏覽器不需要物理模擬 | 拖曳、縮放、篩選、鍵盤要自己寫（約 400 行）；數千個節點以上會比 Canvas 慢 | 本站目前 43 個節點，600 個節點的合成資料也能在 1.5 秒內繪製（KG-09） |
| D3.js（d3-force、d3-zoom） | ISC | 成熟的力導向與縮放；社群範例多 | 需要固定版本並把檔案放進倉庫（不能用未固定的 CDN）；大部分功能（力導向）我們改在建置時計算，用不到；可及性仍需自己處理 | 對 43 個節點而言是不必要的依賴 |
| Cytoscape.js | MIT | 圖論功能完整、內建版面與互動 | 以 Canvas 繪製，節點不是 DOM 元素，鍵盤焦點與螢幕閱讀器需另做替代；檔案較大；樣式系統與網站 CSS 分離，深淺色要重寫一份 | 可及性需求與「少依賴」原則都不利 |

決定：採用 **SVG + Vanilla JS**，見 decisions.md P57-D1。沒有第三方套件，所以沒有授權、版本與 CDN 問題；測試 `GraphJsSafetyTests` 確認 assets 中沒有 d3／cytoscape 等檔案。

## 3. 資料來源（單一來源）

`assets/graph.json` 是建置產物，由 `scripts/knowledge_graph.py`（`build.py` 呼叫）從以下資料推導。沒有另外維護的節點清單。

| 圖中的內容 | 來源 |
|---|---|
| 章節（Chapter） | `wiki/chapters.yaml`：id、label、title、title_note |
| 冊（Volume） | `wiki/chapters.yaml` 的 volumes：名稱、簡介、顏色、包含的 track |
| 課程單元（Lesson） | 各章 curriculum 的 lessons，且文章在本次建置收錄 |
| 概念頁（Concept） | 文章 front matter `kind: concept`，依所在目錄（track）歸入冊 |
| 先修（prerequisite） | curriculum 的 prerequisites 與文章 front matter 的 prerequisites |
| 相關（related） | 文章 front matter 的 related；雙向相關合併為一條並標 `mutual` |
| 屬於（belongs-to） | 單元／概念 → 冊 → 章節 |
| 內文連結（backlink） | 正文中的站內連結（`wikilib.compute_backlinks`，即 `wiki/_backlinks.json`） |

收錄規則：

- 只收錄本次建置收錄的文章。正式站只收已發布文章，草稿預覽站收全部。
- 只收錄可見章節。正式站只收 `status: published` 的章節。
- 未收錄的文章不產生節點，也不出現在任何關聯的兩端。

這比 Phase 4 的 graph.json（schema v1）嚴格。v1 會保留未發布單元的節點，只是不附連結。

## 4. graph.json（schema v2）

```json
{
  "schema_version": 2,
  "node_types": ["chapter", "volume", "lesson", "concept"],
  "edge_types": ["prerequisite", "related", "belongs-to", "backlink"],
  "chapters": [{"id": "CH08", "label": "Chapter 08", "title": "物件導向與 MVC 架構", "title_note": "暫定的教學分類名稱，…"}],
  "nodes": [{"id": "O03", "type": "lesson", "title": "封裝與抽象", "label": "O03", "summary": "…",
             "chapter": "CH08", "volume": "vol-01", "color": "oop", "url": "lessons/O03.html",
             "x": -812.4, "y": 120.6, "tx": 0.0, "ty": 85.2}],
  "edges": [{"from": "O02", "to": "O03", "type": "prerequisite"},
            {"from": "CH99-O01", "to": "K-model-binding", "type": "related", "cross_chapter": true}]
}
```

- `x`／`y` 是橫式版面，`tx`／`ty` 是直式版面（手機）。兩者都由建置時確定性的力導向配置算出：固定初始位置、不使用亂數，重建結果完全相同。
- 先修的方向是由先修指向後續（`from` 要先學）。
- `cross_chapter`：兩端屬於不同章節（belongs-to 除外）。

## 5. 頁面與互動（graph.html）

- **入口**：
  - 「互動實驗」頁的「知識圖譜」區段。
  - 「知識庫」頁底部的「知識圖譜」。
  - 主導覽標示在「互動實驗」。首頁不放完整的圖譜介面。
- **預設**：只顯示章節與冊的名稱。單元與概念的名稱在放大、懸停、取得焦點、選取或符合搜尋時才出現。關聯線以低對比顯示，「內文連結」預設關閉。
- **形狀區分類型**，不只依顏色：

  | 類型 | 形狀 |
  |---|---|
  | 章節 | 深色長方形 |
  | 冊 | 方形加書背色條 |
  | 課程單元 | 實心圓 |
  | 概念頁 | 菱形 |

- **線型區分關係**：

  | 關係 | 線型 |
  |---|---|
  | 先修 | 實線箭頭 |
  | 相關 | 虛線 |
  | 內文連結 | 點線 |
  | 屬於 | 細線 |

- **選取**：標亮一階鄰居與相連的關聯，其餘淡化。右側（手機在下方）顯示類型、標題、摘要、「前往文章」，以及以下分組關聯：屬於、建議先學、學完可接著學、相關、內文提到、被這些頁面提到、包含。每個關聯都是按鈕，可以跳到該節點。
- **搜尋**：比對標題、單元編號與摘要。列出前 8 筆，Enter 選取第一筆。
- **篩選**：節點類型、關聯類型、章節（依 chapters.yaml 自動產生）。
- **操作**：
  - 拖曳空白處平移；滾輪或雙指縮放；拖曳節點調整位置。
  - 「−／＋／重設」按鈕，「重設」會還原視角與節點位置。
  - 節點圖形與文字以螢幕像素為單位，縮放只改變節點之間的距離，所以文字不會縮到看不清楚。
- **鍵盤**：
  - Tab 進入圖譜（roving tabindex，一次只有一個節點在 Tab 順序中）。
  - 方向鍵移到該方向最近的節點；Enter／空白鍵選取；已選取時再按 Enter 開啟文章。
  - Esc 取消選取；`+`、`-`、`0` 縮放與重設。
- **非圖形替代介面**：頁面下方的「關聯清單（文字版）」由伺服端產生，依章節與冊列出每個節點與它的關聯。沒有 JavaScript 時，互動圖隱藏，清單照常可讀。
- **手機**：直式畫面改用直式版面（冊由上而下），以寬度為準、從上方開始，往下拖曳瀏覽。詳細資訊在圖下方。控制項 ≥ 44px，節點有 44px 的透明點擊範圍。

## 6. 驗證

- **validate**：
  - 正式站 graph.json 的課程單元與概念頁節點必須都是已發布文章，否則回報 `SITE_UNPUBLISHED_LEAK`。
  - 每條關聯的兩端都必須是圖中的節點，否則回報 `SITE_GRAPH_DANGLING`。
- **單元測試**：`tests/test_phase57_graph.py`，18 項。
- **瀏覽器測試**：`scripts/graph_browser_test.py`，KG-01～KG-15，由 `feature_browser_test.py --only kg` 執行。

## 7. 新增章節時

不需要修改圖譜程式。新章節依 `reports/chapter-authoring-guide.md` 加入 chapters.yaml 與 curriculum 後：

- 會自動多一個章節節點與一列冊。
- 章節篩選會多一個選項。
- 指向其他章節的先修或相關會標為 `cross_chapter`。

這已經用虛構的 CH99（tests/fixtures/chapter2）驗證。
