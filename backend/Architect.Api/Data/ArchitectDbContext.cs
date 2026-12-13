using System.Linq.Expressions;
using Architect.Api.Models;
using Microsoft.EntityFrameworkCore;

namespace Architect.Api.Data;

/// <summary>
/// ARCHITECT 正式後端的 EF Core 10 DbContext（Phase 5.1C 設計，尚未套用到 Azure SQL）。
/// - 所有資料表在 app schema；Migration 歷史在 dbo，Runtime 身分沒有權限（P51C-D9）。
/// - 每張使用者資料表都有 UserId，全域查詢篩選只回傳目前使用者的資料；未登入時什麼都查不到。
/// - SaveChanges 拒絕寫入不屬於目前使用者的資料，並設定 CreatedAt／UpdatedAt（UTC）。
/// </summary>
public sealed class ArchitectDbContext(DbContextOptions<ArchitectDbContext> options, ICurrentUser currentUser)
    : DbContext(options)
{
    public const string Schema = "app";

    /// <summary>查詢篩選使用的目前使用者；EF 會以參數方式帶入，每個 DbContext 實例各自計算。</summary>
    public Guid? CurrentUserId => currentUser.UserId;

    public DbSet<UserProfile> UserProfiles => Set<UserProfile>();
    public DbSet<Collection> Collections => Set<Collection>();
    public DbSet<Bookmark> Bookmarks => Set<Bookmark>();
    public DbSet<Note> Notes => Set<Note>();
    public DbSet<ReadingHistory> ReadingHistory => Set<ReadingHistory>();
    public DbSet<Snippet> Snippets => Set<Snippet>();
    public DbSet<SnippetFile> SnippetFiles => Set<SnippetFile>();
    public DbSet<Tag> Tags => Set<Tag>();
    public DbSet<SnippetTag> SnippetTags => Set<SnippetTag>();
    public DbSet<LearningProgress> LearningProgress => Set<LearningProgress>();
    public DbSet<ChallengeAttempt> ChallengeAttempts => Set<ChallengeAttempt>();
    public DbSet<ChallengeAnswer> ChallengeAnswers => Set<ChallengeAnswer>();
    public DbSet<PlaygroundProject> PlaygroundProjects => Set<PlaygroundProject>();
    public DbSet<ProjectVersion> ProjectVersions => Set<ProjectVersion>();

    protected override void ConfigureConventions(ModelConfigurationBuilder builder)
    {
        builder.Properties<DateTime>().HaveColumnType("datetime2(3)");
        builder.Properties<DateTime?>().HaveColumnType("datetime2(3)");
        builder.Properties<decimal>().HavePrecision(7, 2);
    }

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.HasDefaultSchema(Schema);
        modelBuilder.ApplyConfigurationsFromAssembly(typeof(ArchitectDbContext).Assembly);

        modelBuilder.Entity<UserProfile>().HasQueryFilter(p => p.UserId == CurrentUserId);
        foreach (var type in modelBuilder.Model.GetEntityTypes().Where(t => typeof(IOwnedEntity).IsAssignableFrom(t.ClrType)))
        {
            var method = typeof(ArchitectDbContext).GetMethod(nameof(OwnerFilter),
                System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance)!;
            var filter = (LambdaExpression)method.MakeGenericMethod(type.ClrType).Invoke(this, null)!;
            modelBuilder.Entity(type.ClrType).HasQueryFilter(filter);
        }
    }

    private Expression<Func<T, bool>> OwnerFilter<T>() where T : class, IOwnedEntity
        => e => e.UserId == CurrentUserId;

    public override int SaveChanges(bool acceptAllChangesOnSuccess)
    {
        ApplyOwnershipAndTimestamps();
        return base.SaveChanges(acceptAllChangesOnSuccess);
    }

    public override Task<int> SaveChangesAsync(bool acceptAllChangesOnSuccess, CancellationToken cancellationToken = default)
    {
        ApplyOwnershipAndTimestamps();
        return base.SaveChangesAsync(acceptAllChangesOnSuccess, cancellationToken);
    }

    private void ApplyOwnershipAndTimestamps()
    {
        var now = DateTime.UtcNow;
        foreach (var entry in ChangeTracker.Entries())
        {
            if (entry.State is not (EntityState.Added or EntityState.Modified or EntityState.Deleted))
            {
                continue;
            }

            var owner = entry.Entity switch
            {
                IOwnedEntity o => (Guid?)o.UserId,
                UserProfile p => p.UserId,
                _ => null,
            };
            if (owner is { } userId && (CurrentUserId is null || userId != CurrentUserId))
            {
                throw new OwnershipViolationException(
                    $"{entry.Metadata.ClrType.Name} does not belong to the current user.");
            }

            if (entry.State == EntityState.Added && entry.Entity is ICreatedAt created)
            {
                created.CreatedAt = now;
            }

            if (entry.State is EntityState.Added or EntityState.Modified && entry.Entity is IUpdatedAt updated)
            {
                updated.UpdatedAt = now;
            }

            if (entry.State == EntityState.Modified)
            {
                // 建立時間與擁有者不可修改
                if (entry.Entity is ICreatedAt)
                {
                    entry.Property(nameof(ICreatedAt.CreatedAt)).IsModified = false;
                }

                if (entry.Entity is IOwnedEntity)
                {
                    var prop = entry.Property(nameof(IOwnedEntity.UserId));
                    if (prop.IsModified && !Equals(prop.OriginalValue, prop.CurrentValue))
                    {
                        throw new OwnershipViolationException("UserId cannot be changed.");
                    }
                }
            }
        }
    }
}
