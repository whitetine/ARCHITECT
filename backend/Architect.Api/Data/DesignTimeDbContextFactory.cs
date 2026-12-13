using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Design;

namespace Architect.Api.Data;

/// <summary>
/// dotnet ef 使用（產生 Migration 與 SQL script）。產生 script 不需要連線；
/// 只有在本機對 LocalDB 套用時才會用到 ARCHITECT_MIGRATIONS_CONNECTION（不得指向正式 Azure SQL，P51C-D10）。
/// </summary>
public sealed class DesignTimeDbContextFactory : IDesignTimeDbContextFactory<ArchitectDbContext>
{
    public ArchitectDbContext CreateDbContext(string[] args)
    {
        var connection = Environment.GetEnvironmentVariable("ARCHITECT_MIGRATIONS_CONNECTION")
                         ?? "Server=(localdb)\\MSSQLLocalDB;Database=ArchitectDev;Integrated Security=True;TrustServerCertificate=True";
        var options = new DbContextOptionsBuilder<ArchitectDbContext>()
            .UseSqlServer(connection, sql => sql.MigrationsHistoryTable("__EFMigrationsHistory", "dbo"))
            .Options;
        return new ArchitectDbContext(options, AnonymousCurrentUser.Instance);
    }
}
