# ARCHITECT 資料庫 ER 圖（Phase 5.1C 提案）

狀態：**已設計，並在本機（LocalDB）驗證；尚未套用到 Azure SQL**。欄位細節見 [database-data-dictionary.md](database-data-dictionary.md)。

- 實線：外鍵。`NO ACTION` 表示刪除父列不會連鎖刪除，必須走明確的刪除流程；`CASCADE` 只用在同一聚合內（父刪除時子一起刪除）。
- 子資料表都以 `(UserId, 父Id)` 複合外鍵參照父表，資料庫層級保證父子屬於同一使用者。
- 身分資料表（AspNetUsers 等）尚未建立；會員階段再加上 `UserProfiles.UserId → 身分資料表.Id` 的外鍵（虛線）。

```mermaid
erDiagram
    IDENTITY_USER ||..|| UserProfiles : "會員階段加入（未建立）"

    UserProfiles ||--o{ Collections : "NO ACTION"
    UserProfiles ||--o{ Bookmarks : "NO ACTION"
    UserProfiles ||--o{ Notes : "NO ACTION"
    UserProfiles ||--o{ ReadingHistory : "NO ACTION"
    UserProfiles ||--o{ Snippets : "NO ACTION"
    UserProfiles ||--o{ Tags : "NO ACTION"
    UserProfiles ||--o{ LearningProgress : "NO ACTION"
    UserProfiles ||--o{ ChallengeAttempts : "NO ACTION"
    UserProfiles ||--o{ PlaygroundProjects : "NO ACTION"

    Collections |o--o{ Bookmarks : "(UserId,CollectionId) NO ACTION"
    Snippets ||--o{ SnippetFiles : "(UserId,SnippetId) CASCADE"
    Snippets ||--o{ SnippetTags : "(UserId,SnippetId) CASCADE"
    Tags ||--o{ SnippetTags : "(UserId,TagId) CASCADE"
    ChallengeAttempts ||--o{ ChallengeAnswers : "(UserId,AttemptId) CASCADE"
    PlaygroundProjects ||--o{ ProjectVersions : "(UserId,ProjectId) CASCADE"

    UserProfiles {
        uniqueidentifier UserId PK
        nvarchar50 DisplayName
        datetime2 DeletionRequestedAt "NULL"
        rowversion RowVersion
    }
    Collections {
        uniqueidentifier Id PK
        uniqueidentifier UserId FK
        nvarchar100 Name "UNIQUE(UserId,Name)"
        rowversion RowVersion
    }
    Bookmarks {
        uniqueidentifier Id PK
        uniqueidentifier UserId FK
        uniqueidentifier CollectionId FK "NULL"
        varchar64 ArticleId "UNIQUE(UserId,ArticleId,Anchor)"
        varchar8 ChapterId
        varchar100 Anchor
    }
    Notes {
        uniqueidentifier Id PK
        uniqueidentifier UserId FK
        varchar64 ArticleId "NULL"
        nvarcharmax BodyMarkdown "<=50000"
        uniqueidentifier ClientRequestId "UNIQUE filtered"
        rowversion RowVersion
    }
    ReadingHistory {
        uniqueidentifier UserId PK
        varchar64 ArticleId PK
        datetime2 LastReadAt
        int ReadCount
    }
    Snippets {
        uniqueidentifier Id PK
        uniqueidentifier UserId FK
        nvarchar200 Title
        nvarcharmax DescriptionMarkdown "<=20000"
        bit IsFavorite
        varchar64 ArticleId "NULL"
        rowversion RowVersion
    }
    SnippetFiles {
        uniqueidentifier Id PK
        uniqueidentifier UserId FK
        uniqueidentifier SnippetId FK
        nvarchar255 FileName "UNIQUE(SnippetId,FileName)"
        varchar32 Language
        nvarcharmax Content "<=200000"
    }
    Tags {
        uniqueidentifier Id PK
        uniqueidentifier UserId FK
        nvarchar50 NormalizedName "UNIQUE(UserId,NormalizedName)"
    }
    SnippetTags {
        uniqueidentifier SnippetId PK
        uniqueidentifier TagId PK
        uniqueidentifier UserId FK
    }
    LearningProgress {
        uniqueidentifier UserId PK
        varchar64 ArticleId PK
        tinyint Status "1 or 2"
        datetime2 CompletedAt "NULL"
    }
    ChallengeAttempts {
        uniqueidentifier Id PK
        uniqueidentifier UserId FK
        varchar64 ChallengeId
        varchar64 ChallengeVersion
        uniqueidentifier ClientRequestId "UNIQUE(UserId,..)"
        decimal Score
    }
    ChallengeAnswers {
        uniqueidentifier AttemptId PK
        varchar64 QuestionId PK
        uniqueidentifier UserId FK
        nvarchar4000 AnswerJson
    }
    PlaygroundProjects {
        uniqueidentifier Id PK
        uniqueidentifier UserId FK
        nvarchar200 Title
        int LatestVersionNo
        rowversion RowVersion
    }
    ProjectVersions {
        uniqueidentifier ProjectId PK
        int VersionNo PK
        uniqueidentifier UserId FK
        nvarcharmax ContentJson "<=500000"
    }
```

## 模組對照

| 模組 | 資料表 | 不放進資料庫的部分 |
|---|---|---|
| Identity | UserProfiles（身分資料表待會員階段） | — |
| Library | Collections、Bookmarks、Notes、ReadingHistory | 文章全文、標題（Wiki） |
| Snippet Studio | Snippets、SnippetFiles、Tags、SnippetTags | 公開範例程式碼（Wiki、examples/） |
| Learning | LearningProgress、ChallengeAttempts、ChallengeAnswers | 題目與解析（Wiki 建置產生的 JSON） |
| Workspace | PlaygroundProjects、ProjectVersions | 範本（前端） |
| 不建表 | — | Visual Debugger 軌跡、Knowledge Graph、公開教材（GitHub Pages＋LLM Wiki） |

## 連鎖刪除路徑（SQL Server 限制檢查）

SQL Server 不允許從同一張表出發、經兩條以上連鎖路徑到達同一張表（錯誤 1785）。本設計：

- UserProfiles 不連鎖到任何表，所以沒有「從使用者出發」的多重路徑。
- SnippetTags 有兩條連鎖：來自 Snippets 與來自 Tags。兩條路徑的起點不同，而且 Snippets 與 Tags 都不從共同的表連鎖，所以合法。已在 LocalDB 套用 script 驗證。
