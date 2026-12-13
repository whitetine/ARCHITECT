using Microsoft.EntityFrameworkCore;

namespace Architect.Api.Data;

/// <summary>
/// ARCHITECT 正式後端的 EF Core 10 DbContext。Phase 5.1B 只註冊、不含任何實體與 Migration；
/// 使用者資料表在會員與權限設計確認後才建立（Runtime 與 Migration 身分分離，見 reports/azure-architecture.md）。
/// </summary>
public sealed class ArchitectDbContext(DbContextOptions<ArchitectDbContext> options) : DbContext(options);
