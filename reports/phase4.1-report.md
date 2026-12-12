# Phase 4.1 報告：網站 UI/UX 視覺重構（Design System V2）

> 日期：2026-12-10（Asia/Taipei）。範圍：只改網站外觀、版面與呈現方式；Wiki 文章內容、發布狀態、搜尋、主題、左側導覽、手機功能、測試標準與技術驗證紀錄全部保留。
> 進度紀錄：`reports/phase4.1-progress.md`；設計規格：`reports/design-system.md`（Part A 為 V2，Part B 為 V1）；決策：`decisions.md` P4.1-D1～D13。

## 1. 原本的設計問題

使用者的人工驗收中有 5 項 FAIL：首頁、設計感、文字、程式碼高亮、學習路線。對照修改前截圖（`reports/evidence/phase4.1/before/`）找到的原因如下。

| 驗收項目 | 修改前的具體問題 |
|---|---|
| 首頁視覺風格 | 8 個區塊的視覺權重相同；首頁直接展開 17 張單元卡片，每張都有「已審查、待發布」徽章；四欄固定格線讓 O05、D01、C01 各自孤立成一列；工程格線背景沒有承載資訊 |
| 專業技術文件的設計感 | 幾乎每段內容都放在有框的卡片裡；徽章、chip、色塊太多；品牌主標只有「ARCHITECT」一個字，缺少視覺焦點 |
| 文章文字大小與間距 | 學習目標與重點整理整段包在色塊中；標題旁有狀態徽章加 4 個 chip；程式碼驗證提示是大面積色塊，搶走正文的注意力 |
| 程式碼高亮 | 9 種飽和色加上粗體關鍵字，畫面很雜；狀態長說明擠在標頭 |
| 學習路線的呈現方式 | 泳道圖寬 2,274px，在 1440 寬的畫面只看得到 M01 以前，後面的分類看起來是空的；路線卡片沿用固定四欄 |

## 2. 修改策略

1. **以字體、間距、對齊建立層級。** 移除格線背景與大部分卡片，改用 1px 細線分隔區塊；用大型編號（01–05）和 4／8 不對稱分欄組織版面。
2. **每個區塊只有一個焦點。** 首頁縮成 4 個區塊，每個區塊是「大標題＋一段說明＋一個主要內容」。
3. **狀態只說一次。** 預覽站在頂部用一句話說明審核狀態（含篇數）。文章頁保留本頁的審核狀態與程式碼驗證數，學習路線表格保留「狀態」欄。正式站不顯示預覽提示。
4. **圖解要有教學意義且正確。** 首頁新增兩張自撰 SVG：MVC 請求流程，以及 Model Binding 的名稱對應。兩張都依 examples/mvc5 的 `GuestbooksController`（`[HttpPost] [ValidateAntiForgeryToken] Edit(int id, GuestbookFormViewModel input)`）與 `RouteConfig`（`{controller}/{action}/{id}`）核對，並標示為靜態示意圖。
5. **分四輪迭代。** 每輪都用 Playwright 實際截圖並逐張檢視，發現問題後修正再拍（見 §5）。

## 3. 新版設計系統（摘要，完整規格見 design-system.md Part A）

- **色彩：**
  - 深色主題以 Obsidian #0C1018 為底，文字 #EDF1F7，次要文字 #A0AEC0（對底色 8.44:1），強調色 Periwinkle #A9BCFA。
  - MVC 語意色：Model #88B5EE、View #84D6C0、Controller #BAAAFA。
  - 淺色主題另行設計：暖白紙面 #F7F7F5、墨色 #0E1320，語意色降低明度（Model #1F5FAE、View #0D7360、Controller #5E43C9），對底色 5.38～7.13:1。不是深色主題的反轉。
- **字級：**
  - 文章正文 17px（手機 16px）、中文行高 1.85、正文寬 42rem（約 38–40 個中文字）。
  - H1 32–42px、H2 24–28px、程式碼 14.5px（手機 13px）、首頁主標 40–104px。
  - 全部以 `clamp()` 依視窗縮放。
- **程式碼：**
  - 語法色降為四個色相：關鍵字紫、型別藍、字串綠、數字與屬性琥珀；Razor `@` 另用粉紅。關鍵字不再粗體。
  - 標頭顯示語言、檔名、狀態（符號＋文字）與複製；完整驗證說明與範例路徑移到區塊下方。
  - 行號保留，以細線分隔。
- **元件：** 膠囊形按鈕、文字連結附箭頭、編號章節、列式知識庫、大數字統計、圖解面板（唯一保留面板底色的區塊）。

## 4. 修改前後對照

### 4.1 首頁

- **Hero：** 修改前是「ARCHITECT」加工程格線背景。修改後是全寬主標 *From Objects to Architecture.*、中文副標「從物件思維，到軟體架構。」、教學價值說明，以及 MVC 請求流程圖。
  - 主要 CTA「開始學習」連到第一篇文章；正式站沒有文章時連到學習路線。
  - 次要 CTA 為「探索知識庫」與「互動實驗（規劃中）」，都連到實際存在的頁面。
- **Learning Journey：** 五個階段（01 Object-Oriented Programming、02 Web Foundations、03 MVC Architecture、04 Data Access、05 Architecture Comparison & Practice）。
  - 每個階段只顯示大型編號、中英標題、一句說明、單元數、ID 範圍與「查看單元」。
  - 不再展開 17 張卡片。
- **Interactive Learning：** 說明互動實驗要解決的問題（看不見的過程），搭配 Model Binding 靜態示意圖與 8 個實驗的索引。
  - 每項都標示「規劃中」與批次，沒有假按鈕。
  - 實驗清單連到 lab.html 的規格。
- **Knowledge Base：** 包含三部分：
  - 從原始資料到網站的五步流程
  - 四個原則：概念頁、跨頁關聯、來源驗證、程式碼驗證
  - 四個由資料計算的大數字：Wiki 文章 37、已吸收教學來源 61、C# / Razor 區塊已驗證 56／72、實測步驟 57／57

### 4.2 學習路線

- **閱讀順序：** 五個階段由上往下排。左邊是階段編號與說明（桌面版固定在畫面上），右邊是縱向單元清單。
  - 每個單元列出 ID、標題、範圍、先修單元與先修層級。
  - 單元前的空心圓點預留給 Phase 5 的學習進度（`data-progress-slot`），目前不顯示任何進度。
- **先修關係圖：** 由 curriculum.yaml 自動計算，欄是分類，列是先修層級 L01～L12。寬度從 2,274px 降為 1,088px，1440 寬時可以完整顯示。
  - 連線在來源欄向下，到目標上方的間隙才轉向；同一目標的多條連線錯開入口。
  - 頁首明確區分「閱讀順序」與「先修依賴」，並以 D01 為例（只需 M03）。
- **表格：** 保留同內容的「單元與先修一覽」。

### 4.3 文章頁（左側章節導覽保留原結構）

- **標頭：** 眉標（M04・ASP.NET MVC 5・課程單元）→ 標題 → 導言 → 中繼資料列（適用版本、更新日期、程式碼已驗證數、審核狀態）。
- **驗證提示：** 改為左側細線的單段文字，內容不變。
- **章節：** 每個 H2 上方有細線與兩位數編號；學習目標、常見誤解、練習、重點整理在右側有英文小標，不再包框。解答改為「查看解析」膠囊按鈕，展開後左側有綠色細線。
- **引用與文章尾：** 引用 `[S02-01]` 改為小號等寬字；知識關聯、本頁來源、上下篇改為細線列表。

### 4.4 知識庫、搜尋、來源、Lab

- **知識庫：** 每個分類是 4／8 不對稱區段，文章是列而不是卡片；關鍵字與類型篩選功能不變。
- **搜尋：** 結果改為列式，關鍵字標記改用底部色帶；對話框與搜尋頁的行為不變。
- **來源頁：** 表格只保留水平細線，狀態以彩色圓點加文字表示。
- **Lab：** 實驗清單改為兩欄編號列（8 項不會出現孤立項）；統一介面規格的線框圖保留虛線框。

## 5. 實際截圖

### 5.1 前後並排比較（`reports/evidence/phase4.1/compare/`）

| # | 畫面 | 並排比較 |
|---|---|---|
| 1 | 首頁完整畫面（深色） | [01-home-full-dark.png](evidence/phase4.1/compare/01-home-full-dark.png) |
| 2 | 學習路線（深色、整頁） | [02-learn-dark.png](evidence/phase4.1/compare/02-learn-dark.png) |
| 3 | M04 教學文章 | [03-M04-article-dark.png](evidence/phase4.1/compare/03-M04-article-dark.png) |
| 4 | 程式碼區塊 | [04-code-block-dark.png](evidence/phase4.1/compare/04-code-block-dark.png) |
| 5 | 知識庫 | [05-explore-dark.png](evidence/phase4.1/compare/05-explore-dark.png) |
| 6 | 手機版首頁（390×844、整頁） | [06-mobile-home-dark.png](evidence/phase4.1/compare/06-mobile-home-dark.png) |
| 7 | 手機版文章 | [07-mobile-article-dark.png](evidence/phase4.1/compare/07-mobile-article-dark.png) |
| 8 | 淺色模式首頁（整頁） | [08-home-full-light.png](evidence/phase4.1/compare/08-home-full-light.png) |

- 單張原圖：
  - `reports/evidence/phase4.1/before/`（修改前，19 張）
  - `reports/evidence/phase4.1/after/`（修改後，19 張）
- 補充畫面（`x-*.png`）：淺色文章、淺色程式碼、平板首頁與文章、淺色知識庫、來源頁、Lab、搜尋頁、文章中段、手機學習路線。
- 每輪的檢查截圖：`round1/`～`round4/`。
- 網站測試的截圖：`reports/evidence/screenshots/site-*.png`（15 張，已用 V2 重新產生）。

### 5.2 各輪截圖發現並修正的問題

| 輪 | 從截圖發現的問題 | 修正 |
|---|---|---|
| 1 | 「深色」截圖實際顯示淺色主題：`:root` 與 `[data-theme="dark"]` 權重相同，而淺色規則寫在後面 | 深色選擇器改為 `:root[data-theme="dark"]` |
| 1 | 主標放在左欄會擠成三行，圖解太小 | 主標改為跨全寬，下方再分為 5／7 兩欄 |
| 1 | 先修圖節點標題被截成「Controlle…」 | 依中英文字寬估算截斷（`_fit`） |
| 1 | 表格「已審查、待發布」與層級欄被折成兩行 | 這兩欄不換行 |
| 2 | 章節之間空白過大（表格後的大片空白） | 縮小 H2 上方距離 |
| 3 | 知識庫分類標題的圓點對齊基線，位置偏低 | 標題改為 flex 置中 |
| 4 | 手機預覽提示占三行 | 改為單段文字 |
| 4 | 手機上兩張圖解縮到約 60%，圖中文字只剩約 8px | 保持 30rem 最小寬度，於可聚焦的捲動區內水平捲動，並顯示提示 |
| 4 | 手機 Hero 版本列被切掉（項目之間沒有換行點） | 改為 flex-wrap |

## 6. 測試結果（全部在最後一次修改之後執行）

| 測試 | 結果 |
|---|---|
| `python -m unittest discover -s tests -t tests` | 120 項 OK |
| `validate.py --site build/preview`、`validate.py` | PASS（errors 0、warnings 0） |
| `build.py --mode preview` | 43 頁、37 篇、搜尋索引 37 篇 |
| `build.py`（正式站） | 6 頁、0 篇、搜尋索引 0 篇；首頁沒有預覽提示 |
| `site_browser_test.py`（Chromium 159、Playwright 1.65.3，`/architect/` 子路徑） | PASS 22/22 |

`site_browser_test.py` 涵蓋的項目：

- 4 種視窗（1920、1440、768、390）的載入、無 console error、無水平溢出
- 長文章程式碼捲動、子路徑深層網址與重新整理、斷鏈與錨點
- 搜尋 12 個詞與邊界情況、搜尋頁、搜尋對話框的焦點
- 主題切換、手機抽屜（焦點陷阱）、程式碼複製、目錄高亮與回到頁首
- 章節樹、麵包屑、上下篇、來源頁、知識庫篩選
- 鍵盤與可見焦點、深淺色文字對比（9,840 個元素）、reduced-motion、語意結構
- 正式站隔離、截圖

**測試調整說明（不降低標準）：**

- tests/test_build.py：「未發布的 O02 顯示『尚未發布』且沒有連結」原本檢查首頁卡片。首頁不再列單元，所以改在 learn.html 檢查同樣的保證，並另外檢查首頁與 learn.html 都沒有連到 O02、已發布的 O01 有連結。
- site_browser_test.py ST-03：首頁主標文字改為檢查 "From Objects…Architecture"。
- site_browser_test.py ST-18：reduced-motion 的檢查元素改為首頁按鈕（舊的 `.lesson-card` 已不存在）。
- 過程中 ST-17 失敗一次：程式碼狀態符號被縮成圓點後，文字色與背景色相同。修正方式是改回顯示符號，不是放寬測試。

## 7. 尚未解決的問題與限制

- **設計驗收待使用者確認。** 自動測試只證明功能與可及性檢查沒有退步，不代表設計已符合期待。
- **手機上的首頁圖解要水平捲動才看得完整。** 這是為了保持可讀字級的取捨；也可以改為手機專用的直式圖，留待使用者決定。
- **字型依平台而異。** 截圖是 Windows（Segoe UI Variable、微軟正黑體、Cascadia Code）；macOS 與其他平台會使用對應的系統字型，沒有實測。
- **可及性。** 複製按鈕點擊區 36px（小於 44px，不違反 AA，列為改善項目）。未以螢幕閱讀器實測，只測了 Chromium。
- **副標文字。** 網站副標改為「從物件思維，到軟體架構。」（P4.1-D12）；AGENTS.md §1 原始規格的「從物件到架構」未修改，是否統一由使用者決定。
- **沿用 Phase 4 的限制。** 文章仍全部是 reviewed（正式站 0 篇）；EDMX、Migrations、VS2019 未實際執行；互動實驗、知識關聯圖、測驗與學習進度屬於 Phase 5。

## 8. 預覽網址

GitHub Pages 尚未部署，請在本機預覽：

```powershell
.venv\Scripts\python scripts\build.py --mode preview
.venv\Scripts\python -m http.server 8001 --directory build/preview   # 草稿預覽站：http://localhost:8001/
.venv\Scripts\python scripts\build.py
.venv\Scripts\python -m http.server 8000 --directory docs            # 正式站：http://localhost:8000/
```

建議檢視：

1. 首頁（深色與淺色，右上角切換主題）
2. `learn.html`（閱讀順序與先修關係圖）
3. `lessons/M04.html`（長文章、程式碼、練習解答）
4. `explore.html`
5. 把視窗縮窄到手機寬度

## 9. 停止點

Phase 4.1 已完成並停止。沒有進入 Phase 5，沒有發布任何文章，沒有執行 git init、commit、push 或部署。
