namespace Architect.Api.Models;

/// <summary>每位使用者每篇文章（lesson 或 concept）一列。</summary>
public sealed class LearningProgress : IOwnedEntity, IUpdatedAt
{
    public Guid UserId { get; set; }
    public string ArticleId { get; set; } = "";
    public string ChapterId { get; set; } = "";
    public ProgressStatus Status { get; set; }
    public DateTime? CompletedAt { get; set; }
    public DateTime UpdatedAt { get; set; }
}

/// <summary>
/// 一次作答（提交時一次寫入，之後不再修改）。題目來自 Wiki，ChallengeVersion 記錄作答當時的題目版本，
/// 題目日後修改也能正確解讀舊紀錄。ClientRequestId 必填：重送同一次提交不會重複計分。
/// </summary>
public sealed class ChallengeAttempt : IOwnedEntity, ICreatedAt
{
    public Guid Id { get; set; }
    public Guid UserId { get; set; }
    public string ChallengeId { get; set; } = "";
    public string ChapterId { get; set; } = "";
    public string ChallengeVersion { get; set; } = "";
    public Guid ClientRequestId { get; set; }
    public DateTime StartedAt { get; set; }
    public DateTime SubmittedAt { get; set; }
    public decimal Score { get; set; }
    public decimal MaxScore { get; set; }
    public DateTime CreatedAt { get; set; }
    public List<ChallengeAnswer> Answers { get; set; } = [];
}

/// <summary>一題的作答；UserId 與作答紀錄相同（複合外鍵保證）。</summary>
public sealed class ChallengeAnswer : IOwnedEntity
{
    public Guid UserId { get; set; }
    public Guid AttemptId { get; set; }
    public ChallengeAttempt? Attempt { get; set; }
    public string QuestionId { get; set; } = "";
    public string AnswerJson { get; set; } = "";
    public bool? IsCorrect { get; set; }
    public decimal Points { get; set; }
}
