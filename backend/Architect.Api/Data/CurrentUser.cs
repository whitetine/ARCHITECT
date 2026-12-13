namespace Architect.Api.Data;

/// <summary>目前請求的終端使用者（不是 App Service 的 Managed Identity）。會員系統完成前一律為 null。</summary>
public interface ICurrentUser
{
    Guid? UserId { get; }
}

/// <summary>尚未登入：查詢不到任何使用者資料，也不能寫入（fail closed）。</summary>
public sealed class AnonymousCurrentUser : ICurrentUser
{
    public static readonly AnonymousCurrentUser Instance = new();

    public Guid? UserId => null;
}

/// <summary>寫入的資料不屬於目前使用者時拋出；代表程式錯誤或越權嘗試，API 應回 404／403 而不是 500。</summary>
public sealed class OwnershipViolationException(string message) : InvalidOperationException(message);
