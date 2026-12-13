using Architect.Api.Models;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;

namespace Architect.Api.Data.Configurations;

internal sealed class PlaygroundProjectConfiguration : IEntityTypeConfiguration<PlaygroundProject>
{
    public void Configure(EntityTypeBuilder<PlaygroundProject> b)
    {
        b.ToTable("PlaygroundProjects", t => t.HasCheckConstraint("CK_PlaygroundProjects_Version", "[LatestVersionNo] >= 0"));
        b.HasKey(x => x.Id);
        b.HasAlternateKey(x => new { x.UserId, x.Id });
        b.Property(x => x.Title).HasMaxLength(Limits.Title);
        b.Property(x => x.Description).HasMaxLength(Limits.Description);
        b.Property(x => x.TemplateId).AsciiId(Limits.ArticleId);
        b.Property(x => x.RowVersion).IsRowVersion();
        b.HasIndex(x => new { x.UserId, x.UpdatedAt });
        b.OwnedBy();
    }
}

internal sealed class ProjectVersionConfiguration : IEntityTypeConfiguration<ProjectVersion>
{
    public void Configure(EntityTypeBuilder<ProjectVersion> b)
    {
        b.ToTable("ProjectVersions", t =>
        {
            t.HasCheckConstraint("CK_ProjectVersions_Content", $"LEN([ContentJson]) <= {Limits.ProjectContentChars}");
            t.HasCheckConstraint("CK_ProjectVersions_VersionNo", "[VersionNo] >= 1");
        });
        b.HasKey(x => new { x.ProjectId, x.VersionNo });
        b.Property(x => x.Note).HasMaxLength(Limits.Title);
        b.HasIndex(x => new { x.ProjectId, x.ClientRequestId }).IsUnique();
        b.HasOne(x => x.Project).WithMany(p => p.Versions)
            .HasForeignKey(x => new { x.UserId, x.ProjectId })
            .HasPrincipalKey(p => new { p.UserId, p.Id })
            .OnDelete(DeleteBehavior.Cascade);
    }
}
