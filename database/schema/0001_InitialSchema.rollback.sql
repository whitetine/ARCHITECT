BEGIN TRANSACTION;
IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[Bookmarks];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[ChallengeAnswers];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[LearningProgress];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[Notes];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[ProjectVersions];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[ReadingHistory];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[SnippetFiles];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[SnippetTags];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[Collections];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[ChallengeAttempts];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[PlaygroundProjects];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[Snippets];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[Tags];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DROP TABLE [app].[UserProfiles];
END;

IF EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    DELETE FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema';
END;

COMMIT;
GO

