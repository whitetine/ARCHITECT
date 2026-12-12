# 首頁 3D 書架（Interactive 3D Bookshelf）報告

- 日期：2026-12-11（Asia/Taipei）
- 範圍：只替換首頁「五個階段」區段。其他頁面的版面、Wiki 文章內容與發布狀態都沒有變更（37 篇 reviewed、0 篇 published）。
- 沒有進入 Phase 5、沒有發布文章、沒有執行 Git 或部署。

## 1. 做了什麼

- 首頁的「五個階段」清單改為五冊 CSS 3D 書（Vol. 01～05）。每冊有封面、書脊、書頁側邊（頁緣紋理）、內頁、封底和地面陰影。
- 每冊封面只有四項：ARCHITECT、Vol. 0N、英文主題、自製 SVG 圖示（類別產生物件／Request–Response／MVC 三角／資料庫與資料表／分層對照）。封面沒有 emoji，也不是平面卡片。
- 書下方只有中文階段名稱與單元數，例如「物件導向基礎 · 5 個單元」。
- 舊的階段清單（說明段落、單元範圍）已移除。完整內容在學習路線頁。
- 點擊一冊，前往 `learn.html#stage-0N`（學習路線中對應的階段）。

| 冊 | 英文主題 | 下方中文 | 單元數 | 色系 |
|---|---|---|---|---|
| 01 | Object-Oriented Programming | 物件導向基礎 | 5 | 藍 |
| 02 | Web Foundations | Web 基礎 | 2 | 青 |
| 03 | MVC Architecture | ASP.NET MVC 5 | 6 | 紫 |
| 04 | Data Access | 資料存取（EF6） | 1 | 綠 |
| 05 | Compare & Build | 架構比較與實作 | 3 | 暖棕 |

**資料來源**：沒有新增資料來源。

- 中文名稱、單元數、分類色與連結都由 `journey_stages(curriculum)` 從 `wiki/curriculum.yaml` 計算。
- 英文主題（`JOURNEY`）與 SVG（`BOOK_ART`）是 `scripts/build.py` 中的呈現文案。
- 正式站與預覽站使用同一段程式。書架只連到 `learn.html`，不連到文章，因此不會洩漏未發布內容（ST-21 檢查）。

**變更檔案**

- `scripts/build.py`：`BOOK_ART`、`BOOK_ART_DEFAULT`、`book_html()`；`build_index_body()` 的階段區段；`JOURNEY` 第 5 冊英文改為 Compare & Build。
- `templates/assets/style.css`：移除 `.journey*` 規則；新增 §15 Bookshelf。
- `scripts/site_browser_test.py`：
  - FONT_JS 能量測 3D 透視造成的縮小。
  - 新增 ST-24。
  - ST-21 新增書架隔離檢查。
- 文件：`reports/design-system.md`（0.4 節）、`decisions.md`（BS-D1～BS-D9）、本報告、`wiki/log.md`。

設計規格見 [design-system.md 0.4 節](design-system.md)。

## 2. 參考來源與授權查核

使用者指定參考 CodePen「3D Book Shelf」（https://codepen.io/editor/sumit011/pen/01a25663-4d4c-713b-b2fb-edb0513faea3）。查核結果：

| 嘗試 | 結果 |
|---|---|
| web-fetch 取得頁面 | HTTP 403，沒有取得任何內容 |
| 以 Playwright 開啟 | 被本機權限規則拒絕，沒有執行；之後不再嘗試 |

因此：

- **沒有看過**該作品的程式碼、畫面或授權條款，**授權未知**。
- 書架是根據使用者的文字描述**獨立實作**，沒有複製任何程式碼或素材。
- 不宣稱重現該作品，也沒有嵌入 iframe。

CodePen 公開作品通常採 MIT 授權，但這個頁面沒有實際核對，所以不作此假設。

所有封面圖示都是自撰 SVG。字型沿用網站既有字型，沒有新增第三方資產或函式庫。

## 3. 動畫與互動

| 情境 | 行為 |
|---|---|
| 靜止 | 每冊略向右轉（rotateY 24°，手機 18°），露出左側書脊與厚度。不自動旋轉。 |
| 滑鼠移入（只在 `hover: hover` 裝置） | 整本浮起 10px 並轉向讀者（650ms）。封面沿書脊翻開 38°，露出內頁（750ms）。地面陰影縮小。 |
| 滑鼠移開 | 以同一條緩動曲線平順恢復。 |
| 鍵盤 | Tab 聚焦時，效果與移入相同，並顯示焦點框。Enter 前往該階段。 |
| 觸控 | 不依賴 hover，點一下就前往。 |
| `prefers-reduced-motion: reduce` | 轉場縮短為 0.01ms（實測 `1e-05s`），只保留結果。 |

所有變換都在書本方框內，沒有版面位移，也沒有彈跳。CSS 只用 `perspective`、`transform-style: preserve-3d` 與 `transition`，沒有加入 JavaScript 或函式庫。

## 4. 響應式與主題

- 桌面（≥1024px）5 冊一列。平板（640–1023px）3＋2。手機（≤639px）2 欄，第五冊置中。
- 書本尺寸在 ≤1279px 與 ≤639px 兩段縮小。
- 頁面在 1920／1440／768／390 寬度都沒有水平溢出（ST-01、ST-24）。
- 淺色主題：沿用網站的紙色背景，書架板為暖米色（#D8D2C3），內頁為紙色，呈現出版品的質感。
- 深色主題：書架板為深藍灰（#2A3546），陰影較深，像深色展示櫃。
- 書色是分類識別，兩個主題相同。

## 5. 測試結果（2026-12-11 實際執行）

| 檢查 | 結果 |
|---|---|
| `python -m unittest discover -s tests -t tests` | 120 tests OK |
| `scripts/validate.py --site build/preview`、`scripts/validate.py` | PASS（errors 0、warnings 0） |
| `scripts/site_browser_test.py` | **PASS 24/24**（Phase 4.2 的 23 項全部保留，另新增 ST-24） |
| `scripts/site_font_audit.py bookshelf-after` | 39,640 個文字元素，最小 12px；< 10px 0 個；< 12px 0 個 |

**ST-24 首頁書架**（3 種視窗 × 深淺色）：

- 5 冊皆顯示；連結指向 `learn.html` 中實際存在的階段錨點。
- 封面標題沒有超出封面；書本與說明互不重疊；沒有水平溢出；沒有 console error。
- 桌面與平板逐冊滑鼠移入：有動畫，移入時不重疊，字級 ≥ 10px，移開後恢復。
- 鍵盤 Tab 時聚焦並翻開，Enter 前往 #stage-02。
- 點擊前往 #stage-03；手機觸控前往 #stage-05。
- reduced-motion 時轉場時間為 1e-05s。

**ST-21 正式站隔離**：

- 書架 5 冊只連到 `learn.html`，`main` 中沒有 `lessons/` 連結。
- 搜尋與知識庫照常顯示空狀態。

**調整過程中發現並修正的問題**：

- 書本的轉向角度一開始方向錯誤，露出頁緣而不是書脊，已改正。
- 封面的 flex 版面被通用規則覆蓋，導致標題超出封面，已修正。
- 原本的字級量測只考慮 2D scale，量不到 rotateY 造成的透視縮小。改良後，量到封面品牌字靜止時為 11.88px（≥ 10px，但低於 12px 的輔助字標準），因此把它從 13px 調為 14px。
- 測試本身的兩個錯誤（導覽等待時機、選擇器跳脫）已修正。

標準都沒有降低。

## 6. 截圖（reports/evidence/bookshelf/）

| 類型 | 檔案 |
|---|---|
| 修改前首頁 | `before/01-home-full-dark.png`、`before/08-home-full-light.png`、`before/06-mobile-home-dark.png`、`before/x-tablet-home-light.png` |
| 修改後首頁 | `after/` 中的同名檔案 |
| 前後並排 | `compare/01-home-full-dark.png`、`compare/08-home-full-light.png`、`compare/06-mobile-home-dark.png` |
| 桌面書架 | `after/shelf-desktop-dark.png`、`after/shelf-desktop-light.png` |
| 移入翻開 | `after/shelf-hover-dark.png`（第 3 冊）、`after/shelf-hover-light.png`（第 1 冊） |
| 平板 | `after/shelf-tablet-light.png` |
| 手機 | `after/shelf-mobile-dark.png`、`after/shelf-mobile-light.png` |

說明：

- 手機的書架截圖以元素截圖拍攝，畫面中段會出現固定頁首，這是截圖方式造成的，實際頁面沒有重疊。
- 截圖是靜態畫面，看不到動畫本身，請在瀏覽器中實際檢視。

## 7. 已知限制

- **3D 文字的柔化**：Chromium 會把 3D 變換中的文字點陣化。封面翻開或轉動的過程中，文字會比平面文字略柔。靜止與聚焦後的狀態實測清楚可讀。
- **封面翻開時的字級**：翻開 38° 時，封面文字因透視再縮小。ST-24 確認仍 ≥ 10px（絕對下限），但沒有要求翻開過程中維持 ≥ 12px。封面翻開是暫時狀態，同樣的資訊在書下方以正常字級呈現。
- **只在 Chromium 測試**：Firefox、Safari 未測，3D 變換與 `hover: hover` 媒體查詢的表現可能略有差異。
- **未使用螢幕閱讀器實測**：3D 區塊設為 `aria-hidden`，連結名稱由下方文字組成（例如「第 1 冊：物件導向基礎 5 個單元」），只做了語意結構的自動檢查。
- **參考作品**：無法核對，見第 2 節。
- 首頁只連到學習路線的階段錨點。正式站目前沒有已發布文章，所以學習路線上的單元仍顯示為「尚未發布」，這是既有行為。

## 8. 下一步（等待使用者）

- 請使用者在瀏覽器中實際檢視動畫與效果：
  - 正式站：`python -m http.server 8000 --directory docs`
  - 預覽站：`--directory build/preview`
- 依回饋調整角度、速度、配色或封面文案。
- 沒有進入 Phase 5、發布文章、Git 或部署。
