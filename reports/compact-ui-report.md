# Compact Editorial UI Refinement：審查與改版報告

日期：2026-12-15（Asia/Taipei）｜分支：develop｜狀態：**等待使用者人工驗收**（測試通過不等於美術驗收通過）

核心：Less decoration. Better hierarchy. Same functionality.（減少裝飾、改善資訊層級、保留全部功能。）

## 1. 範圍與結論

- 只修改 `templates/assets/style.css`（建置時複製為 `docs/assets/style.css`）。
- HTML、JavaScript、Python 建置、Wiki 資料、實驗軌跡與圖譜資料都沒有變更。重新建置後，`docs/` 內所有 HTML 與改版前逐位元相同；git diff 只有兩份 CSS 與測試證據檔。
  - 這證明沒有刪除任何內容、連結、控制項或知識關聯，也沒有新增功能。
- 未觸及 Azure、SQL Database、Backend API；未合併 main；未更新 GitHub Pages。

## 2. 參考網站分析（Playwright 實際瀏覽，1440×900）

| 網站 | 正文 | 正文寬 | 標題 | 可借鏡之處 |
|---|---|---|---|---|
| javascript.info | 16/24px | 800px | H1 32、H2 24 | H2 上下外距只有 24/12px；圓角 2px |
| Go by Example | 16px | 兩欄，說明 420px | — | 程式碼與說明並排；零圓角、零陰影 |
| Stripe Docs | 16/26px | — | H1 32、H2 24 | 圓角 4px；工具列很薄 |
| Ciechanowski | 19/30.7px | 704px | — | 圖解是主體，周圍沒有外框 |
| Quartz | 16/25.6px | 790px | 28px | 三欄：目錄、正文、圖譜＋本頁目錄＋反向連結；圖譜不加大框 |
| Red Blob Games | 20/30px | 660px | — | H2 30/30；互動圖與正文同寬 |

共同點：正文 16px 左右、寬 660–800px；標題外距 24–48px；靠字重、細線與位置分層，不靠卡片、陰影與大字。

## 3. 審查發現（問題 → 實際 CSS 原因）

| # | 問題 | 實際 CSS 原因 | 處理 |
|---|---|---|---|
| A1 | 首頁統計與 Footer 之間約 170px 空白，加上 315px 高的 Footer | 三層疊加：最後一個 `.home-section` 的 `padding-bottom: var(--section-y)`（最多 120px）、`.site-footer { margin-top: var(--section-y) }`（再 120px）、`.footer-inner` 上內距 48px | `--section-y` 改為 40–64px；Footer 上外距 32px；`.home-section:last-child` 底部 24px；Footer 內距與標語字級縮小（CE-D1） |
| A2 | 每頁 Footer 前都有約 105px 空白；手機 Footer 高 653px | 同 A1 的 `margin-top: var(--section-y)`；手機 `.footer-inner` 改為單欄，兩組連結上下堆疊 | 手機保留兩欄連結（品牌說明占整列） |
| A3 | 首頁區段之間最多 240px | `.home-section { padding: var(--section-y) 0 }` 上下各 120px | 由 token 一次修正 |
| A4 | 首頁巨大的英文標題 | `--fs-display` 最大 64px；`line-height: 0.98`、`letter-spacing: -0.05em` | 40–48px；字距與行高放鬆（CE-D4） |
| A5 | Hero 與區段標題下方的大段留白 | `.hero > .container` 上下內距最多 112px；`.hero-grid` 上外距與上內距各 64/56px；`.home-head` 下外距最多 72px；`.hero-actions` 上外距 40px | 全部縮為 24–56px |
| A6 | 統計數字像宣傳數據 | `.figures dd` 最大 52px | 改用 H1 字級（32–40px）；上方細線與間距縮小 |
| A7 | 頁首區塊過高（學習路線、知識庫、圖譜、實驗） | `.page-head` 上內距最多 88px、下內距 48px；導言 18px、行高 1.75 | 32–48px／20–32px；導言 17px |
| A8 | 學習路線與知識庫每段都很鬆，巨大的「01」 | `.stage`、`.kb-section` 上下內距最多 56px；`--fs-numeral` 最大 64px；`.unit` 上下內距 16px | 20–32px；編號 28–40px；`.unit` 12px；知識庫段標題改用 H3 |
| A9 | 膠囊形搜尋框、篩選按鈕、標籤、解答按鈕（AI 網站特徵） | `border-radius: var(--radius-pill)` 用在 7 處 | 移除 `--radius-pill`，改 3px 圓角或左側細線（CE-D5） |
| A10 | 眉標「全大寫等寬字＋大字距＋前置短線」 | `.eyebrow, .kicker { text-transform: uppercase; letter-spacing: 0.14em }` 與 `::before` 短線 | 改為一般 13px 次要文字 |
| A11 | 文章頁上下留白偏大、正文偏窄 | `.article` 上 40／下 64px；`.breadcrumb` 下 32px；`.article-meta` 上 32px；`section > h2` 上外距最多 64px；`--measure: 42rem`（672px）、正文 17px | 上 24／下 40px；H2 上外距 36–44px；正文寬 720px；正文 16px（CE-D2、D3） |
| A12 | 文章尾的關聯、來源、上下篇之間空白過大 | `.relations`、`.pager` 上外距最多 80px | 48px |
| A13 | Visual Debugger：多層外框、按鈕全是實心框 | `.vd-btn`、`.vd-stepbtn`、`.vd-scenario` 都有 `background: var(--surface)`；`.vd-phase` 是膠囊；頁首內距 40px | 按鈕改透明底，步驟按鈕框線變淡；階段標示改左側細線；頁首與網格間距縮小（CE-D7） |
| A14 | Knowledge Graph：工具列、外框與詳細面板搶走注意力 | `.kg-stage` 四邊框＋圓角；`.kg-tab`、`.kg-btn`、`.kg-filters` 實心底；`.kg-chip` 每個關聯一個框；詳細面板 20rem；畫布固定 32rem | 圖譜框改上下細線；按鈕透明底；關聯改左側細線清單；面板 18rem；畫布 30–40rem 隨視窗（CE-D7） |
| A15 | 程式碼區塊與表格偏鬆 | `.code pre` 行高 1.75、上下內距 20px；`th, td` 上下 12px | 行高 1.65、內距 16px；表格 8px |

保留、不改的地方：

- **書架上方的空間**（首頁剩下約 150px 的空白）：攤開的書需要這個高度，否則會蓋過標題文字。只縮小 16px（CE-D6）。
- **品牌色、字體、深淺色主題**：沒有改。
- **44px 觸控目標**：所有按鈕的最小高度都保留。
- **VD 視覺化中的虛線框**：這些框代表 Service 不是 MVC 的必要元素，以及「尚未寫入」等語意，所以保留。

## 4. 改版前後量測（`scripts/ui_capture.py`，預覽站）

| 頁面 | 模式 | 頁高（px） | 空白帶合計（> 96px） | Footer 高 |
|---|---|---|---|---|
| 首頁 | 桌面 | 3574 → 2791（−22%） | 1132 → 150 | 315 → 243 |
| 首頁 | 手機 | 5670 → 4746（−17%） | 0 → 0 | 653 → 389 |
| 學習路線 | 桌面 | 5886 → 4887（−17%） | 211 → 0 | 315 → 243 |
| 學習路線 | 手機 | 7478 → 6577（−13%） | 0 → 0 | 653 → 389 |
| 知識庫 | 桌面 | 6080 → 4686（−23%） | 105 → 0 | 315 → 243 |
| 知識庫 | 手機 | 8606 → 7053（−19%） | 0 → 0 | 653 → 389 |
| 課程頁 M04 | 桌面 | 19445 → 16314（−17%） | 169 → 0 | 315 → 243 |
| 課程頁 M04 | 手機 | 25103 → 23338（−8%） | 128 → 0 | 653 → 389 |
| 互動實驗 | 桌面 | 2448 → 2059（−16%） | 105 → 0 | 315 → 243 |
| Visual Debugger | 桌面 | 2249 → 1939（−14%） | 0 → 0 | 315 → 243 |
| Visual Debugger | 手機 | 3636 → 3229（−12%） | 0 → 0 | 653 → 389 |
| Knowledge Graph | 桌面 | 10548 → 9973（−6%） | 105 → 0 | 315 → 243 |
| Knowledge Graph | 手機 | 20408 → 19640（−4%） | 0 → 0 | 653 → 389 |
| 搜尋 | 桌面 | 3856 → 3226（−17%） | 105 → 0 | 315 → 243 |

其他量測：

- 文章正文寬 672 → 720px。
- 正文字級 17 → 16px。
- Knowledge Graph 畫布在 1440×900 下由 512px 增為 612px（更以圖為主）。

## 5. 截圖（本機，依 R1-D4 不提交）

截圖目錄：

- 改版前：`reports/evidence/compact/before/`
- 改版後：`reports/evidence/compact/after/`

檔名格式為 `<頁面>-<模式>.png`（第一個畫面）；淺色另有 `-full.png`（整頁）。

| 頁面 | 檔名前綴 |
|---|---|
| 首頁 | `home` |
| 學習路線 | `learn` |
| 知識庫 | `explore` |
| 課程頁（M04） | `lesson` |
| 互動實驗入口 | `lab` |
| Visual Debugger（MVC 請求流程第 3 步） | `vd` |
| Knowledge Graph（焦點 M04） | `kg` |
| 搜尋 | `search` |

每頁的模式：`desktop-light`、`desktop-dark`（1440×900）、`mobile-light`、`mobile-dark`（390×844）。

重新產生：

```
python scripts/ui_capture.py --site build/preview --out reports/evidence/compact/after
```

## 6. 功能回歸（不作為美術驗收證據）

| 檢查 | 結果 |
|---|---|
| unittest | 197 OK |
| validate（預覽站與正式站） | PASS，errors 0、warnings 0 |
| site_browser_test | 25/25 PASS |
| feature_browser_test | 43/43 PASS（VD 14、KG 17、UX 12） |
| dotnet test（未修改，回歸） | 34/34 PASS |

`site_browser_test` 包含以下檢查：

- ST-23：實際渲染字級 ≥ 10px。
- ST-17：對比。
- ST-24、ST-25：書本攤開、鍵盤、觸控與 reduced-motion。

## 7. 需要使用者判斷的事項

1. 第二次人工驗收：密度是否合適、是否仍有 AI 網站感。
2. 正文 16px（CE-D3）是否接受；若偏好 17px，只需改 `--fs-body` 一個 token。
3. 首頁書架上方的保留空間（CE-D6）：若希望更緊，需要讓攤開的書蓋過區段標題，這屬於互動行為的變更。
4. 是否合併 main 與更新 GitHub Pages（本次未做）。
