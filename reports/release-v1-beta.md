# ARCHITECT V1.0 Beta：首次公開發布報告

- 日期：2026-12-12（Asia/Taipei）
- Repository：https://github.com/whitetine/ARCHITECT
- GitHub Pages：https://whitetine.github.io/ARCHITECT/（main 分支 `/docs`）
- Tag：`v1.0.0-beta`；分支：`main`（穩定版）、`develop`（日常開發）
- 決策：decisions.md R1-D1～R1-D8

## 1. 書本下方灰色承托線

| | 修改前 | 修改後 |
|---|---|---|
| 來源 | `templates/assets/style.css` 的 `.book-item::after`（4px 灰色書架層板，同一列相連），加上 `--shelf`、`--shelf-shadow` 變數 | 刪除這條規則與兩個變數 |
| 外觀 | 每列書本底部有一條橫跨整列的灰線 | 灰線消失，書本只保留自身的地面陰影（`.book-toggle::before`）；版面、間距、翻書行為不變 |

比較圖（淺色與深色桌面）：`reports/evidence/release-v1/public/shelf-line-before-after.png`。我在桌面淺色、桌面深色、手機淺色、MVC 書攤開（深色）四種狀態下逐張看過截圖，只有灰線消失。

## 2. 發布內容

- 經使用者批次核准，**37 篇** reviewed 文章改為 published：17 篇課程（O01–O05、W01–W02、M01–M06、D01、C01、P01–P02），20 篇概念頁。
- 正式站共 43 頁，搜尋索引收錄 37 篇。
- 已發布文章只引用 absorbed 來源。
- 保留不變的標示：
  - 程式碼驗證狀態（已驗證、依官方文件的示意、不可單獨執行的片段、尚未驗證）
  - MVC 5／.NET Framework 4.8／EF6 版本標示
  - 教學模擬與真實執行的差異
  - 安全警告（模擬使用者不可用於正式環境、CSRF、overposting）
  - 來源引用

## 3. 驗證結果

| 項目 | 結果 |
|---|---|
| `python -m unittest discover -s tests -t tests` | 120 OK |
| `scripts/validate.py --site build/preview` | PASS（0 錯誤、0 警告） |
| `scripts/site_browser_test.py`（Chromium，本機 docs/ 與 build/preview） | PASS 25/25 |
| ST-21 正式站 | 43 頁；`.nojekyll` 存在；lessons 等於 37 篇已發布 ID；未發布內容外洩 0；書內章節連結 17；第 2 冊第 1 章 → W01；搜尋「Model Binding」12 筆；知識庫 37；學習路線 17 |
| 公開網址線上驗收（Chromium，`reports/evidence/release-v1-live.json`） | PASS 10/10 |
| GitHub Pages build | `built` |

線上驗收項目：

| ID | 檢查 | 結果 |
|---|---|---|
| LV-01 | 首頁 | HTTP 200、production、無 noindex、無草稿橫幅、5 冊書 |
| LV-02 | 移入第 3 冊 | 完整攤開，6 個章節連結 M01–M06 |
| LV-03 | 點章節 | 前往 lessons/M04.html，標題「Controller 深入」 |
| LV-04 | 深層網址重新整理 | 200，8 個程式碼區塊，顯示「已驗證」 |
| LV-05 | 搜尋「Model Binding」 | 12 筆；按 Enter 開啟 K-model-binding |
| LV-06 | `search.html?q=DbContext` | 14 筆 |
| LV-07 | 其他頁面與資源 | 全部 200；知識庫 37、學習路線 17、實驗室標示「規劃中」 |
| LV-08 | 主題 | 切換深色後跨頁保留；系統深色時預設深色 |
| LV-09 | 手機觸控 | 可翻開，水平溢出 0px，第 1 章 → O01 |
| LV-10 | Console | 沒有錯誤 |

## 4. 隱私與安全檢查

- 預定提交的 309 個檔案（以 `git add --dry-run` 確認）：
  - **個人資訊：** 搜尋使用者名稱、個人信箱、`C:\Users` 等本機路徑，0 筆。
  - **祕密：** 沒有。只出現 .NET 組件的 PublicKeyToken 與教學用的 `__RequestVerificationToken` 佔位字串，兩者都不是祕密。
  - **連線字串：** 只有 LocalDB 與 Integrated Security，不含帳號密碼。
  - **檔案大小：** 沒有超過 500KB 的檔案。唯一的圖片是承托線比較圖。
- **排除在外：**
  - raw/、.venv/、build/（含 preview）
  - `__pycache__`、.vs/、bin/obj/packages
  - *.mdf/*.ldf（含 LocalDB PRJTODO.MDF，沒有動過）
  - .env 與機密設定
  - 測試截圖與影片（R1-D4）
- **Commit 作者：** whitetine，使用 GitHub noreply 信箱，只設定在本專案的 repo-local config。
- **未授權素材：** 沒有提交。license 為 unknown 的來源只有自撰摘要。

## 5. 已發布與未完成的功能

**已發布：**
- 首頁學習路線與五冊互動書本
- 章節頁與前後導覽
- 全文搜尋（bigram 索引）
- 程式碼區塊與複製按鈕
- 來源頁、知識庫、學習路線
- 手機版導覽
- 深淺色主題
- 程式碼驗證標示

**未完成，網站上標示「規劃中」（Phase 5，尚未開始）：**
- MVC Request Flow 動畫
- Model Binding 視覺化
- 測驗與學習進度
- 知識關聯圖
- 封裝與多型沙盒、類別實例化模擬、CRUD 模擬
- P2 的重構比較、架構比較工具、可列印筆記

**已知限制：**
- **EF6 工作流程：** Database First（EDMX）與 Code First Migrations 未實際驗證；課堂採用哪一種要等 S05 取得後才能決定。
- **IDE：** VS2019 未測，實際驗證環境為 VS2022 / MSBuild 17.14。
- **程式碼區塊：** 部分區塊標示為示意或尚未驗證，網站上逐區塊顯示。JavaScript AJAX 範例只同步，未在瀏覽器執行。
- **瀏覽器：** 只測了 Chromium，Firefox 與 WebKit 未驗證；沒有做螢幕閱讀器實測。
- **來源：** S01、S03、S05 為 blocked，MS08、MS14 為 pending，已發布文章都沒有引用它們。
- **授權：** 本專案自撰內容的授權尚未決定。

## 6. 之後如何更新網站

1. 在 `develop` 分支修改 wiki/、templates/、scripts/。
2. 執行 `build.py --mode preview` 與 `build.py`（docs/ 只能由 build.py 產生）。
3. 執行 validate、unittest、site_browser_test，全部通過。
4. 新文章須經使用者批次核准才能改為 published，並在 `tests/test_phase2_rules.py` 的 `APPROVED_BATCHES` 記錄。
5. 合併到 `main`，然後 push（不使用 force push）。GitHub Pages 會自動重建。
6. 到 https://whitetine.github.io/ARCHITECT/ 確認實際內容。發布新版本時建立新的 annotated tag。

詳細指令見 README.md 的「部署」一節。
