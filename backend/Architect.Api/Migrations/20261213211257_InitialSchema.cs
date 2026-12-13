using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace Architect.Api.Migrations
{
    /// <inheritdoc />
    public partial class InitialSchema : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.EnsureSchema(
                name: "app");

            migrationBuilder.CreateTable(
                name: "UserProfiles",
                schema: "app",
                columns: table => new
                {
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    DisplayName = table.Column<string>(type: "nvarchar(50)", maxLength: 50, nullable: false),
                    CreatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    UpdatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    DeletionRequestedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: true),
                    RowVersion = table.Column<byte[]>(type: "rowversion", rowVersion: true, nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_UserProfiles", x => x.UserId);
                    table.CheckConstraint("CK_UserProfiles_DisplayName", "LEN([DisplayName]) > 0");
                });

            migrationBuilder.CreateTable(
                name: "ChallengeAttempts",
                schema: "app",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    ChallengeId = table.Column<string>(type: "varchar(64)", unicode: false, maxLength: 64, nullable: false),
                    ChapterId = table.Column<string>(type: "varchar(8)", unicode: false, maxLength: 8, nullable: false),
                    ChallengeVersion = table.Column<string>(type: "varchar(64)", unicode: false, maxLength: 64, nullable: false),
                    ClientRequestId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    StartedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    SubmittedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    Score = table.Column<decimal>(type: "decimal(7,2)", precision: 7, scale: 2, nullable: false),
                    MaxScore = table.Column<decimal>(type: "decimal(7,2)", precision: 7, scale: 2, nullable: false),
                    CreatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_ChallengeAttempts", x => x.Id);
                    table.UniqueConstraint("AK_ChallengeAttempts_UserId_Id", x => new { x.UserId, x.Id });
                    table.CheckConstraint("CK_ChallengeAttempts_ChapterId", "[ChapterId] LIKE 'CH[0-9][0-9]'");
                    table.CheckConstraint("CK_ChallengeAttempts_Score", "[Score] >= 0 AND [Score] <= [MaxScore]");
                    table.CheckConstraint("CK_ChallengeAttempts_Time", "[SubmittedAt] >= [StartedAt]");
                    table.ForeignKey(
                        name: "FK_ChallengeAttempts_UserProfiles_UserId",
                        column: x => x.UserId,
                        principalSchema: "app",
                        principalTable: "UserProfiles",
                        principalColumn: "UserId");
                });

            migrationBuilder.CreateTable(
                name: "Collections",
                schema: "app",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    Name = table.Column<string>(type: "nvarchar(100)", maxLength: 100, nullable: false),
                    Description = table.Column<string>(type: "nvarchar(500)", maxLength: 500, nullable: true),
                    SortOrder = table.Column<int>(type: "int", nullable: false),
                    CreatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    UpdatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    RowVersion = table.Column<byte[]>(type: "rowversion", rowVersion: true, nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_Collections", x => x.Id);
                    table.UniqueConstraint("AK_Collections_UserId_Id", x => new { x.UserId, x.Id });
                    table.ForeignKey(
                        name: "FK_Collections_UserProfiles_UserId",
                        column: x => x.UserId,
                        principalSchema: "app",
                        principalTable: "UserProfiles",
                        principalColumn: "UserId");
                });

            migrationBuilder.CreateTable(
                name: "LearningProgress",
                schema: "app",
                columns: table => new
                {
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    ArticleId = table.Column<string>(type: "varchar(64)", unicode: false, maxLength: 64, nullable: false),
                    ChapterId = table.Column<string>(type: "varchar(8)", unicode: false, maxLength: 8, nullable: false),
                    Status = table.Column<byte>(type: "tinyint", nullable: false),
                    CompletedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: true),
                    UpdatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_LearningProgress", x => new { x.UserId, x.ArticleId });
                    table.CheckConstraint("CK_LearningProgress_ChapterId", "[ChapterId] LIKE 'CH[0-9][0-9]'");
                    table.CheckConstraint("CK_LearningProgress_Completed", "([Status] = 2 AND [CompletedAt] IS NOT NULL) OR ([Status] <> 2 AND [CompletedAt] IS NULL)");
                    table.CheckConstraint("CK_LearningProgress_Status", "[Status] IN (1, 2)");
                    table.ForeignKey(
                        name: "FK_LearningProgress_UserProfiles_UserId",
                        column: x => x.UserId,
                        principalSchema: "app",
                        principalTable: "UserProfiles",
                        principalColumn: "UserId");
                });

            migrationBuilder.CreateTable(
                name: "Notes",
                schema: "app",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    ArticleId = table.Column<string>(type: "varchar(64)", unicode: false, maxLength: 64, nullable: true),
                    ChapterId = table.Column<string>(type: "varchar(8)", unicode: false, maxLength: 8, nullable: true),
                    Title = table.Column<string>(type: "nvarchar(200)", maxLength: 200, nullable: false),
                    BodyMarkdown = table.Column<string>(type: "nvarchar(max)", nullable: false),
                    ClientRequestId = table.Column<Guid>(type: "uniqueidentifier", nullable: true),
                    CreatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    UpdatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    RowVersion = table.Column<byte[]>(type: "rowversion", rowVersion: true, nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_Notes", x => x.Id);
                    table.CheckConstraint("CK_Notes_Body", "LEN([BodyMarkdown]) <= 50000");
                    table.CheckConstraint("CK_Notes_ChapterId", "[ChapterId] IS NULL OR [ChapterId] LIKE 'CH[0-9][0-9]'");
                    table.ForeignKey(
                        name: "FK_Notes_UserProfiles_UserId",
                        column: x => x.UserId,
                        principalSchema: "app",
                        principalTable: "UserProfiles",
                        principalColumn: "UserId");
                });

            migrationBuilder.CreateTable(
                name: "PlaygroundProjects",
                schema: "app",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    Title = table.Column<string>(type: "nvarchar(200)", maxLength: 200, nullable: false),
                    Description = table.Column<string>(type: "nvarchar(1000)", maxLength: 1000, nullable: true),
                    TemplateId = table.Column<string>(type: "varchar(64)", unicode: false, maxLength: 64, nullable: true),
                    LatestVersionNo = table.Column<int>(type: "int", nullable: false),
                    CreatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    UpdatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    RowVersion = table.Column<byte[]>(type: "rowversion", rowVersion: true, nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_PlaygroundProjects", x => x.Id);
                    table.UniqueConstraint("AK_PlaygroundProjects_UserId_Id", x => new { x.UserId, x.Id });
                    table.CheckConstraint("CK_PlaygroundProjects_Version", "[LatestVersionNo] >= 0");
                    table.ForeignKey(
                        name: "FK_PlaygroundProjects_UserProfiles_UserId",
                        column: x => x.UserId,
                        principalSchema: "app",
                        principalTable: "UserProfiles",
                        principalColumn: "UserId");
                });

            migrationBuilder.CreateTable(
                name: "ReadingHistory",
                schema: "app",
                columns: table => new
                {
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    ArticleId = table.Column<string>(type: "varchar(64)", unicode: false, maxLength: 64, nullable: false),
                    ChapterId = table.Column<string>(type: "varchar(8)", unicode: false, maxLength: 8, nullable: false),
                    FirstReadAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    LastReadAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    ReadCount = table.Column<int>(type: "int", nullable: false),
                    LastAnchor = table.Column<string>(type: "varchar(100)", unicode: false, maxLength: 100, nullable: true)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_ReadingHistory", x => new { x.UserId, x.ArticleId });
                    table.CheckConstraint("CK_ReadingHistory_ChapterId", "[ChapterId] LIKE 'CH[0-9][0-9]'");
                    table.CheckConstraint("CK_ReadingHistory_ReadCount", "[ReadCount] >= 1");
                    table.ForeignKey(
                        name: "FK_ReadingHistory_UserProfiles_UserId",
                        column: x => x.UserId,
                        principalSchema: "app",
                        principalTable: "UserProfiles",
                        principalColumn: "UserId");
                });

            migrationBuilder.CreateTable(
                name: "Snippets",
                schema: "app",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    Title = table.Column<string>(type: "nvarchar(200)", maxLength: 200, nullable: false),
                    DescriptionMarkdown = table.Column<string>(type: "nvarchar(max)", nullable: true),
                    IsFavorite = table.Column<bool>(type: "bit", nullable: false),
                    ArticleId = table.Column<string>(type: "varchar(64)", unicode: false, maxLength: 64, nullable: true),
                    ChapterId = table.Column<string>(type: "varchar(8)", unicode: false, maxLength: 8, nullable: true),
                    ClientRequestId = table.Column<Guid>(type: "uniqueidentifier", nullable: true),
                    CreatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    UpdatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    RowVersion = table.Column<byte[]>(type: "rowversion", rowVersion: true, nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_Snippets", x => x.Id);
                    table.UniqueConstraint("AK_Snippets_UserId_Id", x => new { x.UserId, x.Id });
                    table.CheckConstraint("CK_Snippets_ChapterId", "[ChapterId] IS NULL OR [ChapterId] LIKE 'CH[0-9][0-9]'");
                    table.CheckConstraint("CK_Snippets_Description", "[DescriptionMarkdown] IS NULL OR LEN([DescriptionMarkdown]) <= 20000");
                    table.ForeignKey(
                        name: "FK_Snippets_UserProfiles_UserId",
                        column: x => x.UserId,
                        principalSchema: "app",
                        principalTable: "UserProfiles",
                        principalColumn: "UserId");
                });

            migrationBuilder.CreateTable(
                name: "Tags",
                schema: "app",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    Name = table.Column<string>(type: "nvarchar(50)", maxLength: 50, nullable: false),
                    NormalizedName = table.Column<string>(type: "nvarchar(50)", maxLength: 50, nullable: false),
                    CreatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_Tags", x => x.Id);
                    table.UniqueConstraint("AK_Tags_UserId_Id", x => new { x.UserId, x.Id });
                    table.CheckConstraint("CK_Tags_Name", "LEN([Name]) > 0");
                    table.ForeignKey(
                        name: "FK_Tags_UserProfiles_UserId",
                        column: x => x.UserId,
                        principalSchema: "app",
                        principalTable: "UserProfiles",
                        principalColumn: "UserId");
                });

            migrationBuilder.CreateTable(
                name: "ChallengeAnswers",
                schema: "app",
                columns: table => new
                {
                    AttemptId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    QuestionId = table.Column<string>(type: "varchar(64)", unicode: false, maxLength: 64, nullable: false),
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    AnswerJson = table.Column<string>(type: "nvarchar(4000)", maxLength: 4000, nullable: false),
                    IsCorrect = table.Column<bool>(type: "bit", nullable: true),
                    Points = table.Column<decimal>(type: "decimal(7,2)", precision: 7, scale: 2, nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_ChallengeAnswers", x => new { x.AttemptId, x.QuestionId });
                    table.CheckConstraint("CK_ChallengeAnswers_Points", "[Points] >= 0");
                    table.ForeignKey(
                        name: "FK_ChallengeAnswers_ChallengeAttempts_UserId_AttemptId",
                        columns: x => new { x.UserId, x.AttemptId },
                        principalSchema: "app",
                        principalTable: "ChallengeAttempts",
                        principalColumns: new[] { "UserId", "Id" },
                        onDelete: ReferentialAction.Cascade);
                });

            migrationBuilder.CreateTable(
                name: "Bookmarks",
                schema: "app",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    CollectionId = table.Column<Guid>(type: "uniqueidentifier", nullable: true),
                    ArticleId = table.Column<string>(type: "varchar(64)", unicode: false, maxLength: 64, nullable: false),
                    ChapterId = table.Column<string>(type: "varchar(8)", unicode: false, maxLength: 8, nullable: false),
                    Anchor = table.Column<string>(type: "varchar(100)", unicode: false, maxLength: 100, nullable: false, defaultValue: ""),
                    Note = table.Column<string>(type: "nvarchar(500)", maxLength: 500, nullable: true),
                    CreatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_Bookmarks", x => x.Id);
                    table.CheckConstraint("CK_Bookmarks_ChapterId", "[ChapterId] LIKE 'CH[0-9][0-9]'");
                    table.ForeignKey(
                        name: "FK_Bookmarks_Collections_UserId_CollectionId",
                        columns: x => new { x.UserId, x.CollectionId },
                        principalSchema: "app",
                        principalTable: "Collections",
                        principalColumns: new[] { "UserId", "Id" });
                    table.ForeignKey(
                        name: "FK_Bookmarks_UserProfiles_UserId",
                        column: x => x.UserId,
                        principalSchema: "app",
                        principalTable: "UserProfiles",
                        principalColumn: "UserId");
                });

            migrationBuilder.CreateTable(
                name: "ProjectVersions",
                schema: "app",
                columns: table => new
                {
                    ProjectId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    VersionNo = table.Column<int>(type: "int", nullable: false),
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    ContentJson = table.Column<string>(type: "nvarchar(max)", nullable: false),
                    Note = table.Column<string>(type: "nvarchar(200)", maxLength: 200, nullable: true),
                    ClientRequestId = table.Column<Guid>(type: "uniqueidentifier", nullable: true),
                    CreatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_ProjectVersions", x => new { x.ProjectId, x.VersionNo });
                    table.CheckConstraint("CK_ProjectVersions_Content", "LEN([ContentJson]) <= 500000");
                    table.CheckConstraint("CK_ProjectVersions_VersionNo", "[VersionNo] >= 1");
                    table.ForeignKey(
                        name: "FK_ProjectVersions_PlaygroundProjects_UserId_ProjectId",
                        columns: x => new { x.UserId, x.ProjectId },
                        principalSchema: "app",
                        principalTable: "PlaygroundProjects",
                        principalColumns: new[] { "UserId", "Id" },
                        onDelete: ReferentialAction.Cascade);
                });

            migrationBuilder.CreateTable(
                name: "SnippetFiles",
                schema: "app",
                columns: table => new
                {
                    Id = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    SnippetId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    FileName = table.Column<string>(type: "nvarchar(255)", maxLength: 255, nullable: false),
                    Language = table.Column<string>(type: "varchar(32)", unicode: false, maxLength: 32, nullable: false),
                    Content = table.Column<string>(type: "nvarchar(max)", nullable: false),
                    SortOrder = table.Column<int>(type: "int", nullable: false),
                    CreatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false),
                    UpdatedAt = table.Column<DateTime>(type: "datetime2(3)", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_SnippetFiles", x => x.Id);
                    table.CheckConstraint("CK_SnippetFiles_Content", "LEN([Content]) <= 200000");
                    table.CheckConstraint("CK_SnippetFiles_FileName", "LEN([FileName]) > 0");
                    table.ForeignKey(
                        name: "FK_SnippetFiles_Snippets_UserId_SnippetId",
                        columns: x => new { x.UserId, x.SnippetId },
                        principalSchema: "app",
                        principalTable: "Snippets",
                        principalColumns: new[] { "UserId", "Id" },
                        onDelete: ReferentialAction.Cascade);
                });

            migrationBuilder.CreateTable(
                name: "SnippetTags",
                schema: "app",
                columns: table => new
                {
                    SnippetId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    TagId = table.Column<Guid>(type: "uniqueidentifier", nullable: false),
                    UserId = table.Column<Guid>(type: "uniqueidentifier", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_SnippetTags", x => new { x.SnippetId, x.TagId });
                    table.ForeignKey(
                        name: "FK_SnippetTags_Snippets_UserId_SnippetId",
                        columns: x => new { x.UserId, x.SnippetId },
                        principalSchema: "app",
                        principalTable: "Snippets",
                        principalColumns: new[] { "UserId", "Id" },
                        onDelete: ReferentialAction.Cascade);
                    table.ForeignKey(
                        name: "FK_SnippetTags_Tags_UserId_TagId",
                        columns: x => new { x.UserId, x.TagId },
                        principalSchema: "app",
                        principalTable: "Tags",
                        principalColumns: new[] { "UserId", "Id" },
                        onDelete: ReferentialAction.Cascade);
                });

            migrationBuilder.CreateIndex(
                name: "IX_Bookmarks_UserId_ArticleId_Anchor",
                schema: "app",
                table: "Bookmarks",
                columns: new[] { "UserId", "ArticleId", "Anchor" },
                unique: true);

            migrationBuilder.CreateIndex(
                name: "IX_Bookmarks_UserId_CollectionId",
                schema: "app",
                table: "Bookmarks",
                columns: new[] { "UserId", "CollectionId" });

            migrationBuilder.CreateIndex(
                name: "IX_ChallengeAnswers_UserId_AttemptId",
                schema: "app",
                table: "ChallengeAnswers",
                columns: new[] { "UserId", "AttemptId" });

            migrationBuilder.CreateIndex(
                name: "IX_ChallengeAttempts_UserId_ChallengeId_SubmittedAt",
                schema: "app",
                table: "ChallengeAttempts",
                columns: new[] { "UserId", "ChallengeId", "SubmittedAt" });

            migrationBuilder.CreateIndex(
                name: "IX_ChallengeAttempts_UserId_ClientRequestId",
                schema: "app",
                table: "ChallengeAttempts",
                columns: new[] { "UserId", "ClientRequestId" },
                unique: true);

            migrationBuilder.CreateIndex(
                name: "IX_Collections_UserId_Name",
                schema: "app",
                table: "Collections",
                columns: new[] { "UserId", "Name" },
                unique: true);

            migrationBuilder.CreateIndex(
                name: "IX_LearningProgress_UserId_ChapterId",
                schema: "app",
                table: "LearningProgress",
                columns: new[] { "UserId", "ChapterId" });

            migrationBuilder.CreateIndex(
                name: "IX_Notes_UserId_ArticleId",
                schema: "app",
                table: "Notes",
                columns: new[] { "UserId", "ArticleId" });

            migrationBuilder.CreateIndex(
                name: "IX_Notes_UserId_ClientRequestId",
                schema: "app",
                table: "Notes",
                columns: new[] { "UserId", "ClientRequestId" },
                unique: true,
                filter: "[ClientRequestId] IS NOT NULL");

            migrationBuilder.CreateIndex(
                name: "IX_Notes_UserId_UpdatedAt",
                schema: "app",
                table: "Notes",
                columns: new[] { "UserId", "UpdatedAt" });

            migrationBuilder.CreateIndex(
                name: "IX_PlaygroundProjects_UserId_UpdatedAt",
                schema: "app",
                table: "PlaygroundProjects",
                columns: new[] { "UserId", "UpdatedAt" });

            migrationBuilder.CreateIndex(
                name: "IX_ProjectVersions_ProjectId_ClientRequestId",
                schema: "app",
                table: "ProjectVersions",
                columns: new[] { "ProjectId", "ClientRequestId" },
                unique: true,
                filter: "[ClientRequestId] IS NOT NULL");

            migrationBuilder.CreateIndex(
                name: "IX_ProjectVersions_UserId_ProjectId",
                schema: "app",
                table: "ProjectVersions",
                columns: new[] { "UserId", "ProjectId" });

            migrationBuilder.CreateIndex(
                name: "IX_ReadingHistory_UserId_LastReadAt",
                schema: "app",
                table: "ReadingHistory",
                columns: new[] { "UserId", "LastReadAt" });

            migrationBuilder.CreateIndex(
                name: "IX_SnippetFiles_SnippetId_FileName",
                schema: "app",
                table: "SnippetFiles",
                columns: new[] { "SnippetId", "FileName" },
                unique: true);

            migrationBuilder.CreateIndex(
                name: "IX_SnippetFiles_UserId_SnippetId",
                schema: "app",
                table: "SnippetFiles",
                columns: new[] { "UserId", "SnippetId" });

            migrationBuilder.CreateIndex(
                name: "IX_Snippets_UserId_ArticleId",
                schema: "app",
                table: "Snippets",
                columns: new[] { "UserId", "ArticleId" });

            migrationBuilder.CreateIndex(
                name: "IX_Snippets_UserId_ClientRequestId",
                schema: "app",
                table: "Snippets",
                columns: new[] { "UserId", "ClientRequestId" },
                unique: true,
                filter: "[ClientRequestId] IS NOT NULL");

            migrationBuilder.CreateIndex(
                name: "IX_Snippets_UserId_IsFavorite_UpdatedAt",
                schema: "app",
                table: "Snippets",
                columns: new[] { "UserId", "IsFavorite", "UpdatedAt" });

            migrationBuilder.CreateIndex(
                name: "IX_Snippets_UserId_UpdatedAt",
                schema: "app",
                table: "Snippets",
                columns: new[] { "UserId", "UpdatedAt" });

            migrationBuilder.CreateIndex(
                name: "IX_SnippetTags_UserId_SnippetId",
                schema: "app",
                table: "SnippetTags",
                columns: new[] { "UserId", "SnippetId" });

            migrationBuilder.CreateIndex(
                name: "IX_SnippetTags_UserId_TagId",
                schema: "app",
                table: "SnippetTags",
                columns: new[] { "UserId", "TagId" });

            migrationBuilder.CreateIndex(
                name: "IX_Tags_UserId_NormalizedName",
                schema: "app",
                table: "Tags",
                columns: new[] { "UserId", "NormalizedName" },
                unique: true);
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropTable(
                name: "Bookmarks",
                schema: "app");

            migrationBuilder.DropTable(
                name: "ChallengeAnswers",
                schema: "app");

            migrationBuilder.DropTable(
                name: "LearningProgress",
                schema: "app");

            migrationBuilder.DropTable(
                name: "Notes",
                schema: "app");

            migrationBuilder.DropTable(
                name: "ProjectVersions",
                schema: "app");

            migrationBuilder.DropTable(
                name: "ReadingHistory",
                schema: "app");

            migrationBuilder.DropTable(
                name: "SnippetFiles",
                schema: "app");

            migrationBuilder.DropTable(
                name: "SnippetTags",
                schema: "app");

            migrationBuilder.DropTable(
                name: "Collections",
                schema: "app");

            migrationBuilder.DropTable(
                name: "ChallengeAttempts",
                schema: "app");

            migrationBuilder.DropTable(
                name: "PlaygroundProjects",
                schema: "app");

            migrationBuilder.DropTable(
                name: "Snippets",
                schema: "app");

            migrationBuilder.DropTable(
                name: "Tags",
                schema: "app");

            migrationBuilder.DropTable(
                name: "UserProfiles",
                schema: "app");
        }
    }
}
