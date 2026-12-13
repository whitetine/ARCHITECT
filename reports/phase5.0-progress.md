# Phase 5.0 與 5.1C 進度

每完成一個主要工作就更新本檔，避免中斷後重複工作。

## 0. 起始狀態（2026-12-14）

- Git：在 `develop`，與 origin 同步，HEAD 為 `06fc67c`，工作區乾淨。main 與 GitHub Pages 維持 V1.0 Beta（`924a613`）。
- 基準：重新建置後 docs/ 沒有差異（以 Git 中的 docs/ 為正式站基準）。預覽站基準複製到 `build/baseline-preview/`（不進 Git）。

## 工作清單

- [x] A1 多章節 registry `wiki/chapters.yaml`（CH08；冊的資料從 build.py 的 JOURNEY 逐字搬入）＋ `wikilib.load_curriculum` 合併各章
- [x] A2 build 由 registry 產生冊；正式站只呈現 published 章節。重新建置後 docs/ 沒有任何差異，預覽站與基準逐檔相同
- [x] A3 validate：CHAP_* 規則（ID、編號、前綴、curriculum 位置、track 重複、冊的 track、顏色、已發布文章所屬章節）
- [x] A4 測試 `tests/test_phase5_chapters.py`（19 項）：虛構 CH99 只在暫存複本建置；draft 章節不外洩
- [x] A5 前端：unittest 139 OK、validate PASS 0/0、site_browser_test 25/25（ST-24／25 改用 load_curriculum 計算預期章節）
- [x] B1 Azure 唯讀：outbound 13、possible 31、architect-api-* 13 條全部對應 outbound；possible 中有 18 個沒有規則；訂閱內另有一個 App Service、一個 SQL Server、3 台已解除配置的 VM，都沒有引用 architect-sql
- [x] B2 本機 Entra（Active Directory Default）連線成功，但登入身分是資料庫管理員（dbo）。architect-api 只有 CONNECT；0 張使用者資料表；全文檢索已安裝且支援繁體中文（1028）
- [x] B3 EF Core 實體 14 張、Migration `InitialSchema`、SQL script（含 rollback）、Runtime 角色腳本、刪除使用者腳本；LocalDB 整合測試 10 項通過（測試抓到 0002 腳本的 EXEC 語法錯誤並修正）；後端共 34 項通過
- [x] B4 `.github/workflows/backend-ci.yml`；本機驗證 has-pending-model-changes 與 script 一致性
- [x] C 報告 8 份；更新 AGENTS、README、decisions、log；GitHub Actions Backend CI（92e20af）成功
- [x] D commit／push develop（中間提交 92e20af；文件提交見 git log）
