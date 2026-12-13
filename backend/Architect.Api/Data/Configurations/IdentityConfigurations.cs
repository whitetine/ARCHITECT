using Architect.Api.Models;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;

namespace Architect.Api.Data.Configurations;

internal static class Conventions
{
    /// <summary>文章、章節、題目 ID 都是 ASCII（O01、K-model-binding、CH08）。</summary>
    public static PropertyBuilder<TProperty> AsciiId<TProperty>(this PropertyBuilder<TProperty> p, int length)
        => p.HasMaxLength(length).IsUnicode(false);

    /// <summary>根節點資料表連到 UserProfiles；刪除使用者不連鎖刪除（NO ACTION），由刪除流程依序處理（P51C-D5）。</summary>
    public static void OwnedBy<T>(this EntityTypeBuilder<T> b) where T : class, IOwnedEntity
        => b.HasOne<UserProfile>().WithMany().HasForeignKey(e => e.UserId).OnDelete(DeleteBehavior.NoAction);

    public const string ChapterIdCheck = "LIKE 'CH[0-9][0-9]'";
}

internal sealed class UserProfileConfiguration : IEntityTypeConfiguration<UserProfile>
{
    public void Configure(EntityTypeBuilder<UserProfile> b)
    {
        b.ToTable("UserProfiles", t => t.HasCheckConstraint("CK_UserProfiles_DisplayName", "LEN([DisplayName]) > 0"));
        b.HasKey(p => p.UserId);
        b.Property(p => p.UserId).ValueGeneratedNever();
        b.Property(p => p.DisplayName).HasMaxLength(Limits.DisplayName);
        b.Property(p => p.RowVersion).IsRowVersion();
    }
}
