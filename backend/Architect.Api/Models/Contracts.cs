namespace Architect.Api.Models;

/// <summary>屬於單一使用者的資料。API 只能以伺服器驗證過的身分設定 UserId，不接受前端傳入（P51C-D6）。</summary>
public interface IOwnedEntity
{
    Guid UserId { get; set; }
}

/// <summary>建立時間（UTC），由 ArchitectDbContext.SaveChanges 設定。</summary>
public interface ICreatedAt
{
    DateTime CreatedAt { get; set; }
}

/// <summary>修改時間（UTC），由 ArchitectDbContext.SaveChanges 設定。</summary>
public interface IUpdatedAt
{
    DateTime UpdatedAt { get; set; }
}

/// <summary>學習進度狀態；資料庫以 tinyint 儲存並以 CHECK 限制。</summary>
public enum ProgressStatus : byte
{
    InProgress = 1,
    Completed = 2,
}

/// <summary>欄位長度與內容上限：同時用於 EF 設定、資料庫 CHECK 與後續 API 驗證。</summary>
public static class Limits
{
    public const int ArticleId = 64;      // 例如 O01、K-model-binding、CH09-O01（ASCII）
    public const int ChapterId = 8;       // 例如 CH08
    public const int ChallengeId = 64;
    public const int QuestionId = 64;
    public const int Anchor = 100;        // 文章內標題錨點
    public const int DisplayName = 50;
    public const int Title = 200;
    public const int CollectionName = 100;
    public const int ShortText = 500;
    public const int Description = 1000;
    public const int TagName = 50;
    public const int FileName = 255;
    public const int Language = 32;
    public const int ChallengeVersion = 64;
    public const int AnswerJson = 4000;
    public const int NoteBodyChars = 50_000;
    public const int SnippetDescriptionChars = 20_000;
    public const int SnippetFileChars = 200_000;
    public const int ProjectContentChars = 500_000;
}
