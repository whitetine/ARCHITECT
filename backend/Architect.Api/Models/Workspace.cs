namespace Architect.Api.Models;

/// <summary>Architecture Playground 的個人作品。</summary>
public sealed class PlaygroundProject : IOwnedEntity, ICreatedAt, IUpdatedAt
{
    public Guid Id { get; set; }
    public Guid UserId { get; set; }
    public string Title { get; set; } = "";
    public string? Description { get; set; }
    public string? TemplateId { get; set; }
    public int LatestVersionNo { get; set; }
    public DateTime CreatedAt { get; set; }
    public DateTime UpdatedAt { get; set; }
    public byte[] RowVersion { get; set; } = [];
    public List<ProjectVersion> Versions { get; set; } = [];
}

/// <summary>作品的一個儲存版本（只新增不修改）；API 只保留最近 20 個版本。</summary>
public sealed class ProjectVersion : IOwnedEntity, ICreatedAt
{
    public Guid UserId { get; set; }
    public Guid ProjectId { get; set; }
    public PlaygroundProject? Project { get; set; }
    public int VersionNo { get; set; }
    public string ContentJson { get; set; } = "";
    public string? Note { get; set; }
    public Guid? ClientRequestId { get; set; }
    public DateTime CreatedAt { get; set; }
}
