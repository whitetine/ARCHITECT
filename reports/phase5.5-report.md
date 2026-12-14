# Phase 5.5 報告：Visual Debugger

> 日期：2026-12-14（Asia/Taipei）。分支：develop。正式站（main／GitHub Pages）維持 V1.0 Beta，未更新。
> 規格：`reports/visual-debugger-spec.md`。進度：`reports/phase5.5-progress.md`。

## 1. 狀態分類

| 項目 | 狀態 |
|---|---|
| 8 個實驗、資料 Schema、編譯與驗證、頁面、播放器、樣式、入口 | **已完成並在本機驗證** |
| 程式碼的實際建置 | **已驗證**（VS2022／MSBuild 17、.NET Framework 4.8；VS2019 未測）；新增的封裝範例已實際建置並執行 |
| 步驟與實際執行結果一致 | **已驗證**（expected-output、IIS Express 流程紀錄、KV／UT／HT／BT 測試；由 build 與 validate 自動比對） |
| 步驟之間的中間狀態 | **教學模擬**：依程式碼語意撰寫，頁面固定標示 |
| 部署 | **未部署**：只推送 develop；main 與 GitHub Pages 未變更 |
| Azure | **未使用**：實驗頁不呼叫任何 API（VD-13） |

## 2. 實際功能

- **互動實驗入口**（`lab.html`）：列出 8 個實驗（標題、摘要、驗證狀態、情境與步數、相關教材），以及模擬與真實執行的界線。原本「規劃中」的實驗清單與開發規格已移除；開發規格移到 `reports/visual-debugger-spec.md`。尚未開發的功能不列出、沒有假按鈕。
- **實驗頁**（`lab/<id>.html`）：程式碼（語法高亮、行號、目前行▶標示、多檔案分頁）、重設／上一步／播放暫停／下一步、步驟滑桿與 `n / N`、每一步的繁體中文說明與「這一步的變化」、依據的測試編號、只顯示需要的面板、相關教材連結、驗證細節（可展開）、文字版全部步驟、簡化與限制。
- **文章頁**：「知識關聯」新增「互動實驗」一組，連到對應的實驗（例如 O02 → 類別與物件、物件參考；M04 → MVC 請求流程、Model Binding、CRUD 與 PRG）。
- **首頁**：互動學習區塊改為「8 個實驗」與「開啟互動實驗」入口；首頁不放操作介面。
- 文字與介面：頁尾「互動實驗（規劃中）」改為「互動實驗」。

## 3. 實驗清單

| 實驗 | 對應文章 | 情境／步數 | 主要證據 |
|---|---|---|---|
| 類別與物件 | O02、K-class-object、K-constructor | 1／21 | expected-output、KV-OOP-01、05 |
| 物件參考 | O02、K-class-object | 1／11 | expected-output、KV-OOP-02、03 |
| 封裝 | O03、K-encapsulation | 1／22 | expected-output、KV-OOP-07、08、10 |
| 多型 | O04 | 1／13 | expected-output、KV-OOP-11、12 |
| MVC 請求流程 | M02、M04、K-routing、K-prg-redirecttoaction | 2／27 | IIS Express 流程紀錄（GET 6 個、POST 7 個標記依序吻合）；HT-11～13、UT-EF-07 |
| Model Binding | M04、K-model-binding、K-modelstate-validation、K-bind-overposting | 2／18 | HT-03、04、07、08；UT-MB-01、02、06 |
| EF6 變更追蹤 | D01、K-dbcontext-change-tracking | 1／10 | UT-EF-03、04、05、07、13 |
| CRUD 與 PRG | P01、M04、K-prg-redirecttoaction、K-dbcontext-change-tracking | 1／13 | HT-03～05、BT-06、07、UT-SVC-01、UT-EF-03 |

範例程式碼的變更：新增 `examples/oop/Architect.Oop/O03/EncapsulationDemo.cs`（`#region wiki:O03-encapsulation-demo`），並登錄到 csproj、Runner 與 expected-output.txt。`python scripts/verify_examples.py oop` 在本機實際執行：PASS，輸出與 expected-output.txt 一致，`oop-latest.json／.log` 已更新。MVC 5 範例未修改（未重跑 IIS Express 驗證，沿用 2026-12-09 的 PASS 證據，檔案雜湊仍相符）。

## 4. 資料 Schema

詳見規格 §2。重點：
- 唯一來源是 `wiki/practice/experiments/*.yaml`；程式碼不複製進 YAML，由範例檔的 `#region` 取出。
- 每一步只寫變化（delta），`scripts/experiments.py` 產生每一步的完整狀態；瀏覽器不計算。
- `at` 以程式碼中的文字定位目前行（必須唯一），範例檔改動導致找不到時建置失敗，不會悄悄指到錯的行。
- 驗證狀態由證據計算，不由作者宣告。

## 5. 測試結果（本機，2026-12-14）

| 測試 | 結果 |
|---|---|
| Python unittest（全部） | **162 OK**（原 139 ＋ Phase 5.5 新增 23） |
| `validate.py --site build/preview` | **PASS**（errors 0、warnings 0；新增 EXP_* 檢查） |
| `experiments.py` | 8／8 verified |
| 既有瀏覽器測試 `site_browser_test.py` | **23／23 PASS**（`--no-shots`；字級檢查加入 2 個實驗頁）。ST-20、ST-22 為截圖項目，於 Phase 5.7 完成後的最終回歸一併執行 |
| 新增瀏覽器測試 VD-01～14 | **14／14 PASS**（`reports/evidence/feature-browser-latest.md`） |
| `verify_examples.py oop` | PASS（VS2022、MSBuild 17.14） |
| Backend `dotnet test` | **34／34 通過**（本機含 10 項 LocalDB；後端未修改） |
| GitHub Actions | Backend CI 於 develop 手動執行 success（見 Phase 5.7 報告 §12） |

VD 測試涵蓋：8 個實驗載入（桌面、手機）；135 步逐一前進後退與跳步的狀態一致、高亮行等於資料；重設與切換情境／實驗；物件參考（兩個變數→同一物件、hover 標示、struct 各自獨立、封裝例外後狀態不變）；HTTP 與 DB 面板；相關教材連結；鍵盤（Enter／Space、← →、Home、分頁方向鍵、焦點、aria-live）；手機觸控與固定控制列（按鈕 44×44）；reduced-motion；字級（36 組合最小 12px）與對比（0 處不足）；無 JavaScript 的替代內容；無外部請求。

## 6. 截圖與影片（本機，不提交）

`reports/evidence/phase5.5/`（依決策 R1-D4，截圖與影片只留在本機）：
- 桌面：`vd-request-flow-desktop-light.png`、`vd-request-flow-desktop-dark.png`、`vd-class-object-desktop-light.png`、`vd-change-tracking-desktop-dark.png`、`vd-lab-hub-desktop-light.png`
- 手機：`vd-model-binding-mobile-light.png`、`vd-object-reference-mobile-dark.png`、`vd-lab-hub-mobile-dark.png`
- 操作影片：`vd-operation-desktop.webm`（MVC 請求流程：GET 逐步、切到 POST、後退、重設）、`vd-operation-mobile.webm`（物件參考：觸控前進、後退、重設）

## 7. 已知限制

- 中間狀態是教學資料：例如「執行當下的時間」、測試中主留言的 Id 以文字描述，不顯示虛構的數值。
- 證據只保存部分 SQL 文字：INSERT 與 `SELECT TOP (10)` 只標示命令種類。
- 「物件與參考」是概念示意，不代表 CLR 的記憶體配置；字串以值顯示。
- MVC 實驗的實體只列出流程用得到的欄位。
- 桌面 900px 高時，實驗說明與程式碼需向下捲動才完整看到（標題區有模擬與驗證說明）；控制列在捲動時固定在頁首下方。
- 自動測試只涵蓋部分 WCAG 2.1 AA 準則，未做螢幕閱讀器的人工測試。

## 8. 下一步

依停止條件，Visual Debugger 驗證通過後才開始 Phase 5.7 Knowledge Graph。
