# Phase 5.1B 報告：後端基礎建設與 Azure SQL 實際連線驗證

- 日期：2026-12-14（Asia/Taipei）
- 分支：`develop`（沒有合併 main；GitHub Pages 沒有更新，最新建置仍是 `924a613`）
- 結果：**部署成功，資料庫連線驗證通過**（Managed Identity → Azure SQL，`SELECT 1` 成功，資料庫使用者為 `architect-api`）
- 證據：`reports/evidence/phase5.1b-azure.json`
- 決策：decisions.md P51B-D1～P51B-D10

## 1. Azure 資源實際狀態

以下用唯讀的 az 指令確認；agent 沒有建立任何資源。

| 資源 | 實際狀態 |
|---|---|
| 訂閱 | Azure for Students（Enabled，預設） |
| App Service | `architect-api`：Linux、`DOTNETCORE\|10.0`、East Asia、Running、HTTPS Only 開、最低 TLS 1.2、FTPS Only、Always On 關 |
| App Service 方案 | `ASP-rgarchitect-a734`：F1（Free） |
| 實際網址 | **https://architect-api-ejfnd3aqe3ayhxhg.eastasia-01.azurewebsites.net**（不是 `architect-api.azurewebsites.net`） |
| Managed Identity | SystemAssigned，有 principalId |
| App 設定 | 原有 `ConnectionStrings__DefaultConnection`。不顯示值，只檢查內容：含 `Authentication=Active Directory Managed Identity`、`Encrypt=True`，指向 architect-sql／architect-db，沒有密碼。開日誌時平台自動加入 `WEBSITE_HTTPLOGGING_RETENTION_DAYS` |
| SQL Server | `architect-sql.database.windows.net`：只允許 Entra 驗證（azureAdOnlyAuthentication = true）、最低 TLS 1.2、公用網路存取開啟 |
| SQL Database | `architect-db`：GP_S_Gen5_2（Serverless）、最小 0.5 vCore、自動暫停 60 分鐘、32 GB、useFreeLimit = true、額度用盡時 AutoPause；檢查時狀態為 Paused |
| 防火牆 | 共 15 條：13 條 `architect-api-*`（完整對應目前 13 個 outboundIpAddresses）、使用者本機 IP 一條（IP 不寫入報告）、`AllowAllWindowsAzureIps`。沒有新增、修改或刪除任何規則 |

## 2. SDK 與套件版本

| 項目 | 版本 |
|---|---|
| .NET SDK（本機） | 10.0.201（另有 9.0.312） |
| 本機 Runtime | Microsoft.NETCore.App／AspNetCore.App 10.0.5 |
| App Service 映像 | `appsvc/dotnetcore:10.0_20261209.2` |
| Microsoft.EntityFrameworkCore.SqlServer | 10.0.16 |
| Microsoft.Data.SqlClient | 6.1.8（明確指定，與 EF Core 10.0.16 的相依一致） |
| Azure.Identity／Azure.Core（間接） | 1.17.1／1.50.0 |
| Microsoft.Identity.Client（間接） | 4.84.2 |
| 測試 | xUnit 2.9.3、Microsoft.AspNetCore.Mvc.Testing 10.0.16、Microsoft.NET.Test.Sdk 17.14.1 |
| Azure CLI | 2.94.1 |
| Solution 格式 | `ARCHITECT.slnx`（.NET 10 SDK 的 `dotnet new sln` 預設產生，VS 2022 17.13 以上可開） |

**SqlClient 與 Managed Identity：**
- SqlClient 6.x 內建 Azure.Identity，所以 `Authentication=Active Directory Managed Identity` 不需要另外安裝套件。這點已經在雲端實際驗證。
- 從 7.x 起，Entra 驗證移到 `Microsoft.Data.SqlClient.Extensions.Azure`。日後升級到 7.x 必須一起加入這個套件。
- 已知弱點掃描（`dotnet list package --vulnerable --include-transitive`）：沒有發現。

## 3. 專案目錄

```text
backend/
  ARCHITECT.slnx
  Architect.Api/
    Controllers/HealthController.cs        GET /api/health（不連資料庫）
    Controllers/DiagnosticsController.cs   GET /api/diagnostics/database（預設 404）
    Services/SqlDatabaseProbe.cs           SqlClient 執行 SELECT 1, USER_NAME()
    Services/DiagnosticsOptions.cs、IDatabaseProbe.cs、CorsPolicies.cs
    DTOs/HealthResponse.cs、DatabaseCheckResponse.cs
    Data/ArchitectDbContext.cs             空的 EF Core 10 DbContext（沒有實體、沒有 Migration）
    Models/README.md                       保留給後續階段
    Program.cs、appsettings.json、appsettings.Development.json
  Architect.Tests/                         24 個 xUnit 測試
database/README.md、schema/、seed/         目前只有說明，沒有資料表
```

- **Migrations/：** 還沒建立，因為本階段不建立 Schema。第一次執行 `dotnet ef migrations add` 時才會產生。
- **教學範例：** `examples/mvc5/`（MVC 5／EF6）完整保留，和 `backend/` 不共用任何程式碼。

## 4. 已完成的 API 與安全設計

| 端點 | 行為 |
|---|---|
| `GET /api/health` | 200 `{"status":"healthy","service":"ARCHITECT API"}`；不連資料庫，不會喚醒 Serverless |
| `GET /api/diagnostics/database` | 預設 404。只有在設定開關開啟、有 ≥ 32 字元金鑰、而且請求帶相同的 `X-Diagnostics-Key` 時才執行；用固定時間比對金鑰；結果快取 30 秒；回應不含連線字串、伺服器名稱、使用者名稱或錯誤細節 |
| 其他路徑 | 404 |

**其他安全設計：**
- **錯誤處理：** 未處理的例外只回通用 ProblemDetails，細節寫進伺服器日誌。探測失敗一律回 503，不會冒出成 500。
- **標頭：**
  - `X-Content-Type-Options: nosniff`、`Referrer-Policy: no-referrer`、`Cache-Control: no-store`
  - 非 Development 環境開 HSTS
  - 移除 `Server: Kestrel`
- **CORS：** 正式環境只允許 `https://whitetine.github.io`（不含路徑），只開放 GET。Development 另外允許 `localhost:8000/8001`。沒有使用 AllowAnyOrigin。
- **連線字串：** 只從環境取得。`appsettings*.json` 不放任何秘密，由測試檢查。
- **連線逾時：** 若連線字串的 Connect Timeout 少於 60 秒，會提高到 60 秒，以容納 Serverless 從暫停恢復。

## 5. 測試結果

| 項目 | 結果 |
|---|---|
| `dotnet restore` | 成功 |
| `dotnet build -c Release`（TreatWarningsAsErrors） | 0 警告、0 錯誤 |
| `dotnet test` | **24/24 通過** |
| `dotnet publish` | 成功（framework-dependent、portable） |
| 本機以 Production 執行發布產物 | health 200、診斷 404、CORS 正確 |
| 網站測試（Python） | 沒有變更前端或 Wiki，本階段沒有重跑 |

24 個測試的內容：
- health 回應格式，且不呼叫資料庫
- 安全標頭、未知路徑 404
- CORS 允許與拒絕的來源、不允許 DELETE
- 診斷：關閉時、沒有金鑰、錯誤金鑰、金鑰太短都回 404；成功時的回應；失敗回 503 且不洩漏細節；快取避免重複查詢
- 設定檔不含秘密；CORS 來源沒有路徑；連線逾時調整
- 連線字串缺少或格式錯誤時安全失敗
- 不開 InvariantGlobalization

## 6. 部署結果

部署方式：`az webapp deploy --type zip`。共部署 3 次，每次狀態都是 `RuntimeSuccessful`。

| 次數 | 診斷結果 | 原因與處理 |
|---|---|---|
| 1 | HTTP 500（只回通用 ProblemDetails，沒有洩漏） | 探測只攔特定例外，`NotSupportedException` 沒被攔到 |
| 2 | 503（約 278 ms，之後每次 0～1 ms） | 改成攔所有例外，並開啟檔案系統容器日誌。日誌顯示 `System.NotSupportedException: Globalization Invariant Mode is not supported.`：我在 csproj 開了 `InvariantGlobalization`，SqlClient 不支援 |
| 3 | 第一次 503（44,562 ms），約 37 秒後重試 **200** | 移除該設定並加入防範測試。第一次的日誌是 `SqlException: Database 'architect-db' ... is not currently available`，也就是 Serverless 正從 Paused 恢復 |

第 3 次部署的發布檔 SHA-256 為 `fc5cfa5e…cca18`。

**最終公開驗證（HTTPS）：**
- `GET /api/health` → 200，內容正確
- HTTP → 301 轉到 HTTPS
- 診斷端點：不帶金鑰、帶隨機金鑰 → 都是 404
- 未知路徑 → 404
- 沒有 `Server` 標頭
- `Origin: https://whitetine.github.io` 時回 `Access-Control-Allow-Origin`
- 平台日誌：容器啟動探測成功（11～36 秒），沒有啟動錯誤
- GitHub Pages：200，最新建置仍是 `924a613`，沒有受影響

## 7. 資料庫連線驗證

| 檢查 | 結果 |
|---|---|
| Managed Identity 取得 SQL 用的 Entra Token | 成功（以 `architect-api` 身分登入） |
| `SELECT 1` | 成功：`select1: true` |
| 登入身分 | `USER_NAME()` = `architect-api`（只在伺服器日誌與 `expectedIdentity: true` 中呈現，不在回應中回傳名稱） |
| 不需要 SQL 帳號密碼 | 是：連線字串沒有密碼，伺服器也只允許 Entra 驗證 |
| 耗時 | 已喚醒時 1,806 ms；從暫停喚醒時第一次連線 44.6 秒後失敗 |

伺服器日誌的對應紀錄：`Database probe succeeded in 1806 ms as database user architect-api.`

## 8. 安全性與隱私檢查

- **臨時設定：** 每次診斷都用 try/finally 刪除 `Diagnostics__DatabaseCheckEnabled` 和 `Diagnostics__AccessKey`，三次都已確認刪除。目前只剩 `ConnectionStrings__DefaultConnection` 和 `WEBSITE_HTTPLOGGING_RETENTION_DAYS`。刪除後診斷端點回 404。
- **金鑰：** 用 `RandomNumberGenerator` 產生 96 個十六進位字元，只存在 PowerShell 變數中，沒有輸出、沒有寫檔、沒有進 Git。
- **下載的伺服器日誌：** 搜尋 `Authentication=Active`、JWT 開頭 `eyJ0eXAi`、`access_token`、`X-Diagnostics-Key`、`Diagnostics__AccessKey=`、`Password=`、個人信箱，全部 0 筆。日誌只存在本機 scratchpad，沒有提交。
- **SQL 權限：** agent 沒有授予 `architect-api` 任何角色。沒有 db_owner，也沒有 DDL。
- **防火牆：** 沒有新增、修改或刪除任何規則。
- **提交內容：** 沒有連線字串、Token、金鑰、Azure 帳號或本機路徑。`build/`（發布產物與 zip）已被 gitignore。
- **對設定的兩項變更（都是免費設定）：**
  - 部署程式碼。
  - 開啟檔案系統容器日誌（保留 3 天、上限 100 MB）。這是為了讓錯誤原因寫進伺服器日誌。

## 9. 免費方案限制與影響

| 項目 | 影響 |
|---|---|
| App Service F1 | 每日 60 分鐘 CPU；沒有 Always On，閒置後卸載，冷啟動實測 11～36 秒 |
| SQL Serverless | 自動暫停 60 分鐘；喚醒第一次連線可能失敗（實測 44.6 秒），前端要提示重試；免費額度用完時 AutoPause，不會收費但會停到下個月 |
| 已採取的對策 | health 不連資料庫；診斷要金鑰而且有快取；沒有排程或輪詢；連線逾時提高到 60 秒 |

## 10. 尚未完成與已知限制

- **防火牆收斂：** `AllowAllWindowsAzureIps` 仍保留，依指示沒有移除。移除前要確認沒有其他資源依賴它，並取得你的核准。另外 App Service 的 `possibleOutboundIpAddresses` 有 31 個，只有目前使用的 13 個有規則；平台若換用其他 IP，在移除 AllowAll 之後會連不上。
- **本機開發連 Azure SQL：** 使用 `Active Directory Default` 的方式還沒有設定也沒有驗證。需要在資料庫為開發者帳號建立使用者並授予最小權限。
- **資料庫結構：** 沒有 Schema、沒有 Migration，也還沒建立 Runtime 角色。
- **Migration 身分：** 尚未設計與建立。
- **會員系統、資料所有權 API、前端串接、六大功能：** 都沒有開始，依指示。
- **Phase 5.0：** 沒有 V2.0 前端規格或 Phase 5.0 報告，狀態為未開始。依指示沒有做前端重構。
- **CI：** GitHub Actions 尚未建立，後端測試目前只在本機執行。
- **HEAD 請求：** `/api/health` 只接受 GET，HEAD 回 405，不影響瀏覽器使用。

## 11. 下一階段建議（需你核准後才進行）

1. **防火牆收斂：** 檢查訂閱中是否有其他資源依賴 `AllowAllWindowsAzureIps`，再決定是否移除。可以考慮為 31 個 possible outbound IP 都建立規則，或改用其他網路方案（注意 F1 不支援 VNet 整合）。
2. **資料表與權限：** 設計第一批資料表（OwnerId、章節欄位），以 EF Core Migration 產生 idempotent script。建立 `app_runtime` 角色，只授予 `architect-api` 需要的資料操作權限。Migration 由另一個身分執行。
3. **會員系統：** 比較 ASP.NET Core Identity 與外部登入（Microsoft／GitHub）在 GitHub Pages 跨網域情境下的差異，包括 Cookie SameSite、Token 與 CSRF。
4. **CI：** 用 GitHub Actions 在 develop 跑 `dotnet test`；部署仍由人工觸發。
5. **前端：** 先完成 Phase 5.0 規格，再做 API 串接，並處理資料庫喚醒時的 503。
