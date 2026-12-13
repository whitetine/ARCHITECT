# Phase 5.1B 進度：後端基礎建設與 Azure SQL 連線驗證

每完成一個主要工作就更新本檔，避免中斷後重複工作。

## 0. 起始狀態（2026-12-14）

- Git：工作區乾淨；本地與遠端都有 `main`、`develop`，兩者都在 `924a613`（tag `v1.0.0-beta`）。已切換到 `develop`。
- 不存在 V2.0 架構規格、Phase 5.0 報告，也沒有 Supabase／IndexedDB 方案文件：Phase 5.0 尚未進行。依指示不做前端重構。
- 本機 .NET SDK：9.0.312、10.0.201；Runtime：Microsoft.AspNetCore.App 10.0.5、Microsoft.NETCore.App 10.0.5。
- 本機原本未安裝 Azure CLI；以 winget 安裝 Azure CLI 2.94.1（`C:\Program Files\Microsoft SDKs\Azure\CLI2\wbin\az.cmd`，Git Bash 的 PATH 尚未包含，需重開終端機或用完整路徑）。尚未登入。

## 工作清單

- [ ] 安裝 Azure CLI，由使用者執行 `az login`
- [ ] 唯讀檢查 Azure 資源（App Service、SQL、防火牆、Managed Identity、App Settings 名稱）
- [x] 建立 backend/（ARCHITECT.slnx、Architect.Api、Architect.Tests），restore／build（0 警告）／test 21/21／publish 成功；本機以 Production 執行 publish 產物，/api/health 200、診斷端點預設 404、CORS 只回 whitetine.github.io
- [x] 確認 SqlClient：EF Core SqlServer 10.0.16 依賴 Microsoft.Data.SqlClient 6.1.8，6.x 內建 Azure.Identity 1.17.1，不需要 Extensions.Azure；7.x 起 Entra 驗證移到 Microsoft.Data.SqlClient.Extensions.Azure（實際雲端驗證待部署）。已知弱點掃描：無
- [ ] publish 並部署到既有 architect-api
- [ ] 線上驗證 health 與 SELECT 1
- [ ] 限制或移除診斷端點，再部署一次
- [ ] 撰寫文件（architecture、deployment-guide、report），更新 AGENTS／README／decisions／log
- [ ] commit 並 push develop（不合併 main）
