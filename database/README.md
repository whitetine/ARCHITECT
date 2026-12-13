# database/

ARCHITECT V2.0 正式後端（Azure SQL Database）的結構與種子資料。

- `schema/`：未來放 EF Core Migrations 產生的 idempotent SQL script（供審閱後由 Migration 身分執行）與權限腳本（例如 runtime 角色的最小授權）。
- `seed/`：未來放非個人的初始資料。**不得**放真實使用者資料、連線字串或任何秘密。

Phase 5.1B 只驗證連線，**沒有**建立任何資料表；資料庫使用者 `architect-api`（App Service Managed Identity）目前只有 CONNECT。設計規範見 `reports/azure-architecture.md`。

此目錄與 `examples/mvc5/`（ASP.NET MVC 5／EF6 教學專案、LocalDB）無關。
