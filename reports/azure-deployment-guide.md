# ARCHITECT API 部署指南（Azure App Service）

適用：`backend/Architect.Api` → 既有 App Service `architect-api`（資源群組 `rg-architect`）。不建立新資源、不升級方案。

- 實際網址（Default Hostname）：https://architect-api-ejfnd3aqe3ayhxhg.eastasia-01.azurewebsites.net
  （不是 `architect-api.azurewebsites.net`；以 `az webapp show --query defaultHostName` 為準）

## 1. 前置條件

- .NET SDK 10（實測 10.0.201）
- Azure CLI（實測 2.94.1，`winget install Microsoft.AzureCLI`）
- 在自己的終端機執行 `az login`，選擇 Azure for Students 訂閱。不要把密碼或 Token 貼給任何人或工具。

## 2. 建置與測試

```powershell
dotnet restore backend
dotnet build backend -c Release
dotnet test backend -c Release --no-build
dotnet publish backend/Architect.Api -c Release -o build/api-publish
Remove-Item build/api-publish/appsettings.Development.json, build/api-publish/*.pdb
```

打包時 zip 內的路徑必須用 `/`，而且檔案放在根目錄，不能多包一層資料夾。Windows PowerShell 5 的 `Compress-Archive` 會寫成 `\`，所以改用 Python 打包：

```powershell
.venv\Scripts\python -c "import zipfile,pathlib; r=pathlib.Path('build/api-publish'); z=zipfile.ZipFile('build/architect-api.zip','w',zipfile.ZIP_DEFLATED); [z.write(f,f.relative_to(r).as_posix()) for f in sorted(r.rglob('*')) if f.is_file()]; z.close()"
```

`build/` 已被 gitignore，發布產物不進 Git。

## 3. 部署

```powershell
az webapp deploy -g rg-architect -n architect-api --src-path build/architect-api.zip --type zip --restart true --track-status true
```

成功時狀態為 `RuntimeSuccessful`。啟動命令留空即可：平台會自動找 `Architect.Api.runtimeconfig.json`。

## 4. 部署後驗證

```powershell
$H = "https://$(az webapp show -g rg-architect -n architect-api --query defaultHostName -o tsv)"
curl.exe -s "$H/api/health"                      # {"status":"healthy","service":"ARCHITECT API"}
curl.exe -s -o NUL -w "%{http_code}" "$H/api/diagnostics/database"   # 404（診斷關閉）
```

`/api/health` 不連資料庫。不要用排程或監控服務頻繁呼叫資料庫相關端點：F1 每天只有 60 分鐘 CPU，而 Serverless 資料庫被喚醒就會消耗免費額度。

## 5. 資料庫連線診斷（需要時才開，用完立刻關）

診斷端點 `GET /api/diagnostics/database` 平常一律回 404。只有同時符合以下兩個條件才會執行 `SELECT 1, USER_NAME()`：

1. App Service 設定 `Diagnostics__DatabaseCheckEnabled=true`
2. 有 `Diagnostics__AccessKey`（至少 32 字元），而且請求帶相同的 `X-Diagnostics-Key` 標頭

回應只包含 `database`、`select1`、`expectedIdentity`（資料庫使用者是否為 `architect-api`）、`elapsedMilliseconds`、`cached`。結果快取 30 秒。

建議流程（金鑰只存在變數中，不顯示、不寫檔，結束時一定刪除設定）：

```powershell
$b = New-Object byte[] 48; [Security.Cryptography.RandomNumberGenerator]::Fill($b); $key = [Convert]::ToHexString($b)
try {
  az webapp config appsettings set -g rg-architect -n architect-api --settings "Diagnostics__DatabaseCheckEnabled=true" "Diagnostics__AccessKey=$key" -o none
  # 設定變更會重新啟動 App，約 30～60 秒後才生效（之前仍回 404）
  Invoke-WebRequest "$H/api/diagnostics/database" -Headers @{ 'X-Diagnostics-Key' = $key } -TimeoutSec 150 -SkipHttpErrorCheck
  # 回 503 而且耗時約 40 秒以上，通常是 Serverless 正在恢復：等 35 秒以上再試一次
}
finally {
  az webapp config appsettings delete -g rg-architect -n architect-api --setting-names Diagnostics__DatabaseCheckEnabled Diagnostics__AccessKey -o none
  Remove-Variable key
}
```

## 6. 查看伺服器日誌

已開啟免費的檔案系統容器日誌（`az webapp log config --docker-container-logging filesystem`，保留 3 天、上限 100 MB）。

```powershell
az webapp log download -g rg-architect -n architect-api --log-file logs.zip
```

應用程式的輸出在 `LogFiles/*_default_docker.log`。錯誤細節只寫在這裡，不會回傳給呼叫端。下載的日誌含伺服器名稱與追蹤 ID，不要提交到 Git。

## 7. 常見問題

| 症狀 | 原因 | 處理 |
|---|---|---|
| 診斷回 503，日誌出現 `NotSupportedException: Globalization Invariant Mode is not supported` | csproj 開了 `InvariantGlobalization`，SqlClient 不支援 | 不要開；已有測試 `Api_does_not_enable_invariant_globalization` 防範 |
| 503，約 40 秒，日誌為 `Database 'architect-db' ... is not currently available` | Serverless 自動暫停後正在恢復 | 等 30～60 秒重試；前端要顯示「資料庫喚醒中」 |
| 503，日誌為 Login failed／token 相關錯誤 | MI 未啟用、資料庫沒有 `architect-api` 使用者，或連線字串的 Authentication 設定錯誤 | 檢查 `az webapp identity show` 與 `sys.database_principals` |
| 503，日誌為 `Client with IP address ... is not allowed` | 輸出 IP 不在 SQL 防火牆規則中 | 比對 `outboundIpAddresses` 與防火牆規則；不要直接開放全部 IP |
| 改了設定卻仍回 404 | App 正在重新啟動 | 等 30～60 秒 |

## 8. 不做的事

- 不建立新的 App Service、SQL、方案，也不升級 F1 或開 Always On。
- 不授予 `architect-api` db_owner 或 DDL 權限；Migration 用另一個身分（見 azure-architecture.md §6）。
- 不把連線字串、金鑰、Token、下載的日誌或 publish 產物提交到 Git。
- 不在 App Service 啟動時自動執行 EF Core Migration。
