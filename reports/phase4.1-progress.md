# Phase 4.1 進度紀錄（可恢復工作的依據）

> Phase 4.1：UI/UX 視覺重構（Design System V2）。指令摘要見 `reports/phase4.1-instruction.md`。
> 每完成一輪即更新本檔。未完成的項目不得標為完成。日期採 Asia/Taipei。

## 目前狀態

- 目前執行：無。Phase 4.1 全部完成，已停止，等待使用者檢視網站畫面（不得進入 Phase 5、不得發布文章、不得執行 git 或部署）。
- 開始與完成日期：2026-12-10

## 輪次

| 輪 | 內容 | 狀態 |
|---|---|---|
| 0 | 盤點現況、修改前截圖（reports/evidence/phase4.1/before/，19 張） | 完成 |
| 1 | 首頁與學習路線重構（含 V2 tokens 與全站基底） | 完成 |
| 2 | 文章與程式碼閱讀體驗 | 完成 |
| 3 | 知識庫、搜尋、來源、Lab 一致性 | 完成 |
| 4 | 深淺色、手機、平板、可及性 | 完成 |
| 5 | 全部測試、design-system.md V2、decisions、phase4.1-report.md | 完成 |

## 第 0 輪：盤點與修改前截圖

- 新增 scripts/site_screenshots.py：固定 8 張比較截圖（01～08），加 `--extra` 另拍 11 張補充畫面。
- 執行 `build.py --mode preview`（43 頁）與 `site_screenshots.py before --extra` → 19 張。
- 從截圖觀察到的問題：
  - 首頁：17 張課程卡片每張都有「已審查、待發布」徽章；四欄固定格線造成孤立卡片（O05、D01、C01 單獨一列）；八個區塊權重相同；Hero 有工程格線但缺少視覺焦點。
  - 學習路線：先修圖寬 2,274px，在 1440 寬只看得到 M01 以前，後面的泳道看起來是空的；表格的狀態欄重複「已審查、待發布」。
  - 文章：學習目標整段包在藍色框；程式碼驗證提示是大面積綠框；標題旁有徽章與 4 個 chip；側欄概念頁 ID 太顯眼。
  - 程式碼：關鍵字粗體加上多種飽和色，畫面雜；狀態長說明擠在標頭。

## 第 1 輪：首頁與學習路線

- style.css 全面改寫為 V2（tokens、基底、按鈕、標題列、footer、首頁、學習路線、文章、程式碼、搜尋、知識庫、Lab、響應式），保留 app.js 與測試依賴的所有 class。
- page.html：新品牌標誌（M／V／C 三點）、footer 改版、副標改為「從物件思維，到軟體架構。」。
- build.py：
  - 新增 `JOURNEY`、`journey_stages()`、`id_ranges()`
  - 首頁改為 Hero（全寬主標＋MVC 請求流程 SVG）、Learning Journey 五階段、Interactive Learning（Model Binding SVG＋8 個實驗索引）、Knowledge Base（流程、原則、大數字）
  - 學習路線改為閱讀順序（縱向）＋分欄分層先修圖＋表格
  - 預覽提示加入篇數與狀態統計
- 截圖 round1/ 檢視後修正：
  - 深色主題沒有生效：`:root` 與 `[data-theme=dark]` 的權重相同，淺色區塊在後面 → 改為 `:root[data-theme="dark"]`
  - Hero 主標改為跨全寬
  - 先修圖節點標題依字寬截斷（`_fit`）
  - 表格狀態欄不換行
  - Hero 版本列不在項目中間斷行

## 第 2 輪：文章與程式碼

- 文章標頭：
  - 眉標（ID・分類・類型）＋純標題
  - 中繼資料列（適用版本、更新、程式碼驗證數、審核狀態）
  - 驗證提示改為左側細線的單段說明
- 章節：H2 上方加兩位數編號與細線；學習目標、重點整理不再包框；解答按鈕改為膠囊形。
- 程式碼：
  - 語法色降為四個色相加 Razor，關鍵字不再粗體
  - 標頭加入檔名
  - 完整狀態說明移到區塊下方 figcaption
  - 行號以細線分隔
- 截圖 round2/ 檢視後：縮小章節之間的距離。

## 第 3 輪：知識庫、搜尋、來源、Lab

- 知識庫：每個分類為 4／8 不對稱區段，文章改為列式（左 ID 與類型、右標題、摘要、關聯），不用卡片；知識關聯圖入口改為同樣的區段樣式。
- Lab：「界線」兩欄改為上方分類色細線；實驗清單改為編號列（兩欄，8 項不會出現孤立項）。
- 搜尋與來源頁沿用 V2 表格、輸入框與結果列樣式。
- 截圖 round3/ 檢視後：修正知識庫分類標題圓點的垂直對齊。

## 第 4 輪：深淺色、手機、平板、可及性

- 截圖 round4/ 檢視後：
  - 手機預覽提示改為單段文字（原本占三行）
  - 首頁兩張圖解在 639px 以下保持 30rem 最小寬度，於可聚焦的捲動區內水平捲動，並顯示「圖解可左右滑動」提示
  - Hero 版本列改為 flex-wrap，修正手機溢出
- 網站測試 ST-17 發現：程式碼狀態符號被縮成圓點後，文字色與背景色相同（1:1）→ 改回顯示符號（✔ § ✎ ⚠），同時保留非顏色的狀態線索。

## 修改檔案

- 改寫：templates/assets/style.css
- 修改：
  - templates/page.html
  - scripts/build.py：首頁、學習路線、知識庫、Lab、文章標頭、程式碼區塊、預覽提示
- 新增：
  - scripts/site_screenshots.py
  - scripts/site_compare.py
  - reports/phase4.1-instruction.md、reports/phase4.1-progress.md、reports/phase4.1-report.md
- 測試：
  - tests/test_build.py：「未發布單元顯示尚未發布且無連結」改在 learn.html 檢查，首頁仍檢查無連結
  - scripts/site_browser_test.py：ST-03 的首頁主標文字、ST-18 的轉場元素 selector
- 文件：
  - reports/design-system.md：Part A V2、Part B V1
  - decisions.md：P4.1-D1～D13
  - README.md、wiki/log.md
- 證據：reports/evidence/phase4.1/{before, round1～round4, after, compare}/、reports/evidence/site-browser-latest.*、reports/evidence/screenshots/site-*.png（重新產生）
- 未修改：wiki/ 文章內容、templates/assets/app.js、scripts/highlight.py、scripts/searchindex.py、scripts/validate.py、examples/

## 已執行的指令與結果（最終）

- `build.py --mode preview`：43 頁、37 篇、搜尋索引 37 篇
- `build.py`（production）：6 頁、0 篇、搜尋索引 0 篇
- `python -m unittest discover -s tests -t tests`：120 項 OK
- `validate.py --site build/preview` 與 `validate.py`：PASS（errors 0、warnings 0）
- `site_browser_test.py`：PASS 22/22（4 種視窗、/architect/ 子路徑、正式站隔離）
- `site_screenshots.py after --extra`：19 張；`site_compare.py`：8 張前後並排

## 未解決問題

- 視覺設計是否通過，需要使用者檢視；自動測試通過不代表設計已符合期待。
- 複製按鈕 36px（與 V1 相同）；未以螢幕閱讀器實測；只測 Chromium。
- 首頁圖解在手機上需要水平捲動才能看完整張圖。
- 系統字型因平台而異（截圖為 Windows 的 Segoe UI Variable 與微軟正黑體）。

## 下一步

1. 等待使用者檢視網站畫面與 reports/phase4.1-report.md。
2. 不進入 Phase 5、不發布文章、不執行 git 或部署。

## 恢復工作的方法

1. 讀本檔與 reports/phase4.1-instruction.md。
2. 執行 `.venv\Scripts\python scripts\build.py --mode preview` 與 `.venv\Scripts\python scripts\site_screenshots.py <標籤> --extra`，檢視截圖。
3. 測試：
   - `.venv\Scripts\python -m unittest discover -s tests -t tests`
   - `scripts\validate.py --site build/preview`
   - `scripts\site_browser_test.py`
