# ARCHITECT 資料字典（Phase 5.1C 提案）

- 狀態：**已設計，並在本機（LocalDB）驗證；尚未套用到 Azure SQL**，需使用者核准。
- 來源：下方各表的欄位、限制與索引，以程式從 `database/schema/0001_InitialSchema.sql` 產生（由 EF Core 10.0.16 Migration `InitialSchema` 產生，CI 會檢查兩者一致），與實際 DDL 相同。
- 設計理由：見 [phase5.1c-schema-proposal.md](phase5.1c-schema-proposal.md)；關係圖：見 [database-erd.md](database-erd.md)。

## 共通規則

| 項目 | 規則 |
|---|---|
| Schema | 使用者資料表都在 `app`；EF Migration 歷史在 `dbo.__EFMigrationsHistory`（Runtime 身分沒有權限） |
| 主鍵 | `uniqueidentifier`，由 EF Core 在用戶端產生循序 GUID（減少索引分裂）。不使用遞增整數，避免網址中可列舉的 ID |
| 擁有者 | 每張表都有 `UserId`。根資料表有外鍵到 `UserProfiles`（NO ACTION）；子資料表以 `(UserId, 父Id)` 複合外鍵參照父表的 `(UserId, Id)` 替代鍵，保證父子屬於同一使用者 |
| 時間 | `datetime2(3)`，一律 UTC，由 `ArchitectDbContext.SaveChanges` 設定；`CreatedAt` 修改時不可變更 |
| 並行控制 | 會被修改的聚合根有 `rowversion`（`RowVersion`）：UserProfiles、Collections、Notes、Snippets、PlaygroundProjects |
| 文章關聯 | `ArticleId varchar(64)`（例如 `O01`、`K-model-binding`、日後 `CH09-O01`）、`ChapterId varchar(8)`（CHECK `CH[0-9][0-9]`）。只存穩定 ID，不存文章全文、標題或網址：教材以 LLM Wiki 為唯一來源 |
| 防重複提交 | `ClientRequestId`：前端為每次建立動作產生一次 GUID，重送時資料庫以唯一索引拒絕第二筆 |
| 長文字 | `nvarchar(max)` 一律加 CHECK 上限（筆記 50,000 字、Snippet 說明 20,000 字、單一檔案 200,000 字、作品內容 500,000 字）；API 也要先驗證 |
| ASCII ID | 文章、章節、題目、語言、錨點 ID 用 `varchar`（ASCII），節省空間與索引大小 |

## 欄位語意補充

| 表．欄位 | 說明 |
|---|---|
| UserProfiles.UserId | 等於會員系統的使用者 ID（不自動產生）。會員階段會加外鍵指向身分資料表 |
| UserProfiles.DeletionRequestedAt | 使用者申請刪除帳號的時間；實際刪除依 `database/scripts/delete-user-data.sql` |
| Bookmarks.Anchor | 文章內標題錨點；空字串代表整篇（不用 NULL，讓唯一索引能防止重複書籤） |
| Bookmarks.CollectionId | NULL 代表未分類；刪除資料夾前，API 須先把書籤移出（NO ACTION） |
| ReadingHistory | 每位使用者每篇文章一列（主鍵 UserId＋ArticleId），更新而不是累加，資料量有上限 |
| LearningProgress.Status | 1＝進行中、2＝完成；完成時 CompletedAt 必填（CHECK） |
| ChallengeAttempts.ChallengeVersion | 作答當時的題目版本（例如題目內容雜湊），題目在 Wiki 修改後仍能解讀舊紀錄 |
| ChallengeAttempts.ClientRequestId | 必填：同一次提交重送不會重複計分 |
| SnippetFiles.Language | 語言代碼（csharp、cshtml、sql、javascript…），由 API 以允許清單驗證 |
| Tags.NormalizedName | 去除前後空白、轉大寫，保證同一使用者的標籤不重複（不同使用者可同名） |
| ProjectVersions | 只新增不修改；API 只保留最近 20 個版本 |

## 資料表

### app.UserProfiles

| 欄位 | 型別與限制 |
|---|---|
| UserId | `uniqueidentifier NOT NULL` |
| DisplayName | `nvarchar(50) NOT NULL` |
| CreatedAt | `datetime2(3) NOT NULL` |
| UpdatedAt | `datetime2(3) NOT NULL` |
| DeletionRequestedAt | `datetime2(3) NULL` |
| RowVersion | `rowversion NOT NULL` |

限制：

- `CONSTRAINT [PK_UserProfiles] PRIMARY KEY ([UserId])`
- `CONSTRAINT [CK_UserProfiles_DisplayName] CHECK (LEN([DisplayName]) > 0)`

### app.ChallengeAttempts

| 欄位 | 型別與限制 |
|---|---|
| Id | `uniqueidentifier NOT NULL` |
| UserId | `uniqueidentifier NOT NULL` |
| ChallengeId | `varchar(64) NOT NULL` |
| ChapterId | `varchar(8) NOT NULL` |
| ChallengeVersion | `varchar(64) NOT NULL` |
| ClientRequestId | `uniqueidentifier NOT NULL` |
| StartedAt | `datetime2(3) NOT NULL` |
| SubmittedAt | `datetime2(3) NOT NULL` |
| Score | `decimal(7,2) NOT NULL` |
| MaxScore | `decimal(7,2) NOT NULL` |
| CreatedAt | `datetime2(3) NOT NULL` |

限制：

- `CONSTRAINT [PK_ChallengeAttempts] PRIMARY KEY ([Id])`
- `CONSTRAINT [AK_ChallengeAttempts_UserId_Id] UNIQUE ([UserId], [Id])`
- `CONSTRAINT [CK_ChallengeAttempts_ChapterId] CHECK ([ChapterId] LIKE 'CH[0-9][0-9]')`
- `CONSTRAINT [CK_ChallengeAttempts_Score] CHECK ([Score] >= 0 AND [Score] <= [MaxScore])`
- `CONSTRAINT [CK_ChallengeAttempts_Time] CHECK ([SubmittedAt] >= [StartedAt])`
- `CONSTRAINT [FK_ChallengeAttempts_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])`

索引：

- `IX_ChallengeAttempts_UserId_ChallengeId_SubmittedAt` ([UserId], [ChallengeId], [SubmittedAt])
- UNIQUE `IX_ChallengeAttempts_UserId_ClientRequestId` ([UserId], [ClientRequestId])

### app.Collections

| 欄位 | 型別與限制 |
|---|---|
| Id | `uniqueidentifier NOT NULL` |
| UserId | `uniqueidentifier NOT NULL` |
| Name | `nvarchar(100) NOT NULL` |
| Description | `nvarchar(500) NULL` |
| SortOrder | `int NOT NULL` |
| CreatedAt | `datetime2(3) NOT NULL` |
| UpdatedAt | `datetime2(3) NOT NULL` |
| RowVersion | `rowversion NOT NULL` |

限制：

- `CONSTRAINT [PK_Collections] PRIMARY KEY ([Id])`
- `CONSTRAINT [AK_Collections_UserId_Id] UNIQUE ([UserId], [Id])`
- `CONSTRAINT [FK_Collections_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])`

索引：

- UNIQUE `IX_Collections_UserId_Name` ([UserId], [Name])

### app.LearningProgress

| 欄位 | 型別與限制 |
|---|---|
| UserId | `uniqueidentifier NOT NULL` |
| ArticleId | `varchar(64) NOT NULL` |
| ChapterId | `varchar(8) NOT NULL` |
| Status | `tinyint NOT NULL` |
| CompletedAt | `datetime2(3) NULL` |
| UpdatedAt | `datetime2(3) NOT NULL` |

限制：

- `CONSTRAINT [PK_LearningProgress] PRIMARY KEY ([UserId], [ArticleId])`
- `CONSTRAINT [CK_LearningProgress_ChapterId] CHECK ([ChapterId] LIKE 'CH[0-9][0-9]')`
- `CONSTRAINT [CK_LearningProgress_Completed] CHECK (([Status] = 2 AND [CompletedAt] IS NOT NULL) OR ([Status] <> 2 AND [CompletedAt] IS NULL))`
- `CONSTRAINT [CK_LearningProgress_Status] CHECK ([Status] IN (1, 2))`
- `CONSTRAINT [FK_LearningProgress_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])`

索引：

- `IX_LearningProgress_UserId_ChapterId` ([UserId], [ChapterId])

### app.Notes

| 欄位 | 型別與限制 |
|---|---|
| Id | `uniqueidentifier NOT NULL` |
| UserId | `uniqueidentifier NOT NULL` |
| ArticleId | `varchar(64) NULL` |
| ChapterId | `varchar(8) NULL` |
| Title | `nvarchar(200) NOT NULL` |
| BodyMarkdown | `nvarchar(max) NOT NULL` |
| ClientRequestId | `uniqueidentifier NULL` |
| CreatedAt | `datetime2(3) NOT NULL` |
| UpdatedAt | `datetime2(3) NOT NULL` |
| RowVersion | `rowversion NOT NULL` |

限制：

- `CONSTRAINT [PK_Notes] PRIMARY KEY ([Id])`
- `CONSTRAINT [CK_Notes_Body] CHECK (LEN([BodyMarkdown]) <= 50000)`
- `CONSTRAINT [CK_Notes_ChapterId] CHECK ([ChapterId] IS NULL OR [ChapterId] LIKE 'CH[0-9][0-9]')`
- `CONSTRAINT [FK_Notes_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])`

索引：

- `IX_Notes_UserId_ArticleId` ([UserId], [ArticleId])
- UNIQUE `IX_Notes_UserId_ClientRequestId` ([UserId], [ClientRequestId]) WHERE [ClientRequestId] IS NOT NULL
- `IX_Notes_UserId_UpdatedAt` ([UserId], [UpdatedAt])

### app.PlaygroundProjects

| 欄位 | 型別與限制 |
|---|---|
| Id | `uniqueidentifier NOT NULL` |
| UserId | `uniqueidentifier NOT NULL` |
| Title | `nvarchar(200) NOT NULL` |
| Description | `nvarchar(1000) NULL` |
| TemplateId | `varchar(64) NULL` |
| LatestVersionNo | `int NOT NULL` |
| CreatedAt | `datetime2(3) NOT NULL` |
| UpdatedAt | `datetime2(3) NOT NULL` |
| RowVersion | `rowversion NOT NULL` |

限制：

- `CONSTRAINT [PK_PlaygroundProjects] PRIMARY KEY ([Id])`
- `CONSTRAINT [AK_PlaygroundProjects_UserId_Id] UNIQUE ([UserId], [Id])`
- `CONSTRAINT [CK_PlaygroundProjects_Version] CHECK ([LatestVersionNo] >= 0)`
- `CONSTRAINT [FK_PlaygroundProjects_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])`

索引：

- `IX_PlaygroundProjects_UserId_UpdatedAt` ([UserId], [UpdatedAt])

### app.ReadingHistory

| 欄位 | 型別與限制 |
|---|---|
| UserId | `uniqueidentifier NOT NULL` |
| ArticleId | `varchar(64) NOT NULL` |
| ChapterId | `varchar(8) NOT NULL` |
| FirstReadAt | `datetime2(3) NOT NULL` |
| LastReadAt | `datetime2(3) NOT NULL` |
| ReadCount | `int NOT NULL` |
| LastAnchor | `varchar(100) NULL` |

限制：

- `CONSTRAINT [PK_ReadingHistory] PRIMARY KEY ([UserId], [ArticleId])`
- `CONSTRAINT [CK_ReadingHistory_ChapterId] CHECK ([ChapterId] LIKE 'CH[0-9][0-9]')`
- `CONSTRAINT [CK_ReadingHistory_ReadCount] CHECK ([ReadCount] >= 1)`
- `CONSTRAINT [FK_ReadingHistory_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])`

索引：

- `IX_ReadingHistory_UserId_LastReadAt` ([UserId], [LastReadAt])

### app.Snippets

| 欄位 | 型別與限制 |
|---|---|
| Id | `uniqueidentifier NOT NULL` |
| UserId | `uniqueidentifier NOT NULL` |
| Title | `nvarchar(200) NOT NULL` |
| DescriptionMarkdown | `nvarchar(max) NULL` |
| IsFavorite | `bit NOT NULL` |
| ArticleId | `varchar(64) NULL` |
| ChapterId | `varchar(8) NULL` |
| ClientRequestId | `uniqueidentifier NULL` |
| CreatedAt | `datetime2(3) NOT NULL` |
| UpdatedAt | `datetime2(3) NOT NULL` |
| RowVersion | `rowversion NOT NULL` |

限制：

- `CONSTRAINT [PK_Snippets] PRIMARY KEY ([Id])`
- `CONSTRAINT [AK_Snippets_UserId_Id] UNIQUE ([UserId], [Id])`
- `CONSTRAINT [CK_Snippets_ChapterId] CHECK ([ChapterId] IS NULL OR [ChapterId] LIKE 'CH[0-9][0-9]')`
- `CONSTRAINT [CK_Snippets_Description] CHECK ([DescriptionMarkdown] IS NULL OR LEN([DescriptionMarkdown]) <= 20000)`
- `CONSTRAINT [FK_Snippets_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])`

索引：

- `IX_Snippets_UserId_ArticleId` ([UserId], [ArticleId])
- UNIQUE `IX_Snippets_UserId_ClientRequestId` ([UserId], [ClientRequestId]) WHERE [ClientRequestId] IS NOT NULL
- `IX_Snippets_UserId_IsFavorite_UpdatedAt` ([UserId], [IsFavorite], [UpdatedAt])
- `IX_Snippets_UserId_UpdatedAt` ([UserId], [UpdatedAt])

### app.Tags

| 欄位 | 型別與限制 |
|---|---|
| Id | `uniqueidentifier NOT NULL` |
| UserId | `uniqueidentifier NOT NULL` |
| Name | `nvarchar(50) NOT NULL` |
| NormalizedName | `nvarchar(50) NOT NULL` |
| CreatedAt | `datetime2(3) NOT NULL` |

限制：

- `CONSTRAINT [PK_Tags] PRIMARY KEY ([Id])`
- `CONSTRAINT [AK_Tags_UserId_Id] UNIQUE ([UserId], [Id])`
- `CONSTRAINT [CK_Tags_Name] CHECK (LEN([Name]) > 0)`
- `CONSTRAINT [FK_Tags_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])`

索引：

- UNIQUE `IX_Tags_UserId_NormalizedName` ([UserId], [NormalizedName])

### app.ChallengeAnswers

| 欄位 | 型別與限制 |
|---|---|
| AttemptId | `uniqueidentifier NOT NULL` |
| QuestionId | `varchar(64) NOT NULL` |
| UserId | `uniqueidentifier NOT NULL` |
| AnswerJson | `nvarchar(4000) NOT NULL` |
| IsCorrect | `bit NULL` |
| Points | `decimal(7,2) NOT NULL` |

限制：

- `CONSTRAINT [PK_ChallengeAnswers] PRIMARY KEY ([AttemptId], [QuestionId])`
- `CONSTRAINT [CK_ChallengeAnswers_Points] CHECK ([Points] >= 0)`
- `CONSTRAINT [FK_ChallengeAnswers_ChallengeAttempts_UserId_AttemptId] FOREIGN KEY ([UserId], [AttemptId]) REFERENCES [app].[ChallengeAttempts] ([UserId], [Id]) ON DELETE CASCADE`

索引：

- `IX_ChallengeAnswers_UserId_AttemptId` ([UserId], [AttemptId])

### app.Bookmarks

| 欄位 | 型別與限制 |
|---|---|
| Id | `uniqueidentifier NOT NULL` |
| UserId | `uniqueidentifier NOT NULL` |
| CollectionId | `uniqueidentifier NULL` |
| ArticleId | `varchar(64) NOT NULL` |
| ChapterId | `varchar(8) NOT NULL` |
| Anchor | `varchar(100) NOT NULL DEFAULT ''` |
| Note | `nvarchar(500) NULL` |
| CreatedAt | `datetime2(3) NOT NULL` |

限制：

- `CONSTRAINT [PK_Bookmarks] PRIMARY KEY ([Id])`
- `CONSTRAINT [CK_Bookmarks_ChapterId] CHECK ([ChapterId] LIKE 'CH[0-9][0-9]')`
- `CONSTRAINT [FK_Bookmarks_Collections_UserId_CollectionId] FOREIGN KEY ([UserId], [CollectionId]) REFERENCES [app].[Collections] ([UserId], [Id])`
- `CONSTRAINT [FK_Bookmarks_UserProfiles_UserId] FOREIGN KEY ([UserId]) REFERENCES [app].[UserProfiles] ([UserId])`

索引：

- UNIQUE `IX_Bookmarks_UserId_ArticleId_Anchor` ([UserId], [ArticleId], [Anchor])
- `IX_Bookmarks_UserId_CollectionId` ([UserId], [CollectionId])

### app.ProjectVersions

| 欄位 | 型別與限制 |
|---|---|
| ProjectId | `uniqueidentifier NOT NULL` |
| VersionNo | `int NOT NULL` |
| UserId | `uniqueidentifier NOT NULL` |
| ContentJson | `nvarchar(max) NOT NULL` |
| Note | `nvarchar(200) NULL` |
| ClientRequestId | `uniqueidentifier NULL` |
| CreatedAt | `datetime2(3) NOT NULL` |

限制：

- `CONSTRAINT [PK_ProjectVersions] PRIMARY KEY ([ProjectId], [VersionNo])`
- `CONSTRAINT [CK_ProjectVersions_Content] CHECK (LEN([ContentJson]) <= 500000)`
- `CONSTRAINT [CK_ProjectVersions_VersionNo] CHECK ([VersionNo] >= 1)`
- `CONSTRAINT [FK_ProjectVersions_PlaygroundProjects_UserId_ProjectId] FOREIGN KEY ([UserId], [ProjectId]) REFERENCES [app].[PlaygroundProjects] ([UserId], [Id]) ON DELETE CASCADE`

索引：

- UNIQUE `IX_ProjectVersions_ProjectId_ClientRequestId` ([ProjectId], [ClientRequestId]) WHERE [ClientRequestId] IS NOT NULL
- `IX_ProjectVersions_UserId_ProjectId` ([UserId], [ProjectId])

### app.SnippetFiles

| 欄位 | 型別與限制 |
|---|---|
| Id | `uniqueidentifier NOT NULL` |
| UserId | `uniqueidentifier NOT NULL` |
| SnippetId | `uniqueidentifier NOT NULL` |
| FileName | `nvarchar(255) NOT NULL` |
| Language | `varchar(32) NOT NULL` |
| Content | `nvarchar(max) NOT NULL` |
| SortOrder | `int NOT NULL` |
| CreatedAt | `datetime2(3) NOT NULL` |
| UpdatedAt | `datetime2(3) NOT NULL` |

限制：

- `CONSTRAINT [PK_SnippetFiles] PRIMARY KEY ([Id])`
- `CONSTRAINT [CK_SnippetFiles_Content] CHECK (LEN([Content]) <= 200000)`
- `CONSTRAINT [CK_SnippetFiles_FileName] CHECK (LEN([FileName]) > 0)`
- `CONSTRAINT [FK_SnippetFiles_Snippets_UserId_SnippetId] FOREIGN KEY ([UserId], [SnippetId]) REFERENCES [app].[Snippets] ([UserId], [Id]) ON DELETE CASCADE`

索引：

- UNIQUE `IX_SnippetFiles_SnippetId_FileName` ([SnippetId], [FileName])
- `IX_SnippetFiles_UserId_SnippetId` ([UserId], [SnippetId])

### app.SnippetTags

| 欄位 | 型別與限制 |
|---|---|
| SnippetId | `uniqueidentifier NOT NULL` |
| TagId | `uniqueidentifier NOT NULL` |
| UserId | `uniqueidentifier NOT NULL` |

限制：

- `CONSTRAINT [PK_SnippetTags] PRIMARY KEY ([SnippetId], [TagId])`
- `CONSTRAINT [FK_SnippetTags_Snippets_UserId_SnippetId] FOREIGN KEY ([UserId], [SnippetId]) REFERENCES [app].[Snippets] ([UserId], [Id]) ON DELETE CASCADE`
- `CONSTRAINT [FK_SnippetTags_Tags_UserId_TagId] FOREIGN KEY ([UserId], [TagId]) REFERENCES [app].[Tags] ([UserId], [Id]) ON DELETE CASCADE`

索引：

- `IX_SnippetTags_UserId_SnippetId` ([UserId], [SnippetId])
- `IX_SnippetTags_UserId_TagId` ([UserId], [TagId])
