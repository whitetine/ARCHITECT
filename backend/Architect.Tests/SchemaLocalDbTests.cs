using Architect.Api.Data;
using Architect.Api.Models;
using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;

namespace Architect.Tests;

/// <summary>
/// Phase 5.1C Schema 的本機驗證（LocalDB）：套用的是 database/schema 中要給使用者審查的同一份 SQL script，
/// 不是 EnsureCreated。驗證擁有權隔離、複合外鍵、唯一限制、並行控制、連鎖刪除、刪除流程與 Runtime 權限。
/// </summary>
[Collection("localdb")]
public sealed class SchemaLocalDbTests(LocalDbDatabase db) : IClassFixture<LocalDbDatabase>
{
    private static readonly string[] AppTables =
    [
        "UserProfiles", "Collections", "Bookmarks", "Notes", "ReadingHistory", "Snippets", "SnippetFiles", "Tags",
        "SnippetTags", "LearningProgress", "ChallengeAttempts", "ChallengeAnswers", "PlaygroundProjects", "ProjectVersions",
    ];

    private async Task<(Guid Snippet, Guid Tag, Guid Collection)> SeedUserAsync(Guid user, string name)
    {
        await using var ctx = db.Context(user);
        ctx.UserProfiles.Add(new UserProfile { UserId = user, DisplayName = name });
        var snippet = new Snippet
        {
            UserId = user, Title = $"{name} snippet", DescriptionMarkdown = "**說明**", ArticleId = "M04", ChapterId = "CH08",
            Files =
            [
                new SnippetFile { UserId = user, FileName = "GuestbooksController.cs", Language = "csharp", Content = "class A {}" },
                new SnippetFile { UserId = user, FileName = "Index.cshtml", Language = "cshtml", Content = "@model X", SortOrder = 1 },
            ],
        };
        var tag = new Tag { UserId = user, Name = "MVC", NormalizedName = "MVC" };
        var collection = new Collection { UserId = user, Name = "最愛" };
        ctx.AddRange(snippet, tag, collection);
        ctx.SnippetTags.Add(new SnippetTag { UserId = user, Snippet = snippet, Tag = tag });
        ctx.Bookmarks.Add(new Bookmark { UserId = user, ArticleId = "M04", ChapterId = "CH08", Collection = collection });
        ctx.Notes.Add(new Note { UserId = user, Title = "筆記", BodyMarkdown = "內容", ArticleId = "M04", ChapterId = "CH08" });
        ctx.ReadingHistory.Add(new ReadingHistory { UserId = user, ArticleId = "M04", ChapterId = "CH08", FirstReadAt = DateTime.UtcNow, LastReadAt = DateTime.UtcNow, ReadCount = 1 });
        ctx.LearningProgress.Add(new LearningProgress { UserId = user, ArticleId = "M04", ChapterId = "CH08", Status = ProgressStatus.Completed, CompletedAt = DateTime.UtcNow });
        ctx.ChallengeAttempts.Add(new ChallengeAttempt
        {
            UserId = user, ChallengeId = "M04-Q1", ChapterId = "CH08", ChallengeVersion = "v1", ClientRequestId = Guid.NewGuid(),
            StartedAt = DateTime.UtcNow.AddMinutes(-3), SubmittedAt = DateTime.UtcNow, Score = 1, MaxScore = 2,
            Answers = [new ChallengeAnswer { UserId = user, QuestionId = "q1", AnswerJson = "\"B\"", IsCorrect = true, Points = 1 }],
        });
        ctx.PlaygroundProjects.Add(new PlaygroundProject
        {
            UserId = user, Title = "MVC 圖", LatestVersionNo = 1,
            Versions = [new ProjectVersion { UserId = user, VersionNo = 1, ContentJson = "{}" }],
        });
        await ctx.SaveChangesAsync();
        return (snippet.Id, tag.Id, collection.Id);
    }

    [LocalDbFact]
    public async Task Reviewed_script_creates_14_tables_and_is_idempotent()
    {
        await db.RunScriptAsync("schema/0001_InitialSchema.sql"); // 第二次執行不得出錯
        await db.RunScriptAsync("schema/0002_RuntimeRole.sql");
        Assert.Equal(14, await db.ScalarAsync<int>("SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'app'"));
        Assert.Equal(1, await db.ScalarAsync<int>("SELECT COUNT(*) FROM dbo.__EFMigrationsHistory"));
        foreach (var table in AppTables)
        {
            Assert.Equal(1, await db.ScalarAsync<int>($"SELECT COUNT(*) FROM sys.tables WHERE name = '{table}' AND SCHEMA_NAME(schema_id) = 'app'"));
        }
    }

    [LocalDbFact]
    public async Task Each_user_sees_only_own_rows_and_anonymous_sees_nothing()
    {
        Guid a = Guid.NewGuid(), b = Guid.NewGuid();
        await SeedUserAsync(a, "A");
        await SeedUserAsync(b, "B");

        await using (var ctx = db.Context(a))
        {
            Assert.Single(await ctx.UserProfiles.ToListAsync());
            var snippets = await ctx.Snippets.Include(s => s.Files).Include(s => s.SnippetTags).ToListAsync();
            Assert.Single(snippets);
            Assert.All(snippets, s => Assert.Equal(a, s.UserId));
            Assert.Equal(2, snippets[0].Files.Count);
            Assert.All(await ctx.SnippetFiles.ToListAsync(), f => Assert.Equal(a, f.UserId));
            Assert.All(await ctx.ChallengeAnswers.ToListAsync(), x => Assert.Equal(a, x.UserId));
            Assert.All(await ctx.ProjectVersions.ToListAsync(), x => Assert.Equal(a, x.UserId));
            // 直接以 ID 查別人的資料也查不到（API 應回 404）
            var bSnippet = await db.ScalarAsync<Guid>($"SELECT TOP 1 Id FROM app.Snippets WHERE UserId = '{b}'");
            Assert.Null(await ctx.Snippets.FirstOrDefaultAsync(s => s.Id == bSnippet));
        }

        await using (var anon = db.Context(null))
        {
            Assert.Empty(await anon.UserProfiles.ToListAsync());
            Assert.Empty(await anon.Snippets.ToListAsync());
            Assert.Empty(await anon.Notes.ToListAsync());
            Assert.Empty(await anon.ChallengeAnswers.ToListAsync());
        }
    }

    [LocalDbFact]
    public async Task SaveChanges_rejects_writes_for_another_user_or_anonymous()
    {
        Guid a = Guid.NewGuid(), b = Guid.NewGuid();
        await SeedUserAsync(a, "A");
        await using (var ctx = db.Context(a))
        {
            ctx.Notes.Add(new Note { UserId = b, Title = "x", BodyMarkdown = "x" });
            await Assert.ThrowsAsync<OwnershipViolationException>(() => ctx.SaveChangesAsync());
        }

        await using (var anon = db.Context(null))
        {
            anon.Notes.Add(new Note { UserId = a, Title = "x", BodyMarkdown = "x" });
            await Assert.ThrowsAsync<OwnershipViolationException>(() => anon.SaveChangesAsync());
        }

        await using (var ctx = db.Context(a))
        {
            var note = await ctx.Notes.FirstAsync();
            note.UserId = b;
            await Assert.ThrowsAsync<OwnershipViolationException>(() => ctx.SaveChangesAsync());
        }
    }

    [LocalDbFact]
    public async Task Composite_foreign_keys_block_cross_user_links()
    {
        Guid a = Guid.NewGuid(), b = Guid.NewGuid();
        var sa = await SeedUserAsync(a, "A");
        var sb = await SeedUserAsync(b, "B");
        // A 的 Snippet 掛上 B 的標籤：即使繞過 EF 直接寫 SQL，資料庫也會拒絕
        var ex = await Assert.ThrowsAsync<SqlException>(() => db.RunSqlAsync(
            $"INSERT INTO app.SnippetTags (UserId, SnippetId, TagId) VALUES ('{a}', '{sa.Snippet}', '{sb.Tag}');"));
        Assert.Equal(547, ex.Number); // FOREIGN KEY 衝突
        ex = await Assert.ThrowsAsync<SqlException>(() => db.RunSqlAsync(
            $"INSERT INTO app.Bookmarks (Id, UserId, CollectionId, ArticleId, ChapterId, Anchor, CreatedAt) VALUES (NEWID(), '{a}', '{sb.Collection}', 'O01', 'CH08', '', SYSUTCDATETIME());"));
        Assert.Equal(547, ex.Number);
        ex = await Assert.ThrowsAsync<SqlException>(() => db.RunSqlAsync(
            $"INSERT INTO app.SnippetFiles (Id, UserId, SnippetId, FileName, Language, Content, SortOrder, CreatedAt, UpdatedAt) VALUES (NEWID(), '{a}', '{sb.Snippet}', 'x.cs', 'csharp', '', 0, SYSUTCDATETIME(), SYSUTCDATETIME());"));
        Assert.Equal(547, ex.Number);
    }

    [LocalDbFact]
    public async Task Unique_and_check_constraints_hold()
    {
        var a = Guid.NewGuid();
        await SeedUserAsync(a, "A");
        var request = Guid.NewGuid();
        await using (var ctx = db.Context(a))
        {
            ctx.Notes.Add(new Note { UserId = a, Title = "1", BodyMarkdown = "x", ClientRequestId = request });
            ctx.Notes.Add(new Note { UserId = a, Title = "2", BodyMarkdown = "x" }); // 多筆 NULL 允許
            ctx.Notes.Add(new Note { UserId = a, Title = "3", BodyMarkdown = "x" });
            await ctx.SaveChangesAsync();
        }

        async Task Fails(Action<ArchitectDbContext> add)
        {
            await using var ctx = db.Context(a);
            add(ctx);
            await Assert.ThrowsAsync<DbUpdateException>(() => ctx.SaveChangesAsync());
        }

        await Fails(c => c.Notes.Add(new Note { UserId = a, Title = "重送", BodyMarkdown = "x", ClientRequestId = request }));
        await Fails(c => c.Tags.Add(new Tag { UserId = a, Name = "mvc", NormalizedName = "MVC" }));
        await Fails(c => c.Bookmarks.Add(new Bookmark { UserId = a, ArticleId = "M04", ChapterId = "CH08" }));
        await Fails(c => c.Collections.Add(new Collection { UserId = a, Name = "最愛" }));
        await Fails(c => c.Notes.Add(new Note { UserId = a, Title = "長", BodyMarkdown = new string('x', Limits.NoteBodyChars + 1) }));
        await Fails(c => c.LearningProgress.Add(new LearningProgress { UserId = a, ArticleId = "O01", ChapterId = "CH08", Status = ProgressStatus.Completed }));
        await Fails(c => c.ReadingHistory.Add(new ReadingHistory { UserId = a, ArticleId = "O02", ChapterId = "Chapter8", ReadCount = 1 }));
        await Fails(c => c.ChallengeAttempts.Add(new ChallengeAttempt
        {
            UserId = a, ChallengeId = "X", ChapterId = "CH08", ChallengeVersion = "v1", ClientRequestId = Guid.NewGuid(),
            StartedAt = DateTime.UtcNow, SubmittedAt = DateTime.UtcNow, Score = 3, MaxScore = 2,
        }));
        // 不同使用者可以使用相同的標籤名稱
        var b = Guid.NewGuid();
        await using (var ctx = db.Context(b))
        {
            ctx.UserProfiles.Add(new UserProfile { UserId = b, DisplayName = "B" });
            ctx.Tags.Add(new Tag { UserId = b, Name = "MVC", NormalizedName = "MVC" });
            await ctx.SaveChangesAsync();
        }
    }

    [LocalDbFact]
    public async Task Concurrent_edits_are_detected_and_timestamps_maintained()
    {
        var a = Guid.NewGuid();
        await SeedUserAsync(a, "A");
        await using var first = db.Context(a);
        await using var second = db.Context(a);
        var s1 = await first.Snippets.FirstAsync();
        var s2 = await second.Snippets.FirstAsync();
        var created = s1.CreatedAt;
        await Task.Delay(20);
        s1.Title = "第一個分頁";
        await first.SaveChangesAsync();
        Assert.True(s1.UpdatedAt > created);
        Assert.Equal(created, s1.CreatedAt);
        s2.Title = "第二個分頁";
        await Assert.ThrowsAsync<DbUpdateConcurrencyException>(() => second.SaveChangesAsync());
    }

    [LocalDbFact]
    public async Task Aggregate_cascade_and_profile_no_action()
    {
        var a = Guid.NewGuid();
        var seeded = await SeedUserAsync(a, "A");
        await using (var ctx = db.Context(a))
        {
            ctx.Snippets.Remove(await ctx.Snippets.FirstAsync(s => s.Id == seeded.Snippet));
            await ctx.SaveChangesAsync();
        }

        Assert.Equal(0, await db.ScalarAsync<int>($"SELECT COUNT(*) FROM app.SnippetFiles WHERE SnippetId = '{seeded.Snippet}'"));
        Assert.Equal(0, await db.ScalarAsync<int>($"SELECT COUNT(*) FROM app.SnippetTags WHERE SnippetId = '{seeded.Snippet}'"));
        Assert.Equal(1, await db.ScalarAsync<int>($"SELECT COUNT(*) FROM app.Tags WHERE Id = '{seeded.Tag}'"));
        // 直接刪除使用者：被 NO ACTION 外鍵擋下，必須走刪除流程
        var ex = await Assert.ThrowsAsync<SqlException>(() => db.RunSqlAsync($"DELETE FROM app.UserProfiles WHERE UserId = '{a}';"));
        Assert.Equal(547, ex.Number);
        // 資料夾仍有書籤時不能刪（NO ACTION）：API 要先移出書籤
        ex = await Assert.ThrowsAsync<SqlException>(() => db.RunSqlAsync($"DELETE FROM app.Collections WHERE Id = '{seeded.Collection}';"));
        Assert.Equal(547, ex.Number);
    }

    [LocalDbFact]
    public async Task Delete_user_script_removes_only_that_user()
    {
        Guid a = Guid.NewGuid(), b = Guid.NewGuid();
        await SeedUserAsync(a, "A");
        await SeedUserAsync(b, "B");
        await db.RunScriptAsync("scripts/delete-user-data.sql",
            sql => sql.Replace("'00000000-0000-0000-0000-000000000000'", $"'{a}'"));
        foreach (var table in AppTables)
        {
            Assert.Equal(0, await db.ScalarAsync<int>($"SELECT COUNT(*) FROM app.[{table}] WHERE UserId = '{a}'"));
            Assert.True(await db.ScalarAsync<int>($"SELECT COUNT(*) FROM app.[{table}] WHERE UserId = '{b}'") > 0, table);
        }
    }

    [LocalDbFact]
    public async Task Runtime_role_has_dml_only_where_needed()
    {
        async Task<int> As(string check) => await db.ScalarAsync<int>(
            $"EXECUTE AS USER = 'architect-api'; DECLARE @r int = ({check}); REVERT; SELECT @r;");

        Assert.Equal(1, await As("SELECT HAS_PERMS_BY_NAME('app.Snippets', 'OBJECT', 'SELECT')"));
        Assert.Equal(1, await As("SELECT HAS_PERMS_BY_NAME('app.Snippets', 'OBJECT', 'INSERT')"));
        Assert.Equal(1, await As("SELECT HAS_PERMS_BY_NAME('app.Snippets', 'OBJECT', 'UPDATE')"));
        Assert.Equal(1, await As("SELECT HAS_PERMS_BY_NAME('app.Snippets', 'OBJECT', 'DELETE')"));
        foreach (var immutable in new[] { "ChallengeAttempts", "ChallengeAnswers", "ProjectVersions", "SnippetTags" })
        {
            Assert.Equal(0, await As($"SELECT HAS_PERMS_BY_NAME('app.{immutable}', 'OBJECT', 'UPDATE')"));
        }

        Assert.Equal(0, await As("SELECT HAS_PERMS_BY_NAME('dbo.__EFMigrationsHistory', 'OBJECT', 'SELECT')"));
        Assert.Equal(0, await As("SELECT HAS_PERMS_BY_NAME(DB_NAME(), 'DATABASE', 'CREATE TABLE')"));
        Assert.Equal(0, await As("SELECT HAS_PERMS_BY_NAME(DB_NAME(), 'DATABASE', 'ALTER ANY SCHEMA')"));
        Assert.Equal(0, await As("SELECT IS_ROLEMEMBER('db_owner')"));

        var ex = await Assert.ThrowsAsync<SqlException>(() => db.RunSqlAsync(
            "EXECUTE AS USER = 'architect-api'; BEGIN TRY CREATE TABLE app.Hack (i int); END TRY BEGIN CATCH REVERT; THROW; END CATCH; REVERT;"));
        Assert.Contains(ex.Number, new[] { 262, 2760, 15151 }); // CREATE TABLE permission denied
        ex = await Assert.ThrowsAsync<SqlException>(() => db.RunSqlAsync(
            "EXECUTE AS USER = 'architect-api'; BEGIN TRY UPDATE app.ChallengeAttempts SET Score = 0; END TRY BEGIN CATCH REVERT; THROW; END CATCH; REVERT;"));
        Assert.Equal(229, ex.Number); // permission denied
    }
}

/// <summary>Rollback script 在獨立的資料庫驗證，不影響上面的測試。</summary>
[Collection("localdb")]
public sealed class SchemaRollbackLocalDbTests(LocalDbDatabase db) : IClassFixture<LocalDbDatabase>
{
    [LocalDbFact]
    public async Task Rollback_scripts_remove_role_and_tables()
    {
        await db.RunScriptAsync("schema/0002_RuntimeRole.rollback.sql");
        Assert.Equal(0, await db.ScalarAsync<int>("SELECT COUNT(*) FROM sys.database_principals WHERE name = 'app_runtime'"));
        Assert.Equal(1, await db.ScalarAsync<int>("SELECT COUNT(*) FROM sys.database_principals WHERE name = 'architect-api'"));
        await db.RunScriptAsync("schema/0001_InitialSchema.rollback.sql");
        Assert.Equal(0, await db.ScalarAsync<int>("SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'app'"));
        Assert.Equal(0, await db.ScalarAsync<int>("SELECT COUNT(*) FROM dbo.__EFMigrationsHistory"));
        // 再次套用（復原後可以重新部署）
        await db.RunScriptAsync("schema/0001_InitialSchema.sql");
        Assert.Equal(14, await db.ScalarAsync<int>("SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'app'"));
    }
}
