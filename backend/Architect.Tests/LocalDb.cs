using System.Text.RegularExpressions;
using Architect.Api.Data;
using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;

namespace Architect.Tests;

/// <summary>需要 SQL Server LocalDB 的整合測試：只在 Windows 本機執行；CI（環境變數 CI）與非 Windows 自動略過。</summary>
public sealed class LocalDbFactAttribute : FactAttribute
{
    public LocalDbFactAttribute()
    {
        if (!OperatingSystem.IsWindows())
        {
            Skip = "LocalDB 只在 Windows 提供";
        }
        else if (!string.IsNullOrEmpty(Environment.GetEnvironmentVariable("CI")))
        {
            Skip = "CI 不連任何資料庫（P51C-D12）";
        }
        else if (Environment.GetEnvironmentVariable("ARCHITECT_SKIP_LOCALDB") == "1")
        {
            Skip = "ARCHITECT_SKIP_LOCALDB=1";
        }
    }
}

public sealed class TestUser(Guid? id) : ICurrentUser
{
    public Guid? UserId { get; } = id;
}

/// <summary>
/// 每次測試執行建立一個全新的 LocalDB 資料庫（ArchitectTest_隨機），套用 database/schema 的 SQL script，
/// 結束時刪除。只使用 (localdb)\MSSQLLocalDB 的新資料庫，不碰任何既有資料庫或 .mdf 檔。
/// </summary>
public sealed class LocalDbDatabase : IAsyncLifetime
{
    private const string Server = @"Server=(localdb)\MSSQLLocalDB;Integrated Security=True;TrustServerCertificate=True;Connect Timeout=60";
    public string Name { get; } = $"ArchitectTest_{Guid.NewGuid():N}";
    public string ConnectionString => $"{Server};Database={Name}";
    private bool _created;

    public static string Repo([System.Runtime.CompilerServices.CallerFilePath] string here = "")
        => Path.GetFullPath(Path.Combine(Path.GetDirectoryName(here)!, "..", ".."));

    public static string Script(string relative) => Path.Combine(Repo(), "database", relative);

    public async Task InitializeAsync()
    {
        if (!OperatingSystem.IsWindows() || !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("CI")))
        {
            return; // 測試本身會被 LocalDbFact 略過
        }

        await ExecuteAsync($"{Server};Database=master", $"CREATE DATABASE [{Name}];");
        _created = true;
        await RunScriptAsync("schema/0001_InitialSchema.sql");
        // 模擬 Azure 的 [architect-api]（FROM EXTERNAL PROVIDER 在 LocalDB 不可用，改用 WITHOUT LOGIN 的同名使用者）
        await ExecuteAsync(ConnectionString, "CREATE USER [architect-api] WITHOUT LOGIN;");
        await RunScriptAsync("schema/0002_RuntimeRole.sql");
    }

    public async Task DisposeAsync()
    {
        if (!_created)
        {
            return;
        }

        SqlConnection.ClearAllPools();
        await ExecuteAsync($"{Server};Database=master",
            $"ALTER DATABASE [{Name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [{Name}];");
    }

    public Task RunScriptAsync(string relative, Func<string, string>? transform = null)
    {
        var text = File.ReadAllText(Script(relative));
        return RunSqlAsync(transform is null ? text : transform(text));
    }

    public async Task RunSqlAsync(string sql)
    {
        foreach (var batch in Regex.Split(sql, @"^\s*GO\s*$", RegexOptions.Multiline))
        {
            if (!string.IsNullOrWhiteSpace(batch))
            {
                await ExecuteAsync(ConnectionString, batch);
            }
        }
    }

    public static async Task ExecuteAsync(string connectionString, string sql)
    {
        await using var conn = new SqlConnection(connectionString);
        await conn.OpenAsync();
        await using var cmd = new SqlCommand(sql, conn) { CommandTimeout = 120 };
        await cmd.ExecuteNonQueryAsync();
    }

    public async Task<T> ScalarAsync<T>(string sql)
    {
        await using var conn = new SqlConnection(ConnectionString);
        await conn.OpenAsync();
        await using var cmd = new SqlCommand(sql, conn);
        return (T)(await cmd.ExecuteScalarAsync())!;
    }

    public ArchitectDbContext Context(Guid? user) => new(
        new DbContextOptionsBuilder<ArchitectDbContext>()
            .UseSqlServer(ConnectionString, sql => sql.MigrationsHistoryTable("__EFMigrationsHistory", "dbo"))
            .Options,
        new TestUser(user));
}
