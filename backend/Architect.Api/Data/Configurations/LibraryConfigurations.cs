using Architect.Api.Models;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;

namespace Architect.Api.Data.Configurations;

internal sealed class CollectionConfiguration : IEntityTypeConfiguration<Collection>
{
    public void Configure(EntityTypeBuilder<Collection> b)
    {
        b.ToTable("Collections");
        b.HasKey(c => c.Id);
        b.HasAlternateKey(c => new { c.UserId, c.Id });
        b.Property(c => c.Name).HasMaxLength(Limits.CollectionName);
        b.Property(c => c.Description).HasMaxLength(Limits.ShortText);
        b.Property(c => c.RowVersion).IsRowVersion();
        b.HasIndex(c => new { c.UserId, c.Name }).IsUnique();
        b.OwnedBy();
    }
}

internal sealed class BookmarkConfiguration : IEntityTypeConfiguration<Bookmark>
{
    public void Configure(EntityTypeBuilder<Bookmark> b)
    {
        b.ToTable("Bookmarks", t => t.HasCheckConstraint("CK_Bookmarks_ChapterId", $"[ChapterId] {Conventions.ChapterIdCheck}"));
        b.HasKey(x => x.Id);
        b.Property(x => x.ArticleId).AsciiId(Limits.ArticleId);
        b.Property(x => x.ChapterId).AsciiId(Limits.ChapterId);
        b.Property(x => x.Anchor).AsciiId(Limits.Anchor).HasDefaultValue("");
        b.Property(x => x.Note).HasMaxLength(Limits.ShortText);
        b.HasIndex(x => new { x.UserId, x.ArticleId, x.Anchor }).IsUnique();
        b.HasIndex(x => new { x.UserId, x.CollectionId });
        b.OwnedBy();
        // 複合外鍵：書籤只能放進同一使用者的資料夾。刪除資料夾前由 API 先移出書籤（NO ACTION）。
        b.HasOne(x => x.Collection).WithMany(c => c.Bookmarks)
            .HasForeignKey(x => new { x.UserId, x.CollectionId })
            .HasPrincipalKey(c => new { c.UserId, c.Id })
            .OnDelete(DeleteBehavior.NoAction);
    }
}

internal sealed class NoteConfiguration : IEntityTypeConfiguration<Note>
{
    public void Configure(EntityTypeBuilder<Note> b)
    {
        b.ToTable("Notes", t =>
        {
            t.HasCheckConstraint("CK_Notes_Body", $"LEN([BodyMarkdown]) <= {Limits.NoteBodyChars}");
            t.HasCheckConstraint("CK_Notes_ChapterId", $"[ChapterId] IS NULL OR [ChapterId] {Conventions.ChapterIdCheck}");
        });
        b.HasKey(x => x.Id);
        b.Property(x => x.ArticleId).AsciiId(Limits.ArticleId);
        b.Property(x => x.ChapterId).AsciiId(Limits.ChapterId);
        b.Property(x => x.Title).HasMaxLength(Limits.Title);
        b.Property(x => x.RowVersion).IsRowVersion();
        b.HasIndex(x => new { x.UserId, x.UpdatedAt });
        b.HasIndex(x => new { x.UserId, x.ArticleId });
        b.HasIndex(x => new { x.UserId, x.ClientRequestId }).IsUnique();
        b.OwnedBy();
    }
}

internal sealed class ReadingHistoryConfiguration : IEntityTypeConfiguration<ReadingHistory>
{
    public void Configure(EntityTypeBuilder<ReadingHistory> b)
    {
        b.ToTable("ReadingHistory", t =>
        {
            t.HasCheckConstraint("CK_ReadingHistory_ReadCount", "[ReadCount] >= 1");
            t.HasCheckConstraint("CK_ReadingHistory_ChapterId", $"[ChapterId] {Conventions.ChapterIdCheck}");
        });
        b.HasKey(x => new { x.UserId, x.ArticleId });
        b.Property(x => x.ArticleId).AsciiId(Limits.ArticleId);
        b.Property(x => x.ChapterId).AsciiId(Limits.ChapterId);
        b.Property(x => x.LastAnchor).AsciiId(Limits.Anchor);
        b.HasIndex(x => new { x.UserId, x.LastReadAt });
        b.OwnedBy();
    }
}
