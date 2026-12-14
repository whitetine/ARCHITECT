# Azure SQL 防火牆安全性檢查與變更計畫

- 日期：2026-12-14
- 方式：全部使用唯讀 Azure CLI 指令（`az webapp show`、`az sql server firewall-rule list`、`az resource list`、`az webapp config appsettings list`，只檢查設定值是否包含 architect-sql，不輸出值）。
- 狀態：**只有計畫，沒有任何變更**。沒有新增或刪除規則；`AllowAllWindowsAzureIps` 仍保留，等你核准。

## 1. 實際狀態

| 項目 | 實際查詢結果 |
|---|---|
| architect-api `outboundIpAddresses` | 13 個（不重複） |
| architect-api `possibleOutboundIpAddresses` | 31 個（不重複），完整包含上面的 13 個 |
| SQL 防火牆規則 | 15 條：13 條 `architect-api-*`、`AllowAllWindowsAzureIps`（0.0.0.0）、1 條使用者本機 IP（Query Editor 建立） |
| `architect-api-*` 對應 | 13 條都是單一 IP，**完全等於**目前的 13 個 outbound IP；沒有多餘或過期的規則 |
| possible 中沒有規則的 IP | **18 個** |
| SQL Server 驗證 | 只允許 Microsoft Entra（`azureAdOnlyAuthentication = true`），最低 TLS 1.2 |
| 連線原則 | Default（Azure 內部用 Redirect，外部用 Proxy） |

數字與 Phase 5.1B 報告一致（13 個 outbound、31 個 possible）。實際的 18 個 IP 存在本機 scratchpad，沒有寫進公開倉庫；套用前會重新查詢。

## 2. 依賴 AllowAllWindowsAzureIps 的可能性

| 資源（同一訂閱） | 結果 |
|---|---|
| 另一個資源群組中的 App Service（1 個） | 設定與連線字串都**沒有**引用 architect-sql 或 architect-db |
| 另一台 SQL Server（1 台） | 與 architect-sql 無關（各自的伺服器） |
| 虛擬機器（3 台） | 都是已解除配置（deallocated）。無法從外部得知其中的程式是否連 architect-sql；目前沒有在執行 |
| architect-sql 上的資料庫 | 只有 architect-db（另有 master） |

**風險說明：**
- `AllowAllWindowsAzureIps` 允許**任何** Azure 訂閱（包含別人的）中的服務，在網路層連到 architect-sql。
- 因為伺服器只接受 Entra 驗證，攻擊者仍需要有效的 Entra 身分，所以這是「縱深防禦」的缺口，不是立即可用的漏洞。

## 3. 選項比較

| 選項 | 做法 | 優點 | 缺點與風險 | 費用 |
|---|---|---|---|---|
| A（建議） | 先為 18 個 possible IP 補上規則（共 31 條 `architect-api-*`），確認可連線後再移除 `AllowAllWindowsAzureIps` | 涵蓋平台可能使用的所有輸出 IP；只開放本 App Service 會用到的 IP | possible IP 可能隨方案或平台調整而變（例如改變定價層、重建 App）；需要定期比對（可寫成唯讀檢查腳本） | 免費 |
| B | 只保留 13 條，移除 AllowAll | 規則最少 | 平台換用其他 possible IP 時 API 會連不上（資料庫功能中斷） | 免費 |
| C | 維持現狀 | 不會中斷 | 縱深防禦缺口持續存在 | 免費 |
| 不採用 | 固定 IP、NAT Gateway、Private Endpoint、VNet 整合 | — | 需要付費或 F1 不支援 | 付費／不支援 |

注意：這些 IP 是 App Service 部署單位（stamp）共用的，其他客戶的 App 也可能使用。所以 IP 規則只能縮小範圍，不能保證「只有我們的 App」。真正的身分保證仍來自 Entra 驗證與 `architect-api` 的最小權限。

## 4. 選項 A 的變更步驟（需要你核准後才執行）

1. **變更前紀錄（唯讀）：** 匯出目前 15 條規則到本機檔案（作為復原依據，不提交）。
2. **新增 18 條規則：** 用 `az sql server firewall-rule create`，名稱 `architect-api-<ip>`，起訖相同。只新增，不修改既有規則。
3. **確認：** 再次唯讀比對，31 個 possible IP 都有規則。
4. **連線測試（移除前）：** 依 Phase 5.1B 的流程暫時開啟受保護的診斷端點，確認 `select1: true`、`expectedIdentity: true`，然後立刻刪除臨時設定。
5. **移除 `AllowAllWindowsAzureIps`：** `az sql server firewall-rule delete -n AllowAllWindowsAzureIps`。
   - 也可以在入口網站的網路設定取消「允許 Azure 服務和資源存取此伺服器」。
6. **連線測試（移除後）：** 重複步驟 4。
   - App Service 的不同執行個體可能使用不同 IP，所以分別在重新啟動前、後各測一次。
   - 留意 Serverless 喚醒：第一次 503 是正常的，約 40 秒後重試。
7. **觀察：** 一週內每天以唯讀指令比對 outbound IP 與規則，不會喚醒資料庫。

## 5. 失敗時的復原

| 症狀 | 判斷 | 復原 |
|---|---|---|
| 步驟 6 診斷回 503，伺服器日誌出現 `Client with IP address ... is not allowed to access the server`（錯誤 40615） | 有輸出 IP 沒被涵蓋 | 立即重新建立 `AllowAllWindowsAzureIps`（起訖 0.0.0.0）。這條指令可隨時執行，約 1 分鐘內生效。再查出缺少的 IP 補上規則 |
| 503，日誌是 Login failed 或 Token 錯誤 | 與防火牆無關（身分問題） | 不要動防火牆；檢查 Managed Identity 與資料庫使用者 |
| 503，約 40 秒，「database is not currently available」 | Serverless 喚醒中 | 等待後重試 |

- 復原指令：`az sql server firewall-rule create -g rg-architect -s architect-sql -n AllowAllWindowsAzureIps --start-ip-address 0.0.0.0 --end-ip-address 0.0.0.0`。
- **使用者本機 IP 規則**：Query Editor 建立的。你的 IP 變動時會失效，不影響 API。建議在不需要從本機連線時刪除，需要時再加（需你核准）。

## 6. 其他網路建議（都需核准，都免費）

- **定期唯讀檢查**：寫一個只執行 `az webapp show` 與 `az sql server firewall-rule list` 的腳本，比對差異並輸出報告。不連資料庫、不改設定。
- **最低 TLS 1.2**：SQL 與 App Service 都已設定，維持即可。
- **公用網路存取**：目前為 Enabled，這是 App Service F1 能連線的必要條件（F1 沒有 VNet 整合），因此維持。

## 7. 2026-12-14 重新查詢（Phase 5.5／5.7，決策 D3）

只執行唯讀指令（`az webapp show`、`az sql server firewall-rule list`），沒有新增、修改或刪除任何規則；`az sql db show` 讀到資料庫狀態為 **Paused**，查詢設定不會喚醒資料庫。

| 項目 | 2026-12-14 結果 | 與 §1 比較 |
|---|---|---|
| `outboundIpAddresses` | 13 個 | 相同；13 個都已有 `architect-api-*` 規則 |
| `possibleOutboundIpAddresses` | 31 個，完整包含上面 13 個 | 相同 |
| possible 中沒有規則的 IP | 18 個 | 相同（清單與上次一致，未寫入倉庫） |
| 規則中不在 possible 的 IP | 0 個 | 沒有多餘的 `architect-api-*` 規則 |
| 其他規則 | `AllowAllWindowsAzureIps`、1 條 Query Editor 建立的本機 IP 規則 | 相同 |

結論：差異沒有變化，§4 的選項 A 步驟與 §5 的復原方式仍然適用。執行前會再查詢一次，以當下的 18 個 IP 為準。

**選項 A 的指令範本（未執行，需你核准）**

```powershell
# 1. 變更前備份（唯讀，輸出到本機，不提交）
az sql server firewall-rule list -g rg-architect -s architect-sql -o json > firewall-before.json
# 2. 為每個「possible 但沒有規則」的 IP 新增規則（只新增）
$possible = (az webapp show -g rg-architect -n architect-api --query possibleOutboundIpAddresses -o tsv).Split(",")
$existing = az sql server firewall-rule list -g rg-architect -s architect-sql --query "[].startIpAddress" -o tsv
foreach ($ip in $possible | Where-Object { $_ -notin $existing }) {
  az sql server firewall-rule create -g rg-architect -s architect-sql -n ("architect-api-" + $ip.Replace(".", "-")) --start-ip-address $ip --end-ip-address $ip
}
# 3～4. 唯讀比對與連線測試（§4）通過後，才移除 AllowAllWindowsAzureIps
az sql server firewall-rule delete -g rg-architect -s architect-sql -n AllowAllWindowsAzureIps
```

**復原**：`az sql server firewall-rule create -g rg-architect -s architect-sql -n AllowAllWindowsAzureIps --start-ip-address 0.0.0.0 --end-ip-address 0.0.0.0`。新增的 18 條規則只是多開放本 App Service 可能使用的 IP，若要撤回，用 `firewall-before.json` 比對後逐條 `az sql server firewall-rule delete`。

## 8. 自動暫停延遲（2026-12-14，決策 D4）

| 來源 | 內容 |
|---|---|
| 資源設定（`az sql db show`，唯讀） | `autoPauseDelay: 60`、`useFreeLimit: true`、`freeLimitExhaustionBehavior: AutoPause`、GP_S_Gen5_2、最小 0.5 vCore、狀態 Paused |
| Microsoft Learn「Azure SQL Database free tier」（頁面更新 2026-11-18） | 「The free tier databases automatically pause after 15 minutes of inactivity.」「The auto-pause delay is fixed and can't be changed」 |
| Microsoft Learn「Serverless compute tier」（頁面更新 2026-10-19） | 一般 Serverless（General Purpose）的延遲可設定：最小 15 分鐘、最大 10,080 分鐘、預設 60 分鐘 |

判斷：

- 資源回報的 60 分鐘，是一般 Serverless 的預設值；免費方案文件明確說延遲**固定為 15 分鐘、不能變更**。兩份文件適用範圍不同，對免費資料庫以免費方案文件為準。
- 只靠唯讀設定無法證明實際是 15 還是 60 分鐘。要證實需要觀察一次「喚醒 → 閒置 → 暫停」的時間，而喚醒會消耗免費額度，本階段不做。
- **不提出變更**：文件說這個值不能變更；用 `az sql db update --auto-pause-delay` 嘗試修改，可能被拒絕，也可能讓資料庫脫離免費方案設定，風險與效益不相稱。也不升級方案、不新增資源。
- 成本估算維持保守：以 60 分鐘計算每次喚醒的成本（約 1,800 vCore 秒）。若之後在正常使用中（例如第一個會員功能上線後）從活動紀錄觀察到實際暫停時間是 15 分鐘，再把估算改為約 1/4。
- 觀察方法（之後、唯讀）：`az monitor activity-log list` 或資料庫的「暫停／恢復」事件時間，比對最後一次連線時間。不為了觀察而刻意喚醒資料庫。
