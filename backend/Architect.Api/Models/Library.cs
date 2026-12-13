namespace Architect.Api.Models;

/// <summary>收藏資料夾。</summary>
public sealed class Collection : IOwnedEntity, ICreatedAt, IUpdatedAt
{
    public Guid Id { get; set; }
    public Guid UserId { get; set; }
    public string Name { get; set; } = "";
    public string? Description { get; set; }
    public int SortOrder { get; set; }
    public DateTime CreatedAt { get; set; }
    public DateTime UpdatedAt { get; set; }
    public byte[] RowVersion { get; set; } = [];
    public List<Bookmark> Bookmarks { get; set; } = [];
}

/// <summary>文章書籤；可放進一個收藏資料夾（同一使用者，由複合外鍵保證）。</summary>
public sealed class Bookmark : IOwnedEntity, ICreatedAt
{
    public Guid Id { get; set; }
    public Guid UserId { get; set; }
    public Guid? CollectionId { get; set; }
    public Collection? Collection { get; set; }
    public string ArticleId { get; set; } = "";
    public string ChapterId { get; set; } = "";
    /// <summary>文章內標題錨點；空字串代表整篇文章。</summary>
    public string Anchor { get; set; } = "";
    public string? Note { get; set; }
    public DateTime CreatedAt { get; set; }
}

/// <summary>個人筆記（Markdown）；可關聯一篇文章。</summary>
public sealed class Note : IOwnedEntity, ICreatedAt, IUpdatedAt
{
    public Guid Id { get; set; }
    public Guid UserId { get; set; }
    public string? ArticleId { get; set; }
    public string? ChapterId { get; set; }
    public string Title { get; set; } = "";
    public string BodyMarkdown { get; set; } = "";
    /// <summary>前端產生的請求 ID：重送同一個建立請求不會產生第二筆（防重複提交）。</summary>
    public Guid? ClientRequestId { get; set; }
    public DateTime CreatedAt { get; set; }
    public DateTime UpdatedAt { get; set; }
    public byte[] RowVersion { get; set; } = [];
}

/// <summary>閱讀紀錄：每位使用者每篇文章一列（更新而非累加），資料量有上限。</summary>
public sealed class ReadingHistory : IOwnedEntity
{
    public Guid UserId { get; set; }
    public string ArticleId { get; set; } = "";
    public string ChapterId { get; set; } = "";
    public DateTime FirstReadAt { get; set; }
    public DateTime LastReadAt { get; set; }
    public int ReadCount { get; set; }
    public string? LastAnchor { get; set; }
}
