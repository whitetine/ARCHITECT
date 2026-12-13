IF OBJECT_ID(N'[dbo].[__EFMigrationsHistory]') IS NULL
BEGIN
    CREATE TABLE [dbo].[__EFMigrationsHistory] (
        [MigrationId] nvarchar(150) NOT NULL,
        [ProductVersion] nvarchar(32) NOT NULL,
        CONSTRAINT [PK___EFMigrationsHistory] PRIMARY KEY ([MigrationId])
    );
END;
GO

BEGIN TRANSACTION;
IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    IF SCHEMA_ID(N'app') IS NULL EXEC(N'CREATE SCHEMA [app];');
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[UserProfiles] (
        [UserId] uniqueidentifier NOT NULL,
        [DisplayName] nvarchar(50) NOT NULL,
        [CreatedAt] datetime2(3) NOT NULL,
        [UpdatedAt] datetime2(3) NOT NULL,
        [DeletionRequestedAt] datetime2(3) NULL,
        [RowVersion] rowversion NOT NULL,
        CONSTRAINT [PK_UserProfiles] PRIMARY KEY ([UserId]),
        CONSTRAINT [CK_UserProfiles_DisplayName] CHECK (LEN([DisplayName]) > 0)
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[ChallengeAttempts] (
        [Id] uniqueidentifier NOT NULL,
        [UserId] uniqueidentifier NOT NULL,
        [ChallengeId] varchar(64) NOT NULL,
        [ChapterId] varchar(8) NOT NULL,
        [ChallengeVersion] varchar(64) NOT NULL,
        [ClientRequestId] uniqueidentifier NOT NULL,
        [StartedAt] datetime2(3) NOT NULL,
        [SubmittedAt] datetime2(3) NOT NULL,
        [Score] decimal(7,2) NOT NULL,
        [MaxScore] decimal(7,2) NOT NULL,
        [CreatedAt] datetime2(3) NOT NULL,
        CONSTRAINT [PK_ChallengeAttempts] PRIMARY KEY ([Id]),
        CONSTRAINT [AK_ChallengeAttempts_UserId_Id] UNIQUE ([UserId], [Id]),
        CONSTRAINT [CK_ChallengeAttempts_ChapterId] CHECK ([ChapterId] LIKE 'CH[0-9][0-9]'),
        CONSTRAINT [CK_ChallengeAttempts_Score] CHECK ([Score] >= 0 AND [Score] <= [MaxScore]),
        CONSTRAINT [CK_ChallengeAttempts_Time] CHECK ([SubmittedAt] >= [StartedAt]),
        CONSTRAINT [FK_ChallengeAttempts_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[Collections] (
        [Id] uniqueidentifier NOT NULL,
        [UserId] uniqueidentifier NOT NULL,
        [Name] nvarchar(100) NOT NULL,
        [Description] nvarchar(500) NULL,
        [SortOrder] int NOT NULL,
        [CreatedAt] datetime2(3) NOT NULL,
        [UpdatedAt] datetime2(3) NOT NULL,
        [RowVersion] rowversion NOT NULL,
        CONSTRAINT [PK_Collections] PRIMARY KEY ([Id]),
        CONSTRAINT [AK_Collections_UserId_Id] UNIQUE ([UserId], [Id]),
        CONSTRAINT [FK_Collections_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[LearningProgress] (
        [UserId] uniqueidentifier NOT NULL,
        [ArticleId] varchar(64) NOT NULL,
        [ChapterId] varchar(8) NOT NULL,
        [Status] tinyint NOT NULL,
        [CompletedAt] datetime2(3) NULL,
        [UpdatedAt] datetime2(3) NOT NULL,
        CONSTRAINT [PK_LearningProgress] PRIMARY KEY ([UserId], [ArticleId]),
        CONSTRAINT [CK_LearningProgress_ChapterId] CHECK ([ChapterId] LIKE 'CH[0-9][0-9]'),
        CONSTRAINT [CK_LearningProgress_Completed] CHECK (([Status] = 2 AND [CompletedAt] IS NOT NULL) OR ([Status] <> 2 AND [CompletedAt] IS NULL)),
        CONSTRAINT [CK_LearningProgress_Status] CHECK ([Status] IN (1, 2)),
        CONSTRAINT [FK_LearningProgress_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[Notes] (
        [Id] uniqueidentifier NOT NULL,
        [UserId] uniqueidentifier NOT NULL,
        [ArticleId] varchar(64) NULL,
        [ChapterId] varchar(8) NULL,
        [Title] nvarchar(200) NOT NULL,
        [BodyMarkdown] nvarchar(max) NOT NULL,
        [ClientRequestId] uniqueidentifier NULL,
        [CreatedAt] datetime2(3) NOT NULL,
        [UpdatedAt] datetime2(3) NOT NULL,
        [RowVersion] rowversion NOT NULL,
        CONSTRAINT [PK_Notes] PRIMARY KEY ([Id]),
        CONSTRAINT [CK_Notes_Body] CHECK (LEN([BodyMarkdown]) <= 50000),
        CONSTRAINT [CK_Notes_ChapterId] CHECK ([ChapterId] IS NULL OR [ChapterId] LIKE 'CH[0-9][0-9]'),
        CONSTRAINT [FK_Notes_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[PlaygroundProjects] (
        [Id] uniqueidentifier NOT NULL,
        [UserId] uniqueidentifier NOT NULL,
        [Title] nvarchar(200) NOT NULL,
        [Description] nvarchar(1000) NULL,
        [TemplateId] varchar(64) NULL,
        [LatestVersionNo] int NOT NULL,
        [CreatedAt] datetime2(3) NOT NULL,
        [UpdatedAt] datetime2(3) NOT NULL,
        [RowVersion] rowversion NOT NULL,
        CONSTRAINT [PK_PlaygroundProjects] PRIMARY KEY ([Id]),
        CONSTRAINT [AK_PlaygroundProjects_UserId_Id] UNIQUE ([UserId], [Id]),
        CONSTRAINT [CK_PlaygroundProjects_Version] CHECK ([LatestVersionNo] >= 0),
        CONSTRAINT [FK_PlaygroundProjects_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[ReadingHistory] (
        [UserId] uniqueidentifier NOT NULL,
        [ArticleId] varchar(64) NOT NULL,
        [ChapterId] varchar(8) NOT NULL,
        [FirstReadAt] datetime2(3) NOT NULL,
        [LastReadAt] datetime2(3) NOT NULL,
        [ReadCount] int NOT NULL,
        [LastAnchor] varchar(100) NULL,
        CONSTRAINT [PK_ReadingHistory] PRIMARY KEY ([UserId], [ArticleId]),
        CONSTRAINT [CK_ReadingHistory_ChapterId] CHECK ([ChapterId] LIKE 'CH[0-9][0-9]'),
        CONSTRAINT [CK_ReadingHistory_ReadCount] CHECK ([ReadCount] >= 1),
        CONSTRAINT [FK_ReadingHistory_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[Snippets] (
        [Id] uniqueidentifier NOT NULL,
        [UserId] uniqueidentifier NOT NULL,
        [Title] nvarchar(200) NOT NULL,
        [DescriptionMarkdown] nvarchar(max) NULL,
        [IsFavorite] bit NOT NULL,
        [ArticleId] varchar(64) NULL,
        [ChapterId] varchar(8) NULL,
        [ClientRequestId] uniqueidentifier NULL,
        [CreatedAt] datetime2(3) NOT NULL,
        [UpdatedAt] datetime2(3) NOT NULL,
        [RowVersion] rowversion NOT NULL,
        CONSTRAINT [PK_Snippets] PRIMARY KEY ([Id]),
        CONSTRAINT [AK_Snippets_UserId_Id] UNIQUE ([UserId], [Id]),
        CONSTRAINT [CK_Snippets_ChapterId] CHECK ([ChapterId] IS NULL OR [ChapterId] LIKE 'CH[0-9][0-9]'),
        CONSTRAINT [CK_Snippets_Description] CHECK ([DescriptionMarkdown] IS NULL OR LEN([DescriptionMarkdown]) <= 20000),
        CONSTRAINT [FK_Snippets_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[Tags] (
        [Id] uniqueidentifier NOT NULL,
        [UserId] uniqueidentifier NOT NULL,
        [Name] nvarchar(50) NOT NULL,
        [NormalizedName] nvarchar(50) NOT NULL,
        [CreatedAt] datetime2(3) NOT NULL,
        CONSTRAINT [PK_Tags] PRIMARY KEY ([Id]),
        CONSTRAINT [AK_Tags_UserId_Id] UNIQUE ([UserId], [Id]),
        CONSTRAINT [CK_Tags_Name] CHECK (LEN([Name]) > 0),
        CONSTRAINT [FK_Tags_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[ChallengeAnswers] (
        [AttemptId] uniqueidentifier NOT NULL,
        [QuestionId] varchar(64) NOT NULL,
        [UserId] uniqueidentifier NOT NULL,
        [AnswerJson] nvarchar(4000) NOT NULL,
        [IsCorrect] bit NULL,
        [Points] decimal(7,2) NOT NULL,
        CONSTRAINT [PK_ChallengeAnswers] PRIMARY KEY ([AttemptId], [QuestionId]),
        CONSTRAINT [CK_ChallengeAnswers_Points] CHECK ([Points] >= 0),
        CONSTRAINT [FK_ChallengeAnswers_ChallengeAttempts_UserId_AttemptId] FOREIGN KEY ([UserId], [AttemptId]) REFERENCES [app].[ChallengeAttempts] ([UserId], [Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[Bookmarks] (
        [Id] uniqueidentifier NOT NULL,
        [UserId] uniqueidentifier NOT NULL,
        [CollectionId] uniqueidentifier NULL,
        [ArticleId] varchar(64) NOT NULL,
        [ChapterId] varchar(8) NOT NULL,
        [Anchor] varchar(100) NOT NULL DEFAULT '',
        [Note] nvarchar(500) NULL,
        [CreatedAt] datetime2(3) NOT NULL,
        CONSTRAINT [PK_Bookmarks] PRIMARY KEY ([Id]),
        CONSTRAINT [CK_Bookmarks_ChapterId] CHECK ([ChapterId] LIKE 'CH[0-9][0-9]'),
        CONSTRAINT [FK_Bookmarks_Collections_UserId_CollectionId] FOREIGN KEY ([UserId], [CollectionId]) REFERENCES [app].[Collections] ([UserId], [Id]),
        CONSTRAINT [FK_Bookmarks_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[ProjectVersions] (
        [ProjectId] uniqueidentifier NOT NULL,
        [VersionNo] int NOT NULL,
        [UserId] uniqueidentifier NOT NULL,
        [ContentJson] nvarchar(max) NOT NULL,
        [Note] nvarchar(200) NULL,
        [ClientRequestId] uniqueidentifier NULL,
        [CreatedAt] datetime2(3) NOT NULL,
        CONSTRAINT [PK_ProjectVersions] PRIMARY KEY ([ProjectId], [VersionNo]),
        CONSTRAINT [CK_ProjectVersions_Content] CHECK (LEN([ContentJson]) <= 500000),
        CONSTRAINT [CK_ProjectVersions_VersionNo] CHECK ([VersionNo] >= 1),
        CONSTRAINT [FK_ProjectVersions_PlaygroundProjects_UserId_ProjectId] FOREIGN KEY ([UserId], [ProjectId]) REFERENCES [app].[PlaygroundProjects] ([UserId], [Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[SnippetFiles] (
        [Id] uniqueidentifier NOT NULL,
        [UserId] uniqueidentifier NOT NULL,
        [SnippetId] uniqueidentifier NOT NULL,
        [FileName] nvarchar(255) NOT NULL,
        [Language] varchar(32) NOT NULL,
        [Content] nvarchar(max) NOT NULL,
        [SortOrder] int NOT NULL,
        [CreatedAt] datetime2(3) NOT NULL,
        [UpdatedAt] datetime2(3) NOT NULL,
        CONSTRAINT [PK_SnippetFiles] PRIMARY KEY ([Id]),
        CONSTRAINT [CK_SnippetFiles_Content] CHECK (LEN([Content]) <= 200000),
        CONSTRAINT [CK_SnippetFiles_FileName] CHECK (LEN([FileName]) > 0),
        CONSTRAINT [FK_SnippetFiles_Snippets_UserId_SnippetId] FOREIGN KEY ([UserId], [SnippetId]) REFERENCES [app].[Snippets] ([UserId], [Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE TABLE [app].[SnippetTags] (
        [SnippetId] uniqueidentifier NOT NULL,
        [TagId] uniqueidentifier NOT NULL,
        [UserId] uniqueidentifier NOT NULL,
        CONSTRAINT [PK_SnippetTags] PRIMARY KEY ([SnippetId], [TagId]),
        CONSTRAINT [FK_SnippetTags_Snippets_UserId_SnippetId] FOREIGN KEY ([UserId], [SnippetId]) REFERENCES [app].[Snippets] ([UserId], [Id]) ON DELETE CASCADE,
        CONSTRAINT [FK_SnippetTags_Tags_UserId_TagId] FOREIGN KEY ([UserId], [TagId]) REFERENCES [app].[Tags] ([UserId], [Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE UNIQUE INDEX [IX_Bookmarks_UserId_ArticleId_Anchor] ON [app].[Bookmarks] ([UserId], [ArticleId], [Anchor]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_Bookmarks_UserId_CollectionId] ON [app].[Bookmarks] ([UserId], [CollectionId]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_ChallengeAnswers_UserId_AttemptId] ON [app].[ChallengeAnswers] ([UserId], [AttemptId]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_ChallengeAttempts_UserId_ChallengeId_SubmittedAt] ON [app].[ChallengeAttempts] ([UserId], [ChallengeId], [SubmittedAt]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE UNIQUE INDEX [IX_ChallengeAttempts_UserId_ClientRequestId] ON [app].[ChallengeAttempts] ([UserId], [ClientRequestId]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE UNIQUE INDEX [IX_Collections_UserId_Name] ON [app].[Collections] ([UserId], [Name]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_LearningProgress_UserId_ChapterId] ON [app].[LearningProgress] ([UserId], [ChapterId]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_Notes_UserId_ArticleId] ON [app].[Notes] ([UserId], [ArticleId]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    EXEC(N'CREATE UNIQUE INDEX [IX_Notes_UserId_ClientRequestId] ON [app].[Notes] ([UserId], [ClientRequestId]) WHERE [ClientRequestId] IS NOT NULL');
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_Notes_UserId_UpdatedAt] ON [app].[Notes] ([UserId], [UpdatedAt]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_PlaygroundProjects_UserId_UpdatedAt] ON [app].[PlaygroundProjects] ([UserId], [UpdatedAt]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    EXEC(N'CREATE UNIQUE INDEX [IX_ProjectVersions_ProjectId_ClientRequestId] ON [app].[ProjectVersions] ([ProjectId], [ClientRequestId]) WHERE [ClientRequestId] IS NOT NULL');
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_ProjectVersions_UserId_ProjectId] ON [app].[ProjectVersions] ([UserId], [ProjectId]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_ReadingHistory_UserId_LastReadAt] ON [app].[ReadingHistory] ([UserId], [LastReadAt]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE UNIQUE INDEX [IX_SnippetFiles_SnippetId_FileName] ON [app].[SnippetFiles] ([SnippetId], [FileName]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_SnippetFiles_UserId_SnippetId] ON [app].[SnippetFiles] ([UserId], [SnippetId]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_Snippets_UserId_ArticleId] ON [app].[Snippets] ([UserId], [ArticleId]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    EXEC(N'CREATE UNIQUE INDEX [IX_Snippets_UserId_ClientRequestId] ON [app].[Snippets] ([UserId], [ClientRequestId]) WHERE [ClientRequestId] IS NOT NULL');
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_Snippets_UserId_IsFavorite_UpdatedAt] ON [app].[Snippets] ([UserId], [IsFavorite], [UpdatedAt]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_Snippets_UserId_UpdatedAt] ON [app].[Snippets] ([UserId], [UpdatedAt]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_SnippetTags_UserId_SnippetId] ON [app].[SnippetTags] ([UserId], [SnippetId]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE INDEX [IX_SnippetTags_UserId_TagId] ON [app].[SnippetTags] ([UserId], [TagId]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    CREATE UNIQUE INDEX [IX_Tags_UserId_NormalizedName] ON [app].[Tags] ([UserId], [NormalizedName]);
END;

IF NOT EXISTS (
    SELECT * FROM [dbo].[__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261213211257_InitialSchema'
)
BEGIN
    INSERT INTO [dbo].[__EFMigrationsHistory] ([MigrationId], [ProductVersion])
    VALUES (N'20261213211257_InitialSchema', N'10.0.16');
END;

COMMIT;
GO

