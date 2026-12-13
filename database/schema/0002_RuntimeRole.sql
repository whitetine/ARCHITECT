-- ARCHITECT Phase 5.1C：Runtime 身分的最小權限（尚未套用到 Azure SQL，需使用者核准）
-- 執行者：Migration 身分（目前為資料庫的 Entra 管理員）。不得由 architect-api 執行。
-- 前提：0001_InitialSchema.sql 已套用；資料庫使用者 [architect-api] 已存在（CREATE USER ... FROM EXTERNAL PROVIDER）。
-- 內容：
--   1. 角色 app_runtime：對 app schema 只有 SELECT、INSERT、DELETE；UPDATE 只給需要修改的資料表。
--      作答紀錄（ChallengeAttempts／ChallengeAnswers）、作品版本（ProjectVersions）、SnippetTags 只新增不修改。
--   2. 不授予 dbo schema（含 __EFMigrationsHistory）的任何權限；沒有 DDL、沒有 db_owner、沒有 db_datareader/writer。
--   3. 把 [architect-api] 加入 app_runtime。
-- 可重複執行（idempotent）。復原：0002_RuntimeRole.rollback.sql。
SET XACT_ABORT ON;
BEGIN TRANSACTION;

IF DATABASE_PRINCIPAL_ID(N'app_runtime') IS NULL
    CREATE ROLE [app_runtime];

GRANT SELECT, INSERT, DELETE ON SCHEMA::[app] TO [app_runtime];

GRANT UPDATE ON OBJECT::[app].[UserProfiles]       TO [app_runtime];
GRANT UPDATE ON OBJECT::[app].[Collections]        TO [app_runtime];
GRANT UPDATE ON OBJECT::[app].[Bookmarks]          TO [app_runtime];
GRANT UPDATE ON OBJECT::[app].[Notes]              TO [app_runtime];
GRANT UPDATE ON OBJECT::[app].[ReadingHistory]     TO [app_runtime];
GRANT UPDATE ON OBJECT::[app].[Snippets]           TO [app_runtime];
GRANT UPDATE ON OBJECT::[app].[SnippetFiles]       TO [app_runtime];
GRANT UPDATE ON OBJECT::[app].[Tags]               TO [app_runtime];
GRANT UPDATE ON OBJECT::[app].[LearningProgress]   TO [app_runtime];
GRANT UPDATE ON OBJECT::[app].[PlaygroundProjects] TO [app_runtime];

DECLARE @member sysname = N'architect-api';
IF DATABASE_PRINCIPAL_ID(@member) IS NULL
    THROW 50001, N'Runtime principal does not exist; create it with CREATE USER ... FROM EXTERNAL PROVIDER first.', 1;
DECLARE @sql nvarchar(400) = N'ALTER ROLE [app_runtime] ADD MEMBER ' + QUOTENAME(@member) + N';';
IF IS_ROLEMEMBER(N'app_runtime', @member) = 0
    EXEC (@sql);

COMMIT;
