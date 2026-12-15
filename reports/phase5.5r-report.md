# Phase 5.5R 報告：Visual Debugger 人工驗收改善（2026-12-15）

> 範圍：依第一次人工驗收（8 項中 3 項通過：樣式、高亮、手機），改善其餘 5 項。
> 先做 UX 審查（[phase5.5r-ux-audit.md](phase5.5r-ux-audit.md)），再改版。
> 本報告**不把任何人工驗收項目標為通過**；是否通過由使用者第二次人工驗收決定。
> 未合併 main、未更新 GitHub Pages、未變更 Azure。

## 1. 摘要

- 每個實驗依主題使用自己的主要視覺化：
  - 記憶體（變數 → 物件的箭頭）
  - MVC 請求流程（分層的流向圖）
  - Model Binding（請求中的值 → Action 參數的對應線）
  - EF6（記憶體與資料庫並列）
- 每一步上方先寫一句短說明（≤ 60 字），接著是「這一步造成的變化（之前 → 之後）」。進階說明與證據收在「更多說明」。
- 桌面有步驟按鈕列，可直接跳到任一步；控制列從 540–621px 提高到 398–488px。
- 8 個實驗仍全部是「已驗證」：編譯證據＋執行比對。
- Model Binding 新增「路由與表單同名」情境，對應 HT-25 的實際執行紀錄。
- 教學模擬的標示保留在每頁開頭：「教學模擬…不會編譯或執行 C#」。

## 2. 人工驗收項目與對應改善

「人工驗收」欄沿用第一次驗收的結果，本次沒有更改；第二次驗收由使用者判定。

| # | 項目 | 第一次人工驗收 | 本次改善 | 自動檢查（不等於人工通過） |
|---|---|---|---|---|
| 1 | 視覺風格 | 通過 | 改版沿用 Design System V3.0 的 token。新增的視覺元素都以形狀與文字區分，不只靠顏色：流向圖的 6 層各有圖示，對應線有實線、虛線、刪除線三種 | VD-10、VD-11、UX-10 |
| 2 | 程式碼高亮 | 通過 | 新增「上一步的位置」標記（`⋮`），可以看出從哪一行跳到哪一行 | VD-02 |
| 3 | 手機版 | 通過 | 修正：長型別名稱撐寬版面後，行動版瀏覽器會把底部控制列推出畫面外（本次測試發現）。控制列加上寬度限制 | VD-08、UX-10（觸控走完全部實驗與情境） |
| 4 | 逐步操作是否直觀 | 待改善 | 桌面步驟按鈕列（1…n，可直接跳步，標示目前位置）；控制列提前；說明移到第一屏；手機順序為說明 → 視覺化 → 程式碼 | UX-01、UX-02、UX-11、VD-02、VD-07 |
| 5 | 物件參考與變數變化 | 待改善 | 變數表的參考以箭頭畫到物件卡；改變的欄位顯示「✎ 原本 X」或「新」並短暫標示；物件卡列出「參考它的：…」；滑過參考時標亮對應物件與箭頭；同時顯示呼叫端與目前方法的變數 | UX-03、VD-04 |
| 6 | MVC 請求流程的資料方向 | 待改善 | 6 層流向圖：瀏覽器 → Routing → Controller → Service → DbContext／資料庫 → View。有「目前」標示、走過的層、Request／Response 方向，以及這一步攜帶的資料（例如 `id = 2`、`ViewModel → HTML`）。Service 以虛線框標示並註明「MVC 本身不要求 Service 或 Repository」 | UX-04 |
| 7 | Model Binding 教學效果 | 待改善 | 左欄是請求帶來的值，依表單 → 路由 → 查詢字串列出。右欄是 Action 的參數與屬性，畫出對應線。標示採用、同名未採用、忽略、防偽 token、用來選擇 Controller 的值。驗證失敗時，ModelState 標出錯誤欄位。新增情境「路由與表單同名」（POST /Guestbooks/Edit/2＋表單 Id=1 → id=1 → 403，依 HT-25 紀錄） | UX-05 |
| 8 | 解說文字與資訊密度 | 待改善 | 40 段長說明拆成短說明＋「更多說明」。步驟由 135 個增為 143 個，原因是新增了情境；超過 60 字的說明由 28 個降為 0 個，最長由 139 字降為 55 字。變化最多列 4 項，其餘收合。驗證細節收成一行摘要，可以展開 | `test_every_explanation_is_short`、UX-01 |

## 3. 量測（同一工具 `scripts/ux_capture.py`，before 與 after）

| 項目 | 改版前 | 改版後 |
|---|---|---|
| 桌面控制列頂端（物件參考／MVC／Model Binding／EF） | 540／621／621／540px | 398／456／488／398px |
| 桌面說明頂端 | 621–702px | 479–569px |
| 手機說明頂端（request-flow） | 846px（第一屏外） | 601px |
| 手機說明頂端（其他三個實驗） | 617–818px | 485–652px |
| 說明超過 60 字 | 28 步 | 0 步 |
| 說明最長 | 139 字 | 55 字 |

截圖都只留在本機（R1-D4，不提交）：
- `reports/evidence/phase5.5r/before/` 與 `after/`：4 個實驗 × 桌面／手機 × 淺色／深色 × 第 1 步／中間一步。
- 操作影片：`reports/evidence/phase5.5/vd-operation-desktop.webm`、`vd-operation-mobile.webm`（VD-14 產生）。

## 4. 實作

**資料（schema_version 仍為 1，新鍵都是選填）**
- 實驗加 `view`：memory、flow、binding、ef。未寫時依面板推定。
- 流向類步驟加 `stage` 與 `carry`。
- Model Binding 情境加 `binding`：路由值與 Action 參數。
- 8 個 YAML 都加了 `view`。request-flow 與 crud-prg 加了 `stage`／`carry`。
- model-binding 新增 `route-vs-form` 情境，並新增 Controller-Edit 程式碼。

**編譯器 `scripts/experiments.py`**
- 每步產生 `diff`（之前 → 之後）。
- 實體有「資料庫中的值」與「上一個狀態」。
- 流向類有 `stage`、`from`、`phase`、`carry`。
- Model Binding 依 MVC 5 DefaultModelBinder 的順序（表單 → 路由 → 查詢字串，不分大小寫）推導每個值的狀態。
- 驗證規則不變：編譯證據＋至少一項執行比對。

**頁面與前端**
- `scripts/debugger_pages.py` 依檢視輸出版面。
- `templates/assets/debugger.js` 重寫（SVG 箭頭，只用 textContent），`style.css` §16 也重寫。

## 5. 測試

| 測試 | 結果 |
|---|---|
| unittest | 197 OK（原 181＋新增 16：`tests/test_phase55r_57r.py`） |
| validate（preview／正式站） | PASS 0／0 |
| site_browser_test | 25/25 |
| feature_browser_test | 43/43：VD-01～14、KG-01～17、UX-01～12 |
| dotnet test（backend） | 34/34 |

**測試的調整（要求沒有降低）**
- 桌面的範圍滑桿改為步驟按鈕列，所以跳步改用使用者看得到的控制項：桌面點步驟按鈕，手機用滑桿。
- 面板依檢視排版，順序和宣告不同，比對改為集合相等。仍然要求「只顯示宣告的面板」。
- VD-08 只量看得到的按鈕。桌面的步驟按鈕在手機上是隱藏的，所以不列入量測。

**新增的使用者情境測試**（`scripts/ux_scenario_test.py`）
- UX-01～06 屬於 Visual Debugger，UX-10～12 為共用。
- 這些測試發現並修正了兩個問題：
  - 手機控制列被推出畫面。
  - 圖譜名稱在手機上無法點擊（見 5.7R 報告）。

## 6. 本機預覽

```
python scripts/build.py --mode preview
python -m http.server 8000 --directory build/preview
```

開啟 http://localhost:8000/lab.html。正式站版本：`python scripts/build.py` 後改用 `--directory docs`。

## 7. 限制與待使用者判斷

- 流向圖與參考箭頭是**簡化的概念模型**，不是 CLR 的實際記憶體配置。頁面上有註明。
- crud-prg 使用流向檢視，但它的重點是 PRG。使用者如果認為 CRUD 應該改用其他呈現方式，需要另外決定。
- 第二次人工驗收的 8 個項目都由使用者判定。
