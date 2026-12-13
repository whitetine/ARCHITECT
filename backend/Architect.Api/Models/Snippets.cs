namespace Architect.Api.Models;

/// <summary>Snippet Studio 的程式碼片段（可含多個檔案）。目前一律私人。</summary>
public sealed class Snippet : IOwnedEntity, ICreatedAt, IUpdatedAt
{
    public Guid Id { get; set; }
    public Guid UserId { get; set; }
    public string Title { get; set; } = "";
    public string? DescriptionMarkdown { get; set; }
    public bool IsFavorite { get; set; }
    public string? ArticleId { get; set; }
    public string? ChapterId { get; set; }
    public Guid? ClientRequestId { get; set; }
    public DateTime CreatedAt { get; set; }
    public DateTime UpdatedAt { get; set; }
    /// <summary>整個 Snippet（含檔案與標籤）的並行控制版本；修改檔案時也要更新 Snippet。</summary>
    public byte[] RowVersion { get; set; } = [];
    public List<SnippetFile> Files { get; set; } = [];
    public List<SnippetTag> SnippetTags { get; set; } = [];
}

/// <summary>Snippet 內的一個檔案。UserId 與父 Snippet 相同（複合外鍵保證），讓每張資料表都能直接以 UserId 過濾。</summary>
public sealed class SnippetFile : IOwnedEntity, ICreatedAt, IUpdatedAt
{
    public Guid Id { get; set; }
    public Guid UserId { get; set; }
    public Guid SnippetId { get; set; }
    public Snippet? Snippet { get; set; }
    public string FileName { get; set; } = "";
    /// <summary>程式語言代碼（例如 csharp、cshtml、sql、javascript），由 API 以允許清單驗證。</summary>
    public string Language { get; set; } = "";
    public string Content { get; set; } = "";
    public int SortOrder { get; set; }
    public DateTime CreatedAt { get; set; }
    public DateTime UpdatedAt { get; set; }
}

/// <summary>使用者自己的標籤；NormalizedName 用來保證同一使用者不重複。</summary>
public sealed class Tag : IOwnedEntity, ICreatedAt
{
    public Guid Id { get; set; }
    public Guid UserId { get; set; }
    public string Name { get; set; } = "";
    public string NormalizedName { get; set; } = "";
    public DateTime CreatedAt { get; set; }
    public List<SnippetTag> SnippetTags { get; set; } = [];
}

/// <summary>Snippet 與標籤的多對多。UserId 參與兩個複合外鍵，保證 Snippet 與標籤屬於同一使用者。</summary>
public sealed class SnippetTag : IOwnedEntity
{
    public Guid UserId { get; set; }
    public Guid SnippetId { get; set; }
    public Snippet? Snippet { get; set; }
    public Guid TagId { get; set; }
    public Tag? Tag { get; set; }
}
