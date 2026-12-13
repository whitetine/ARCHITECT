# ARCHITECT V2.0 架構規格：Azure 後端（Phase 5.1B 起）

本文件取代先前討論的 Supabase 或只用 IndexedDB 的方案（repo 內沒有那些方案的文件）。V2.0 的正式資料來源是 **Azure SQL Database + ASP.NET Core 10 Web API**。

## 1. 整體架構

```text
瀏覽器（GitHub Pages：https://whitetine.github.io/ARCHITECT/）
  │  公開教材：靜態 HTML／CSS／Vanilla JS，由 LLM Wiki（wiki/）建置，不經過後端
  │  個人資料（未來）：fetch() + CORS → HTTPS
  ▼
ASP.NET Core 10 Web API（Azure App Service：architect-api，Linux，F1）
  │  Microsoft.Data.SqlClient 6.1.x／EF Core 10
  │  Authentication=Active Directory Managed Identity（系統指派）
  ▼
Azure SQL Database（architect-sql／architect-db，Serverless，免費額度）
```

| 層 | 技術 | 職責 |
|---|---|---|
| 前端 | 現有靜態網站（GitHub Pages） | 公開教材、搜尋、互動書本；未來呼叫 API 讀寫個人資料 |
| 知識來源 | LLM Wiki（`wiki/`）+ `scripts/build.py` | 公開教材的**唯一**來源，不搬進資料庫 |
| 後端 | ASP.NET Core 10 Web API（`backend/`） | 驗證終端使用者、檢查資料所有權、存取資料庫 |
| 資料庫 | Azure SQL Database | 只存使用者相關資料（見 §4） |
| 教學範例 | `examples/mvc5/`（MVC 5／EF6） | 課程內容，與正式後端完全獨立，不共用程式碼或資料庫 |

## 2. 兩種 Authentication：不可混淆

| | 服務身分（已完成） | 終端使用者身分（尚未開始） |
|---|---|---|
| 問題 | 「這個 **App Service** 能不能連資料庫？」 | 「這個**讀者**是誰、能看誰的資料？」 |
| 機制 | App Service 系統指派 Managed Identity → Microsoft Entra 發 Token → SQL 對應 `CREATE USER [architect-api] FROM EXTERNAL PROVIDER` | 規劃中：ASP.NET Core Identity 或外部登入（Microsoft／GitHub 等），在會員階段再決定 |
| 秘密 | 無：沒有 SQL 帳號密碼；Token 由平台在執行時取得 | 密碼雜湊、Cookie／Token 簽章金鑰等，屬於會員階段 |
| 範圍 | 整個 API 共用一個資料庫身分 | 每個 request 一個使用者；API 須在每次查詢檢查 `OwnerId` |

Managed Identity 不能當作網站會員登入，也不能代表「某個讀者」。所有讀者的請求都用同一個資料庫身分執行，所以資料隔離必須由 API 的授權邏輯負責（§5）。

## 3. 設定分離

| 環境 | 連線字串來源 | 驗證方式 |
|---|---|---|
| Azure（Production） | App Service 設定 `ConnectionStrings__DefaultConnection` | `Authentication=Active Directory Managed Identity` |
| 本機開發 | .NET User Secrets 或環境變數 | `Authentication=Active Directory Default`（使用開發者在 Azure CLI／Visual Studio 登入的 Entra 帳號）；開發者帳號須另在資料庫建立使用者並授予最小權限（尚未設定，未驗證） |
| 測試（`Architect.Tests`） | 不連資料庫 | 以假探測物件取代 |

`appsettings*.json` 不放連線字串或金鑰，測試 `Committed_settings_contain_no_connection_strings_or_keys` 會檢查。Managed Identity 只存在於 Azure，本機無法使用。

## 4. Azure SQL 保存的資料（規劃）

- 使用者帳號與個人資料（會員階段）
- 私人 Snippets（Snippet Studio）
- 個人筆記、收藏資料夾、書籤
- 閱讀紀錄、學習進度
- 程式挑戰答題紀錄
- Architecture Playground 個人作品

**不存放**：公開教材全文、文章、搜尋索引（仍由 LLM Wiki 建置成靜態檔）。

**IndexedDB 的定位**：未來只作為離線草稿與快取；伺服器（Azure SQL）是唯一正式來源。離線草稿同步時以伺服器版本為準並顯示衝突，不建立兩套正式資料。

## 5. 授權與資料隔離（後續階段的規範）

- 每個使用者資料表都有 `OwnerId`；API 依登入者過濾，任何 `{id}` 路由都同時比對 `OwnerId`，不符合就回 404（不透露資料存在）。
- 不接受前端傳來的 `OwnerId`；一律取自伺服器驗證過的身分。
- 輸入用 DTO，避免 overposting；輸出也用 DTO，不直接回傳 EF 實體。
- CORS 只決定「哪個網站的腳本能讀回應」，**不是**身分驗證或權限。正式 Origin 為 `https://whitetine.github.io`（不含 `/ARCHITECT/` 路徑）；不使用 AllowAnyOrigin。目前只開放 GET；會員階段加入寫入方法時再擴充，並配合 CSRF／Cookie SameSite 設計。

## 6. 資料庫權限：Runtime 與 Migration 分離

| 身分 | 用途 | 權限 |
|---|---|---|
| Runtime：`architect-api`（App Service MI） | API 執行時讀寫使用者資料 | 目前**只有 CONNECT**（使用者建立時的預設，agent 未授予任何角色）。建立資料表後只授予應用程式 schema 的 SELECT／INSERT／UPDATE／DELETE（建議用自訂角色，例如 `app_runtime`），不授予 db_owner、db_ddladmin |
| Migration（未建立） | 執行 EF Core Migrations | 建議由使用者或部署流程的另一個身分執行（例如產生 idempotent SQL script，由 Entra 管理員審閱後執行，或另建受控的部署身分）。不在 App Service 啟動時自動 Migrate |

## 7. 免費方案限制

| 項目 | 限制與影響 |
|---|---|
| App Service F1 | 每日 60 分鐘 CPU；1 GB 記憶體；沒有 Always On，閒置約 20 分鐘後卸載，下次請求有冷啟動（實測容器啟動探測 11～36 秒）；不支援自訂網域 SSL、部署位置與自動調整 |
| SQL Serverless 免費額度 | 每月固定的 vCore 秒與 32 GB 儲存；超額行為為 **AutoPause**（用完後暫停到下個月，不收費）。自動暫停延遲 60 分鐘；從暫停恢復約數十秒（實測第一次連線 44.6 秒後失敗，約 37 秒後重試成功） |
| 設計規範 | `/api/health` 不連資料庫；不做排程健康檢查或背景輪詢；資料庫相關 API 只在使用者實際操作時呼叫；前端需處理「資料庫喚醒中」的 503 並提示稍後重試 |
| 不做的事 | 不升級方案、不開 Always On、不加 Application Insights 等可能產生費用的服務 |

## 8. 網路

- SQL 防火牆：13 條 `architect-api-*` 規則（對應 App Service 目前的 13 個 outbound IP）、使用者本機 IP 一條、`AllowAllWindowsAzureIps`。
- `AllowAllWindowsAzureIps` 允許**任何** Azure 訂閱的服務連線到 SQL 的網路層（仍需 Entra 驗證）。目前保留；收斂前須確認沒有其他資源依賴它，並取得使用者核准（見 phase5.1b-report §9）。
- App Service 的 `possibleOutboundIpAddresses` 有 31 個；若平台調整而使用到其他 IP，只靠 13 條規則會連不上。收斂時要處理這一點。

## 9. V2.0 長期功能（保留，尚未開始）

| 功能 | 主要資料位置 |
|---|---|
| Visual Debugger | 前端模擬；個人紀錄存 Azure SQL |
| Architecture Playground | 個人作品存 Azure SQL |
| Knowledge Graph | 由 LLM Wiki 建置產生（公開） |
| My Library | 書籤、收藏資料夾、筆記、閱讀紀錄存 Azure SQL |
| Code Challenges | 題目來自 Wiki／建置資料；答題紀錄存 Azure SQL |
| Snippet Studio（參考 https://code-snip.imagineyuluo.com/ ，只參考概念，不複製程式碼或視覺） | 私人 Snippets 存 Azure SQL |

- **章節：** 目前的教學內容全部屬於課程的 Chapter 08。資料模型與網址要能支援其他章節，例如在 curriculum 與使用者資料中加入章節欄位。這項設計留到資料表設計階段再決定。
- **開發順序：** 會員系統、資料表與六大功能都要等使用者核准後才開始，Phase 5.1B 一律不做。
