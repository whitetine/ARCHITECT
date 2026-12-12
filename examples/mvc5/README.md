# examples/mvc5 — Guestbook 留言板（ASP.NET MVC 5）

教學網站 ARCHITECT 的統一案例（AGENTS.md §7）：Index、Create、Edit、Delete、Reply，Controller → `GuestbookService` → `GuestbookContext`（EF6 Code First）。Wiki 文章中標有 `src=examples/mvc5/...#區域` 的程式碼區塊，內容與本目錄中 `#region wiki:區域` 的程式碼逐行一致，由 `scripts/validate.py` 檢查。

> **模擬授權，不可用於正式環境。** 本範例沒有登入機制：`Infrastructure/SimulatedCurrentUser.cs` 把目前使用者固定為 `demo-user-1`，只用來示範「授權檢查要寫在哪裡」。身分驗證（Authentication：你是誰）與授權（Authorization：你能做什麼）是兩件事；正式環境應使用 ASP.NET Identity / OWIN。

## 版本

| 項目 | 版本 |
|---|---|
| 目標框架 | .NET Framework 4.8（`TargetFrameworkVersion v4.8`） |
| C# | 7.3（`LangVersion` 明確設定） |
| ASP.NET MVC | Microsoft.AspNet.Mvc 5.2.9（Razor 3.2.9、WebPages 3.2.9） |
| Entity Framework | EntityFramework 6.5.1（Code First，決策 P3-D5） |
| Razor 執行期編譯 | Microsoft.CodeDom.Providers.DotNetCompilerPlatform 4.1.0 |
| 套件格式 | PackageReference（`msbuild /t:Restore`） |

## 實際驗證環境（2026-12-08）

| 項目 | 版本 |
|---|---|
| Visual Studio | Visual Studio Community 2022（17.14） |
| MSBuild | 17.14.40.60911 |
| C# 編譯器（Roslyn） | 4.14.0 |
| .NET Framework 執行環境 | 4.8.1 |
| Web 伺服器 | IIS Express 10 |
| 資料庫 | SQL Server Express LocalDB 2019（`(localdb)\MSSQLLocalDB`） |
| Visual Studio 2019 | **未測** |

## 專案結構

```text
examples/mvc5/
├── Guestbook.Mvc5.sln
├── Guestbook.Mvc5/              # Web 專案
│   ├── App_Start/RouteConfig.cs, FilterConfig.cs
│   ├── Controllers/GuestbooksController.cs
│   ├── Services/GuestbookService.cs, ReplyNotAllowedException.cs
│   ├── Data/GuestbookContext.cs, GuestbookDbInitializer.cs   # 初始器建立資料表與示範資料
│   ├── Models/Guestbooks.cs                                  # Entity（ParentId 自我參照，一層回覆）
│   ├── ViewModels/                                           # 輸入邊界（防 overposting）
│   ├── Infrastructure/SimulatedCurrentUser.cs, FlowLog.cs, FlowLogFilter.cs
│   ├── Views/Guestbooks/*.cshtml, Views/Shared/_Layout.cshtml
│   └── Scripts/guestbook.js                                  # 回覆的 AJAX（未經瀏覽器測試）
├── Guestbook.Tests/             # 主控台測試程式（服務層、EF6、Model Binding、路由）
└── tools/mvc5_verify.py         # 建置 → 單元測試 → IIS Express HTTP 整合測試
```

## 資料庫

只使用名稱以 `ArchitectGuestbook_` 開頭的 LocalDB 資料庫；驗證工具只會刪除或重建這個前綴的資料庫，不會碰其他資料庫。

| 資料庫 | 用途 | 建立方式 |
|---|---|---|
| `ArchitectGuestbook_Dev` | 在 Visual Studio 中瀏覽範例 | 第一次執行時由 `GuestbookDbInitializer` 建立並放入示範資料 |
| `ArchitectGuestbook_UnitTest` | `Guestbook.Tests.exe` | 每個測試前清空資料 |
| `ArchitectGuestbook_HttpTest` | `tools/mvc5_verify.py` 的 HTTP 測試 | 每次驗證前刪除重建 |

連線字串使用 Windows 整合驗證（`Integrated Security=True`），不含帳號或密碼。資料庫檔（`.mdf`、`.ldf`）位於使用者的 LocalDB 預設資料夾，不在倉庫中。

## 在 Visual Studio 2022 中執行

1. 開啟 `Guestbook.Mvc5.sln`。第一次建置時，Visual Studio 會還原 NuGet 套件。
2. 把 `Guestbook.Mvc5` 設為起始專案，按 F5（IIS Express）。
3. 瀏覽器開啟 `http://localhost:51480/`（路由預設為 `Guestbooks/Index`）。

需要的元件：「ASP.NET 與網頁開發」工作負載、.NET Framework 4.8 targeting pack、LocalDB（隨該工作負載安裝）。

## 以命令列驗證

在專案根目錄執行：

```powershell
.venv\Scripts\python scripts\verify_examples.py mvc5    # 只驗證 MVC 5 範例
.venv\Scripts\python scripts\verify_examples.py all     # OOP + MVC 5
```

`mvc5` 依序執行：

1. MSBuild `/t:Restore`，再以 `/t:Rebuild /p:Configuration=Release` 建置整個方案。`MvcBuildViews=true`，所以 `.cshtml` 也在建置時編譯，語法錯誤會讓建置失敗。
2. 執行 `Guestbook.Tests\bin\Release\Guestbook.Tests.exe`：服務層、ViewModel、EF6 行為（以 `DbCommandInterceptor` 記錄 SQL）、Model Binding（直接呼叫 `DefaultModelBinder`）、ViewData、JsonResult、路由比對。
3. 把網站複製到暫存資料夾，改用 `ArchitectGuestbook_HttpTest` 並開啟 FlowLog，以 IIS Express（`http://localhost:18080/`）啟動，送出真實 HTTP 請求檢查狀態碼、HTML、資料庫內容與 SQL。

結果寫入 `reports/evidence/mvc5-latest.log` 與 `mvc5-latest.json`；JSON 內含每個輸入檔的 SHA-256，Wiki 程式碼區塊只有在對應檔案的雜湊相同且結果為 PASS 時，才標為「已驗證」。

2026-12-08 的結果：建置與驗證 35/35 步驟成功、單元測試 39/39、HTTP 整合測試 28/28。

## 刻意的設定與限制

- **沒有 jQuery、沒有用戶端驗證**：`ClientValidationEnabled`、`UnobtrusiveJavaScriptEnabled` 設為 false，讓伺服端驗證的行為可以直接觀察（HT-07、HT-28）。Visual Studio 範本預設會加入 jQuery Validation，兩者並不相同。
- **`<globalization fileEncoding="utf-8" ...>`**：確保 `.cshtml` 的中文以 UTF-8 讀取，不依賴作業系統的預設字碼頁。
- **FlowLog**：教學用的流程紀錄，`FlowLog:Enabled` 預設為 false；只在 HTTP 驗證時開啟，產生 `reports/evidence/mvc5-flow-*.log`。它不改變程式行為，也不是正式的記錄框架。
- **AntiForgery token 不符時回應 500**：這是 `HttpAntiForgeryException` 未處理的結果，範例沒有另外加錯誤頁；官方文件沒有規定這個狀態碼。
- **`guestbook.js` 未經瀏覽器測試**：HTTP 測試以 `X-Requested-With` 標頭模擬 AJAX 請求，但沒有執行 JavaScript。瀏覽器測試排在 Phase 4（Playwright）。
- 不使用 Migrations；資料表由初始器建立。Database First（EDMX）只在概念頁比較，沒有建立 EDMX 專案。
- 不提交 `bin/`、`obj/`、`packages/`、`.vs/`、資料庫檔（見 `.gitignore`）。
