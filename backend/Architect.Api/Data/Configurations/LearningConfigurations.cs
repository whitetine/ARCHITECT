using Architect.Api.Models;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;

namespace Architect.Api.Data.Configurations;

internal sealed class LearningProgressConfiguration : IEntityTypeConfiguration<LearningProgress>
{
    public void Configure(EntityTypeBuilder<LearningProgress> b)
    {
        b.ToTable("LearningProgress", t =>
        {
            t.HasCheckConstraint("CK_LearningProgress_Status", "[Status] IN (1, 2)");
            t.HasCheckConstraint("CK_LearningProgress_Completed", "([Status] = 2 AND [CompletedAt] IS NOT NULL) OR ([Status] <> 2 AND [CompletedAt] IS NULL)");
            t.HasCheckConstraint("CK_LearningProgress_ChapterId", $"[ChapterId] {Conventions.ChapterIdCheck}");
        });
        b.HasKey(x => new { x.UserId, x.ArticleId });
        b.Property(x => x.ArticleId).AsciiId(Limits.ArticleId);
        b.Property(x => x.ChapterId).AsciiId(Limits.ChapterId);
        b.Property(x => x.Status).HasConversion<byte>();
        b.HasIndex(x => new { x.UserId, x.ChapterId });
        b.OwnedBy();
    }
}

internal sealed class ChallengeAttemptConfiguration : IEntityTypeConfiguration<ChallengeAttempt>
{
    public void Configure(EntityTypeBuilder<ChallengeAttempt> b)
    {
        b.ToTable("ChallengeAttempts", t =>
        {
            t.HasCheckConstraint("CK_ChallengeAttempts_Score", "[Score] >= 0 AND [Score] <= [MaxScore]");
            t.HasCheckConstraint("CK_ChallengeAttempts_Time", "[SubmittedAt] >= [StartedAt]");
            t.HasCheckConstraint("CK_ChallengeAttempts_ChapterId", $"[ChapterId] {Conventions.ChapterIdCheck}");
        });
        b.HasKey(x => x.Id);
        b.HasAlternateKey(x => new { x.UserId, x.Id });
        b.Property(x => x.ChallengeId).AsciiId(Limits.ChallengeId);
        b.Property(x => x.ChapterId).AsciiId(Limits.ChapterId);
        b.Property(x => x.ChallengeVersion).AsciiId(Limits.ChallengeVersion);
        b.HasIndex(x => new { x.UserId, x.ChallengeId, x.SubmittedAt });
        b.HasIndex(x => new { x.UserId, x.ClientRequestId }).IsUnique();
        b.OwnedBy();
    }
}

internal sealed class ChallengeAnswerConfiguration : IEntityTypeConfiguration<ChallengeAnswer>
{
    public void Configure(EntityTypeBuilder<ChallengeAnswer> b)
    {
        b.ToTable("ChallengeAnswers", t => t.HasCheckConstraint("CK_ChallengeAnswers_Points", "[Points] >= 0"));
        b.HasKey(x => new { x.AttemptId, x.QuestionId });
        b.Property(x => x.QuestionId).AsciiId(Limits.QuestionId);
        b.Property(x => x.AnswerJson).HasMaxLength(Limits.AnswerJson);
        b.HasOne(x => x.Attempt).WithMany(a => a.Answers)
            .HasForeignKey(x => new { x.UserId, x.AttemptId })
            .HasPrincipalKey(a => new { a.UserId, a.Id })
            .OnDelete(DeleteBehavior.Cascade);
    }
}
