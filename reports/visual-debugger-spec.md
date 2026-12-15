# Visual Debugger 規格（Phase 5.5）

> 狀態：已實作並在本機驗證（develop）。正式站（main／GitHub Pages）尚未更新。
> 相關檔案：`wiki/practice/experiments/*.yaml`（資料）、`scripts/experiments.py`（編譯與驗證）、`scripts/debugger_pages.py`（頁面）、
> `templates/assets/debugger.js`（播放器）、`templates/assets/style.css` §16（樣式）、`tests/test_phase55_debugger.py`、`scripts/feature_browser_test.py`（VD-01～14）。

## 1. 定位

Visual Debugger 是**教學型的執行過程視覺化**，介面參考 IDE 的除錯器（目前行、逐步、區域變數、呼叫堆疊），但：

| 是 | 不是 |
|---|---|
| 依序顯示**預先定義**的步驟；每一步的狀態在建置時就算好 | C# 執行環境、編譯器或真正的除錯器 |
| 程式碼**直接取自**已建置驗證的範例專案 | 可以輸入或修改程式碼的沙盒（不使用 eval，不執行任何使用者輸入） |
| 輸出、SQL、HTTP 與實際執行紀錄**自動比對** | CLR 記憶體配置圖（「物件與參考」是值／參考語意的概念示意） |

驗證狀態分三層，網站分別標示：

1. **實際編譯驗證**：程式碼所在的範例檔，在 `reports/evidence/<專案>-latest.json` 為 PASS，且檔案雜湊相同（與文章程式碼區塊同一規則，P3-I1～I4）。
2. **實際執行結果**：最後的主控台輸出＝`expected-output.txt` 對應段落（該檔由實際執行比對）；標了 `log:` 的步驟依序出現在 IIS Express 的流程紀錄；引用的測試編號（KV／UT／HT／BT）在證據中都是 PASS。
3. **教學模擬**：步驟之間的中間狀態（例如某一行執行後變數的值）是依程式碼語意撰寫的教學資料，不是逐行記錄的 Runtime 狀態。頁面固定標示「教學模擬」。

任何一項比對失敗，`validate.py` 報 `EXP_UNVERIFIED`（錯誤），頁面標示「尚未驗證」。

## 2. 資料 Schema（schema_version 1）

一個實驗一個檔：`wiki/practice/experiments/<ExperimentId>.yaml`，檔名必須等於 `id`。

| 欄位 | 必填 | 說明（對應需求欄位） |
|---|---|---|
| `schema_version` | ✔ | 固定為 1 |
| `id` | ✔ | ExperimentId，kebab-case；網址為 `lab/<id>.html`，發布後不得重用 |
| `chapter` | ✔ | ChapterId，必須登錄於 `wiki/chapters.yaml`；章節未發布時正式站不輸出 |
| `order` |  | 入口頁排序 |
| `title`、`summary` | ✔ | Title、Description |
| `articles` | ✔ | ArticleIds：對應的 Wiki 文章；正式站只連到已發布文章，沒有任何已發布文章時不輸出實驗 |
| `panels` | ✔ | 需要的面板（見 §3）；宣告了卻沒用到、或用到卻沒宣告，都是錯誤 |
| `code` | ✔ | SourceCode：`[{id, src: examples/<路徑>#<區域>, label}]`。**YAML 中不寫程式碼**，建置時從範例檔的 `#region wiki:<區域>` 取出 |
| `evidence` |  | `output: {file, section}`、`logs: {<情境>: <紀錄檔>}`、`checks: {oop|mvc5: [測試編號]}` |
| `sources` |  | Sources（自撰範例為 `SELF`） |
| `notes` |  | 簡化與限制（頁面「簡化與限制」區顯示） |
| `scenarios` | ✔ | `[{id, title, summary, steps}]`，至少一個；每個情境至少 2 步 |

### 步驟（只寫「這一步改變了什麼」）

| 欄位 | 說明（對應需求欄位） |
|---|---|
| `at` | ActiveLines：目前執行那一行中的一段文字，必須在程式碼中剛好出現一次（以 `in` 指定檔案、`nth` 指定第幾次）。以文字定位，範例檔增減行時不會錯位；找不到即建置失敗 |
| `explain` | Explanation：這一步的白話說明（必填） |
| `call` ／ `ret` | StackFrames：呼叫方法（推入框架）／返回（`true` 或層數；例外傳遞時一次返回多層） |
| `locals` ／ `drop` ／ `statics` | Variables：`{名稱: {t: 型別, v: 值}}` 或 `{t: 型別, ref: 物件}` |
| `new` ／ `set` | Objects：建立物件與修改欄位；`ref` 必須指向存在的物件 |
| `out` | Outputs：主控台輸出 |
| `http` | `{dir: request|response, line, headers, body}` |
| `sql` ／ `entities` | 送出的 SQL；DbContext 追蹤的實體 `{state: Added|Unchanged|Modified|Deleted|Detached, values, modified}`，`null` 表示不再追蹤 |
| `modelstate` | `{valid, entries: {鍵: {value, errors}}}` |
| `log` | 這一步必須依序出現在 `evidence.logs` 指定的實際紀錄中 |
| `evidence` | 這一步依據的測試編號（必須是 PASS） |

`scripts/experiments.py` 依序套用每一步，輸出每一步的**完整狀態**（frames、statics、objects＋referrers、console、http、sql、entities、modelstate、changes）。瀏覽器只顯示第 n 步的完整狀態，所以前進、後退、跳步的結果必然相同。物件的「參考它的」由所有框架的變數與物件欄位自動計算。

新增實驗：新增一個 YAML → `python scripts/experiments.py`（列出驗證結果）→ `python scripts/build.py --mode preview` → `python scripts/validate.py`。不需修改 JavaScript。

## 3. 面板

| 面板 | 鍵 | 內容 |
|---|---|---|
| 區域變數 | `locals` | 目前框架的參數與區域變數、靜態欄位 |
| 呼叫堆疊 | `stack` | 只在某一步有兩層以上框架時才需要 |
| 物件與參考（概念示意） | `heap` | 物件卡：欄位、「參考它的」變數；沒有參考時標示可被回收 |
| 主控台輸出 | `console` | |
| HTTP 請求與回應 | `http` | 方向（文字）、起始行、標頭、本文 |
| ModelState | `modelstate` | IsValid、各鍵的嘗試值與錯誤 |
| 資料庫與 Entity 狀態 | `db` | 追蹤的實體與狀態、已修改欄位、送出的 SQL |

只顯示實驗宣告的面板（例如 OOP 實驗沒有 HTTP 面板）。變更以「已變更／新建立／已修改／目前／最新」文字標籤標示，不只靠顏色。

## 4. 介面與可及性

- 控制列：重設（Home）、上一步（←）、播放／暫停、下一步（→）、步驟滑桿、`n / N`。按鈕 ≥ 44×44 px；最後一步停用「下一步」，第一步停用「上一步」「重設」。
- 手機與平板（≤ 1023px）：控制列固定在畫面底部；順序為「說明 → 程式碼 → 面板」。
- 目前行：背景、左側線與行號前的「▶」三重標示；只捲動程式碼框，不捲動整頁。
- 多檔案：程式碼分頁（WAI-ARIA Tabs，方向鍵切換），隨步驟自動切換。
- 每一步以 `aria-live` 宣告「第 n 步，共 N 步」與說明。
- 沒有 JavaScript：顯示程式碼與「文字版：全部步驟」，隱藏無法使用的控制項。
- `prefers-reduced-motion`：轉場關閉；播放仍可用（使用者主動啟動），每 2.2 秒前進一步，最後一步自動停止，切到背景分頁時暫停。
- 播放器只用 `textContent` 寫入，不使用 `eval`／`innerHTML`／`fetch`；不呼叫任何 API（VD-13）。

## 5. 第一批實驗

| # | id | 標題 | 程式碼（範例檔區域） | 情境／步數 | 面板 | 執行證據 |
|---|---|---|---|---|---|---|
| 1 | class-object | 類別與物件 | `O02-guestbooks` | 1／21 | locals stack heap console | expected-output、KV-OOP-01、05 |
| 2 | object-reference | 物件參考 | `O02-value-reference` | 1／11 | locals heap console | expected-output、KV-OOP-02、03 |
| 3 | encapsulation | 封裝 | `O03-encapsulation-demo`（本階段新增）＋`O03-guestbooks` | 1／22 | locals stack heap console | expected-output、KV-OOP-07、08、10 |
| 4 | polymorphism | 多型 | `O04-formatters` | 1／13 | locals stack heap console | expected-output、KV-OOP-11、12 |
| 5 | request-flow | MVC 請求流程 | `Controller-Edit`＋`Service-Find-CanModify-Update` | 2／27（GET 12、POST 15） | http locals stack db | 流程紀錄 mvc5-flow-get-edit.log、mvc5-flow-post-edit.log；UT-RT-01、HT-11～13、UT-EF-07 |
| 6 | model-binding | Model Binding | `GuestbookFormViewModel`＋`Controller-Create`＋`Controller-Edit`（5.5R） | 3／26（5.5R 新增「路由與表單同名」8 步） | http modelstate locals | HT-03、04、07、08、25；UT-MB-01、02、06；流程紀錄 mvc5-flow-post-edit-id-precedence.log |
| 7 | change-tracking | EF6 變更追蹤 | `D01-walkthrough` | 1／10 | locals db | UT-EF-13、04、05、07、03 |
| 8 | crud-prg | CRUD 與 PRG | `Controller-Create`＋`Service-Create`＋`Controller-Index` | 1／13 | http locals stack db | HT-03、04、05；BT-06、07；UT-SVC-01、UT-EF-03 |

證據沒有保存的內容不補寫：例如 INSERT 與 `SELECT TOP (10)` 的完整 SQL 文字未記錄，步驟中只標示命令種類並註明「未保存完整 SQL 文字」；AntiForgery 篩選器不在流程紀錄中，只在說明中提到並引用 HT-06。

## 6. 測試

- 單元測試（`tests/test_phase55_debugger.py`，23 項）：8 個實驗都 verified；程式碼逐行等於範例區域；YAML 不含程式碼；每一步指向真實的行；面板只含需要的；**第 n 步＝只編譯前 n 步的結果**（前進後退一致）；主控台輸出＝expected-output＝實際執行紀錄；參考語意、封裝、多型、Change Tracking、新請求新 context；錯誤資料被拒絕；輸出、紀錄或測試編號不符時變成 unverified；範例檔變更後 validate 報 EXP_UNVERIFIED；播放器不含 eval／innerHTML／fetch；建置輸出、文章入口、章節未發布時不輸出。
- 瀏覽器測試（VD-01～14）：見 `reports/evidence/feature-browser-latest.md`。

## 7. 擴充

- 新面板：在 `experiments.PANELS` 與 `debugger.js` 的 `render` 各加一項，並在本規格登錄。
- 第二章節的實驗：`chapter: CH09`，`articles` 填該章的文章；章節未發布時自動不輸出。
- 不在範圍：使用者編輯程式碼、真正執行 C#、斷點設定。若未來需要，必須另行設計並評估安全性。

## 8. Phase 5.5R 改版（2026-12-15，決策 P55R-D1～D7）

- **資料（schema_version 仍為 1，新鍵都是選填）**：
  - 實驗 `view`：`memory`／`flow`／`binding`／`ef`；未寫時依面板推定（modelstate → binding、http → flow、db → ef，其餘 memory）。
  - 步驟 `stage`（`browser`／`routing`／`controller`／`service`／`data`／`view`；flow 檢視必填，可沿用上一步）與 `carry`（這一步攜帶的資料，短文字）。
  - 情境 `binding`：`route`（路由值）與 `params`（Action 參數：name、type、properties）；binding 檢視必填。
  - 步驟的 `explain` ≤ 60 字（測試檢查），較長的內容寫在 `note`。
- **編譯器新增輸出**：
  - 每步的 `diff`：之前 → 之後，種類有 frame、object、field、local、static、console、http、sql、state、rows、modelstate。
  - 實體的 `db`（資料庫中的值）、`prev_state`、`prev_values`。
  - flow 的 `stage`、`from`、`phase`（request／response）、`carry`。
  - binding 的 `bind`：每個請求值的狀態，可能是採用、同名未採用、忽略、待繫結、防偽 token、選擇 Controller／Action；以及每個參數與屬性的值與錯誤。順序依 MVC 5 DefaultModelBinder：表單 → 路由 → 查詢字串，不分大小寫。
- **頁面**：
  - 開頭依序為標題、一句導言、教學模擬標示與驗證摘要（可展開細節）。
  - 接著是情境切換、控制列（桌面有步驟按鈕列，窄螢幕是滑桿）、程式碼（「上一步的位置」以 ⋮ 標示）與這一步的說明。
  - 說明下方列出變化（最多 4 項，其餘收合），「更多說明」中放 note 與證據。
  - 再下面是主要視覺化，最後是相關教材。
- **主要視覺化**：
  - memory：變數表（含呼叫端框架）→ 物件卡，以 SVG 箭頭連接；滑過參考時標亮。
  - flow：6 層流向（目前、走過的層、Request／Response、攜帶的資料）；Service 以虛線框標示並註明非必要。
  - binding：請求值 → 參數與屬性的對應線；未採用的值用虛線，忽略的值加刪除線。
  - ef：實體卡（狀態列、記憶體中與資料庫中的值、「≠ 尚未寫入」）與「SaveChanges() 才會寫入」的分隔。
- **手機**：順序為說明 → 視覺化 → 程式碼；控制列固定在底部，寬度不超過畫面；長的值可以斷行。
- **測試**：VD-01～14（跳步改用使用者看得到的控制項）、UX-01～06、UX-10～12；單元測試 `tests/test_phase55r_57r.py`。
