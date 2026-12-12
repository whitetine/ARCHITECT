# Design System V3.0 與互動書本報告

- 期間：2026-12-11 至 2026-12-12（Asia/Taipei；2026-12-11 因使用額度中斷，2026-12-12 補完交付文件）。
- 範圍：品牌設計精修與首頁書本互動。
- Wiki 文章的內容與發布狀態沒有變更：37 篇 reviewed、0 篇 published。
- 沒有進入 Phase 5、發布文章、執行 Git 或部署。
- 進度紀錄：[design-v3-progress.md](design-v3-progress.md)。規格：[design-system.md](design-system.md) Part V3。決策：[decisions.md](../decisions.md) V3-D1～V3-D13。

## 1. 完成項目

| 項目 | 結果 |
|---|---|
| 設計方向 | 以 Swiss Editorial 為骨架；Modern Library 負責書籍與紙面；Japanese Minimalism 負責留白與減法；Neo Bauhaus 負責幾何封面與焦點（design-system V3.1） |
| 色彩 | Light Edition 與 Dark Edition 兩組 token，以使用者色票為起點並依對比微調；深色使用暖色炭黑與紙本暖白，不是淺色的反轉（V3.2） |
| 全站精修 | 品牌標誌、品牌字距、直角墨色按鈕、導覽底線、圓角、Hero、程式碼區塊表頭（V3.5）。版面構圖、閱讀架構與 Phase 4.2 的字級規範沿用 |
| 封面美術 | 五冊新包浩斯幾何封面，圖形與主題對應；MVC 以方、圓、三角區分角色，不只靠顏色（V3.3） |
| 書本完整攤開 | 滑鼠移入時：書本浮起 → 封面沿書脊翻到 180° → 左右頁淡入。左頁：冊數、書名、簡介、幾何圖。右頁：章節目錄（真正的連結）與「闔上」 |
| 學習階段按鈕 | 每冊下方保留「前往學習階段 →」，連到 `learn.html#stage-0N`，點擊區 ≥ 44×44，與書本操作分開 |
| 操作方式 | 滑鼠移入翻開；觸控與鍵盤按書本翻開；Esc 與「闔上」闔上並把焦點還給書本；一次只開一冊 |
| HTML 語意 | button（翻開）／a（章節）／a（學習階段）各自獨立，不巢狀；闔上的頁面設為 inert |
| 資料來源 | 章節目錄由 `journey_stages(curriculum.yaml)` 與本次建置收錄的文章產生，沒有另一份課程清單 |

## 2. 書本的實作方式

- 每冊有兩層：
  - 立體書（`span.book-obj`）：純裝飾，`aria-hidden`、不接收滑鼠。
  - 攤開的雙頁（`div.book-spread`）：2D HTML，疊在 3D 紙面上，封面翻完後才淡入。
- 這樣書頁文字保持清晰，連結的點擊位置不受 3D 變換影響，輔助科技也讀得到。
- 立體書以攤開尺寸繪製（一頁 16rem × 22rem），闔上時縮小到書架上的大小。
  - 攤開後的書頁是原尺寸，不是放大的點陣。
  - 每列書上方預留攤開所需的高度，翻開不推動頁面。
- 狀態由 `app.js` 管理。滑鼠進入 140ms 後翻開，離開整冊（含攤開的雙頁）300ms 後闔上，所以：
  - 滑鼠移到左頁、右頁、章節時，書保持開啟。
  - 經過書與書之間的縫隙時，不會閃爍。
- 手機（≤639px）：點書本後該冊占整列，左右頁改為上下連續的紙頁。

**實作過程中由測試發現並修正的問題**

| 問題 | 發現方式 | 修正 |
|---|---|---|
| 手機上書本開著時點另一冊，點擊落空 | ST-25 觸控測試 | 「點外面闔上」原本在 pointerdown 先闔上，版面在手指放開前就移動。改用 click，並把切換交給被點的書（V3-D9） |
| 第 1 冊攤開後完全蓋住第 2 冊，滑鼠移不到第 2 冊 | ST-25 切換測試 | 攤開時浮起 2.5rem，露出書架與相鄰封面的下緣；書下方的書名永遠不被遮住，移到書名即可切換（V3-D10） |
| 鍵盤展開後第一個 Tab 停在「闔上」，不是章節 | ST-25 鍵盤測試 | 「闔上」移到目錄之後，放在頁尾（V3-D11） |
| reduced-motion 時雙頁要等 560ms 才出現 | ST-25 | 全域規則只把轉場時間歸零；書架另把分段延遲歸零 |
| 平板上隱藏的雙頁撐寬頁面（879 > 768px） | ST-01 | 書架設 `overflow-x: clip`；攤開位置由 JavaScript 夾在書架內 |
| 「Object-Oriented Programming」超出封面 | 截圖檢查 | 縮小封面圖形高度與間距；封面文字改為靠左 |

**測試程式本身的錯誤**：改寫 ST-24 時誤刪了 ST-20（截圖）與 `run_preview` 的 `finally` 區塊。已依原內容還原，ST-20 仍拍攝同樣 14 張截圖。

## 3. 測試結果

最終一次完整執行在 2026-12-11 04:08–04:18 之間。之後網站程式碼沒有再修改：

- `templates/assets/style.css`、`app.js`、`scripts/build.py` 最後修改於 04:01–04:08。
- `site-browser-latest.json` 寫於 04:18。

2026-12-12 只補拍截圖、檢查影片、撰寫文件，所以沿用以下證據。

| 檢查 | 結果 | 證據 |
|---|---|---|
| `python -m unittest discover -s tests -t tests` | 120 tests OK | 執行輸出（未另存檔） |
| `validate.py --site build/preview`、`validate.py` | PASS（errors 0、warnings 0） | `reports/validate-latest.md` |
| `site_browser_test.py` | **PASS 25/25** | `reports/evidence/site-browser-latest.{json,md}` |
| `site_font_audit.py after design-v3` | 39,720 個文字元素；最小 12px；< 10px 0 個；< 12px 0 個 | `reports/evidence/design-v3/font-audit-after.{json,md}` |

瀏覽器測試共 25 項：

- **既有 22 項：** ST-01～ST-23 與 ST-20～ST-22 全部保留，標準未降低。
- **ST-24（改寫）：** 預設狀態。
- **ST-25（新增）：** 實際操作。

**ST-24 預設狀態**（桌面、平板、手機 × 深淺色）

- 5 冊皆為闔上狀態：aria-expanded=false，目錄 inert 且隱藏。
- 每冊章節與 curriculum.yaml 一致。
- 學習階段連結指向現有階段，點擊區 ≥ 44×44。
- 封面標題沒有超出封面；書本與說明不重疊。
- 書本與按鈕沒有被遮擋（以 elementFromPoint 檢查）。
- 沒有水平溢出，沒有 console error。

**ST-25 實際操作**（以 Playwright 的滑鼠移動、點擊、鍵盤、觸控操作，不是只檢查 class）

- 桌面與平板 × 深淺色，逐冊測試：
  - 滑鼠移入後完整攤開（封面變換矩陣 m11 ≈ -1，即翻到 180°），且只開一冊。
  - 雙頁在書架與視窗之內。
  - 每個章節連結都能實際點到（沒有透明圖層擋住）。
  - 書頁攤開時，所有學習階段按鈕都沒有被遮住。
  - 書頁文字 ≥ 12px，翻開途中可見文字 ≥ 10px，書頁對比達 AA，沒有水平溢出。
  - 滑鼠依序移到左頁、右頁、章節時保持開啟；章節 hover 有底色回饋。
- 切換：
  - 第 5 冊開著時，移到第 1 冊露出的封面 → 只剩第 1 冊開著。
  - 第 1 冊開著時，移到被蓋住的第 2 冊的書名 → 第 2 冊開啟。
- 滑鼠離開後闔上，並回到書架上的姿勢。
- 點擊導覽：MVC 第 4 章前往 `lessons/M04.html`；學習階段按鈕前往 `#stage-01`、`#stage-05`（有 `:target`）。
- 鍵盤：
  - Tab 到書本時有可見焦點。
  - Enter 展開；滑鼠不在書上也不會自動闔上。
  - Tab 進入第 1 個章節，再 Tab 到第 2 個章節。
  - Esc 闔上，焦點回到書本（aria-expanded=false）。
  - Space 展開；Tab 離開這冊後闔上。
  - 第 2 冊 Enter 展開後，Tab 加 Enter 開啟 W01。
- 手機觸控（深淺色）：
  - 點書本展開，左右頁上下排列，書頁字級 ≥ 12px，沒有水平溢出。
  - 點另一冊切換；「闔上」後焦點回到書本；點章節前往 W01。
- 平板觸控：點一下在原地攤開，不超出視窗，章節可點。
- reduced-motion：四個動畫元素的轉場時間為 1e-05s；展開、點章節前往 D01 都正常。

**ST-21 正式站隔離**

- 正式站 6 頁，沒有 `lessons/`。
- 書架的學習階段按鈕只連到 learn.html。
- 書內目錄 17 列：全部是 curriculum 的單元名稱加「尚未發布」，沒有文章連結。
- 搜尋與知識庫顯示空狀態，沒有跳出子路徑。

2026-12-12 另以檔案檢查確認：

- `docs/index.html` 沒有 `lessons/` 連結。
- `data-build-mode`：正式站為 production，預覽站為 preview。
- 預覽站有 noindex，正式站沒有。
- 37 篇文章的 front matter 都是 `status: reviewed`。

**未測試的瀏覽器**：本機只安裝了 Playwright 的 Chromium 159。Firefox 與 WebKit（Safari）的 CSS 3D 表現**未驗證**；依指示沒有另外下載安裝。

## 4. 截圖與影片（reports/evidence/design-v3/）

| 項目 | 檔案 |
|---|---|
| 修改前（V2.1 書架） | `before/`：19 張全站截圖，加上 7 張書架截圖（shelf-*） |
| 新版淺色、深色首頁 | `after/08-home-full-light.png`、`after/01-home-full-dark.png` |
| 五冊預設狀態 | `after/books-default-light.png`、`after/books-default-dark.png` |
| OOP 書完整攤開 | `after/open-oop-light.png`、`after/open-oop-dark.png` |
| MVC 書完整攤開 | `after/open-mvc-light.png`、`after/open-mvc-dark.png`（另有 `open-practice-dark.png`、1024px 寬的 `desktop-1024-open-light.png`） |
| 章節 hover 與鍵盤焦點 | `after/chapter-hover-light.png`、`after/keyboard-focus-dark.png` |
| 平板 | `after/tablet-light.png`、`after/tablet-open-dark.png` |
| 手機展開 | `after/mobile-light.png`、`after/mobile-open-light.png`、`after/mobile-open-dark.png` |
| M04 文章 | `after/x-M04-article-light.png`、`after/03-M04-article-dark.png`、`after/04-code-block-dark.png`、`after/x-code-block-light.png` |
| 新舊並排 | `compare/`（8 張：首頁深淺色、手機首頁、學習路線、M04、程式碼、知識庫、手機文章） |
| 中間版本 | `round2/`（第一輪精修後的全站截圖） |
| 操作影片 | `video/desktop-hover-light.webm`（18.5 秒）、`video/desktop-hover-dark.webm`（18.2 秒）、`video/keyboard-dark.webm`（6.8 秒）、`video/mobile-touch-light.webm`（5.9 秒） |
| 影片畫格 | `video/frames/*-frame.png`（各影片第 4 秒） |

影片內容：

- 兩支桌面影片：移入 OOP 翻開 → 滑過左頁與章節 → 移到 Web 書名切換 → 移到第 5 冊 → 離開闔上 → 翻開 MVC 並點第 4 章。
- 鍵盤影片：Tab → Enter 展開 → Tab 進章節 → Esc。
- 手機影片：點書本 → 捲動 → 闔上。

影片檢查（2026-12-12）：

- ffmpeg 讀到四支檔案的 VP9 串流與長度。
- 在 Chromium 的 `<video>` 中實際播放：1.5 秒內前進約 1.8 秒，可跳到第 4 秒，沒有錯誤碼。
- 第 4 秒的畫格已存檔，畫面中是攤開的 OOP 書。

`before/` 的書架截圖（shelf-*）是 V2.1 的版本，當時只會翻開部分封面，與 `after/open-*` 互相對照。`compare/` 只並排同名的全站截圖。

## 5. 視覺審查（agent 自評，不是使用者驗收）

以下是 agent 檢視截圖後的判斷，**不能代替使用者對美術風格的驗收**；自動測試通過也不代表符合使用者期待。

- 淺色首頁與文章頁：紙面與象牙白、墨色文字、鈷藍強調、直角按鈕，四個區塊的格線一致。
- 深色主題：暖色炭黑背景、暖白文字；攤開的書頁是略暗的紙色，在深色背景中成為焦點。
- 五冊封面同系列、圖形不同。攤開的雙頁有精裝封面框、中縫陰影與細線目錄，不是普通的矩形卡片。

使用者仍需判斷的地方：

- 深色主題的書頁是否太亮。
- 書架上方的留白（約 10rem，用來容納攤開的書）是否太多。
- 封面訊號色 #E3A93B 是否合適。

## 6. 已知限制

- **雙頁會蓋住相鄰的書。** 攤開寬度是兩頁（32rem），一定會蓋住旁邊一到兩冊；要切換，需移到它露出的封面下緣或下方書名。書下方的說明與學習階段按鈕不會被蓋住（ST-25 檢查）。
- **書架上方的固定留白。** 為了讓攤開不推動版面，每列書上方預留約 10rem。平板的兩列之間也有這段空白。
- **手機的展開會改變版面。** 手機上點書本後，該冊占整列，同列的另一冊移到下一列。這是使用者主動點擊後的展開，會以 `scrollIntoView` 保持書本在畫面中。
- **3D 動畫中的文字。** 封面翻轉時文字先淡出，所以不會出現被壓扁的文字。翻轉途中的紙面與封面圖形，在 Chromium 中會比靜止時略柔。
- **正式站目前沒有可點的章節。** 正式站沒有已發布文章，書內目錄只顯示單元名稱與「尚未發布」；文章發布後會自動變成連結。
- **JavaScript 停用時**書本不會翻開；學習階段按鈕與學習路線頁照常可用。
- 只在 Chromium 測試；沒有用螢幕閱讀器實測。可存取名稱、inert、aria-expanded 由自動檢查確認。
- 寬度 ≤ 639px 的視窗即使使用滑鼠，也改為點擊翻開（不使用移入），避免版面在指標下移動。
- 手機右下角的「回到頁首」浮動按鈕可能暫時蓋住書頁一角，這是既有元件，沒有變更。

## 7. 預覽方式

```powershell
.venv\Scripts\python scripts\build.py                    # 正式站 → docs/（只含已發布文章；目前 0 篇）
.venv\Scripts\python scripts\build.py --mode preview     # 預覽站 → build/preview/（含 37 篇 reviewed 文章）
.venv\Scripts\python -m http.server 8000 --directory build/preview   # http://localhost:8000/ ：可翻書並點章節
.venv\Scripts\python -m http.server 8000 --directory docs            # 正式站：書內目錄標示「尚未發布」
```

兩個網站都已建置（2026-12-11），目錄中的檔案是最新版本。

## 8. 下一步（等待使用者）

- 請使用者在瀏覽器中實際檢視翻書動畫、深淺色美術風格與手機操作，或觀看 `video/` 的影片。
- 依回饋調整色彩、留白、動畫速度或封面圖形。
- Phase 5、文章發布、Git 與部署都需要使用者另行指示。
