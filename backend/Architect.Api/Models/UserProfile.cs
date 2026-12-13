namespace Architect.Api.Models;

/// <summary>
/// 使用者資料的擁有者根節點。UserId 與日後會員系統的使用者 ID 相同（ASP.NET Core Identity 的
/// IdentityUser&lt;Guid&gt;.Id 或外部登入對應的內部 ID）；會員階段再加上指向身分資料表的外鍵（P51C-D2）。
/// </summary>
public sealed class UserProfile : ICreatedAt, IUpdatedAt
{
    public Guid UserId { get; set; }
    public string DisplayName { get; set; } = "";
    public DateTime CreatedAt { get; set; }
    public DateTime UpdatedAt { get; set; }
    /// <summary>使用者申請刪除帳號的時間；實際刪除由 database/scripts/delete-user-data.sql 的流程執行。</summary>
    public DateTime? DeletionRequestedAt { get; set; }
    public byte[] RowVersion { get; set; } = [];
}
