-- 復原 0002_RuntimeRole.sql：移除成員、撤銷權限、刪除角色。不影響資料表與資料。
-- 執行後 architect-api 回到只有 CONNECT 的狀態（Phase 5.1B 的狀態）。
SET XACT_ABORT ON;
BEGIN TRANSACTION;

DECLARE @member sysname = N'architect-api';
IF DATABASE_PRINCIPAL_ID(N'app_runtime') IS NOT NULL
BEGIN
    DECLARE @drop nvarchar(400) = N'ALTER ROLE [app_runtime] DROP MEMBER ' + QUOTENAME(@member) + N';';
    IF DATABASE_PRINCIPAL_ID(@member) IS NOT NULL AND IS_ROLEMEMBER(N'app_runtime', @member) = 1
        EXEC (@drop);
    IF SCHEMA_ID(N'app') IS NOT NULL
        REVOKE SELECT, INSERT, DELETE ON SCHEMA::[app] FROM [app_runtime];
    DECLARE @sql nvarchar(max) = N'';
    SELECT @sql += N'REVOKE UPDATE ON OBJECT::' + QUOTENAME(SCHEMA_NAME(o.schema_id)) + N'.' + QUOTENAME(o.name) + N' FROM [app_runtime];'
    FROM sys.database_permissions p JOIN sys.objects o ON p.major_id = o.object_id
    WHERE p.grantee_principal_id = DATABASE_PRINCIPAL_ID(N'app_runtime') AND p.class = 1;
    EXEC (@sql);
    DROP ROLE [app_runtime];
END;

COMMIT;
