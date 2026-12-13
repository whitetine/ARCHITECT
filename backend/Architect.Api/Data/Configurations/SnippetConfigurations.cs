using Architect.Api.Models;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;

namespace Architect.Api.Data.Configurations;

internal sealed class SnippetConfiguration : IEntityTypeConfiguration<Snippet>
{
    public void Configure(EntityTypeBuilder<Snippet> b)
    {
        b.ToTable("Snippets", t =>
        {
            t.HasCheckConstraint("CK_Snippets_Description", $"[DescriptionMarkdown] IS NULL OR LEN([DescriptionMarkdown]) <= {Limits.SnippetDescriptionChars}");
            t.HasCheckConstraint("CK_Snippets_ChapterId", $"[ChapterId] IS NULL OR [ChapterId] {Conventions.ChapterIdCheck}");
        });
        b.HasKey(x => x.Id);
        b.HasAlternateKey(x => new { x.UserId, x.Id });
        b.Property(x => x.Title).HasMaxLength(Limits.Title);
        b.Property(x => x.ArticleId).AsciiId(Limits.ArticleId);
        b.Property(x => x.ChapterId).AsciiId(Limits.ChapterId);
        b.Property(x => x.RowVersion).IsRowVersion();
        b.HasIndex(x => new { x.UserId, x.UpdatedAt });
        b.HasIndex(x => new { x.UserId, x.IsFavorite, x.UpdatedAt });
        b.HasIndex(x => new { x.UserId, x.ArticleId });
        b.HasIndex(x => new { x.UserId, x.ClientRequestId }).IsUnique();
        b.OwnedBy();
    }
}

internal sealed class SnippetFileConfiguration : IEntityTypeConfiguration<SnippetFile>
{
    public void Configure(EntityTypeBuilder<SnippetFile> b)
    {
        b.ToTable("SnippetFiles", t =>
        {
            t.HasCheckConstraint("CK_SnippetFiles_Content", $"LEN([Content]) <= {Limits.SnippetFileChars}");
            t.HasCheckConstraint("CK_SnippetFiles_FileName", "LEN([FileName]) > 0");
        });
        b.HasKey(x => x.Id);
        b.Property(x => x.FileName).HasMaxLength(Limits.FileName);
        b.Property(x => x.Language).AsciiId(Limits.Language);
        b.HasIndex(x => new { x.SnippetId, x.FileName }).IsUnique();
        // 複合外鍵：檔案與 Snippet 屬於同一使用者；刪除 Snippet 連鎖刪除檔案（同一聚合）
        b.HasOne(x => x.Snippet).WithMany(s => s.Files)
            .HasForeignKey(x => new { x.UserId, x.SnippetId })
            .HasPrincipalKey(s => new { s.UserId, s.Id })
            .OnDelete(DeleteBehavior.Cascade);
    }
}

internal sealed class TagConfiguration : IEntityTypeConfiguration<Tag>
{
    public void Configure(EntityTypeBuilder<Tag> b)
    {
        b.ToTable("Tags", t => t.HasCheckConstraint("CK_Tags_Name", "LEN([Name]) > 0"));
        b.HasKey(x => x.Id);
        b.HasAlternateKey(x => new { x.UserId, x.Id });
        b.Property(x => x.Name).HasMaxLength(Limits.TagName);
        b.Property(x => x.NormalizedName).HasMaxLength(Limits.TagName);
        b.HasIndex(x => new { x.UserId, x.NormalizedName }).IsUnique();
        b.OwnedBy();
    }
}

internal sealed class SnippetTagConfiguration : IEntityTypeConfiguration<SnippetTag>
{
    public void Configure(EntityTypeBuilder<SnippetTag> b)
    {
        b.ToTable("SnippetTags");
        b.HasKey(x => new { x.SnippetId, x.TagId });
        b.HasIndex(x => new { x.UserId, x.TagId });
        // 兩個複合外鍵共用 UserId：Snippet 與標籤必須屬於同一使用者。
        // 兩條連鎖刪除路徑來自不同的資料表（Snippets、Tags），而且兩者都不從 UserProfiles 連鎖，
        // 因此不會觸發 SQL Server 的「多重連鎖路徑」限制（LocalDB 實測）。
        b.HasOne(x => x.Snippet).WithMany(s => s.SnippetTags)
            .HasForeignKey(x => new { x.UserId, x.SnippetId })
            .HasPrincipalKey(s => new { s.UserId, s.Id })
            .OnDelete(DeleteBehavior.Cascade);
        b.HasOne(x => x.Tag).WithMany(t => t.SnippetTags)
            .HasForeignKey(x => new { x.UserId, x.TagId })
            .HasPrincipalKey(t => new { t.UserId, t.Id })
            .OnDelete(DeleteBehavior.Cascade);
    }
}
