-- ARCHITECT Phase 5.1C：刪除一位使用者的全部資料（帳號刪除、個資刪除請求）
-- 為什麼不用 ON DELETE CASCADE：UserProfiles 到各資料表一律 NO ACTION（P51C-D5），避免一筆誤刪
-- 連鎖清空使用者全部資料，也避開 SQL Server 的多重連鎖路徑限制。刪除必須明確、可審查、在單一交易內完成。
-- 用法：把 @UserId 換成要刪除的使用者，由 Migration／管理身分或日後的 API 刪除流程執行。
-- 匯出：刪除前應先提供使用者資料匯出（JSON），見 reports/phase5.1c-schema-proposal.md §8。
SET XACT_ABORT ON;
DECLARE @UserId uniqueidentifier = '00000000-0000-0000-0000-000000000000';

BEGIN TRANSACTION;
DELETE FROM [app].[Bookmarks]          WHERE [UserId] = @UserId;  -- 先刪書籤（參照 Collections）
DELETE FROM [app].[Collections]        WHERE [UserId] = @UserId;
DELETE FROM [app].[Notes]              WHERE [UserId] = @UserId;
DELETE FROM [app].[ReadingHistory]     WHERE [UserId] = @UserId;
DELETE FROM [app].[Snippets]           WHERE [UserId] = @UserId;  -- 連鎖刪除 SnippetFiles、SnippetTags
DELETE FROM [app].[Tags]               WHERE [UserId] = @UserId;  -- 連鎖刪除剩餘的 SnippetTags
DELETE FROM [app].[LearningProgress]   WHERE [UserId] = @UserId;
DELETE FROM [app].[ChallengeAttempts]  WHERE [UserId] = @UserId;  -- 連鎖刪除 ChallengeAnswers
DELETE FROM [app].[PlaygroundProjects] WHERE [UserId] = @UserId;  -- 連鎖刪除 ProjectVersions
DELETE FROM [app].[UserProfiles]       WHERE [UserId] = @UserId;
COMMIT;
