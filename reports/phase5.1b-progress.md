# Phase 5.1B 進度：後端基礎建設與 Azure SQL 連線驗證

每完成一個主要工作就更新本檔，避免中斷後重複工作。

## 0. 起始狀態（2026-12-14）

- Git：工作區乾淨；本地與遠端都有 `main`、`develop`，兩者都在 `924a613`（tag `v1.0.0-beta`）。已切換到 `develop`。
- 不存在 V2.0 架構規格、Phase 5.0 報告，也沒有 Supabase／IndexedDB 方案文件：Phase 5.0 尚未進行。依指示不做前端重構。
- 本機 .NET SDK：9.0.312、10.0.201；Runtime：Microsoft.AspNetCore.App 10.0.5、Microsoft.NETCore.App 10.0.5。
- 本機原本未安裝 Azure CLI；以 winget 安裝 Azure CLI 2.94.1（`C:\Program Files\Microsoft SDKs\Azure\CLI2\wbin\az.cmd`，Git Bash 的 PATH 尚未包含，需重開終端機或用完整路徑）。尚未登入。

## 工作清單（2026-12-14 全部完成）

- [x] Azure CLI 2.94.1 已安裝；使用者完成 `az login`（Azure for Students）
- [x] 唯讀檢查 Azure 資源：實際網址 architect-api-ejfnd3aqe3ayhxhg.eastasia-01.azurewebsites.net；F1；MI SystemAssigned；連線字串用 MI 且沒有密碼；防火牆 15 條（13 條 architect-api-* 完整對應 13 個 outbound IP）
- [x] backend/：build 0 警告、test 24/24、publish
- [x] SqlClient 6.1.8 內建 Azure.Identity，雲端實測可用 Managed Identity
- [x] 部署 3 次，都是 RuntimeSuccessful；/api/health 200
- [x] 診斷：第 1 次 500（未攔到的例外）→ 第 2 次 503，日誌顯示 InvariantGlobalization 不支援 → 第 3 次喚醒後 SELECT 1 成功，資料庫使用者為 architect-api
- [x] 每次診斷後都刪除臨時設定，診斷端點回 404；日誌洩漏掃描 0 筆
- [x] 文件：azure-architecture、azure-deployment-guide、phase5.1b-report；更新 AGENTS／README／decisions／log
- [x] commit 並 push develop（不合併 main）
