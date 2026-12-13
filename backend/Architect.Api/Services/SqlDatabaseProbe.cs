using System.Diagnostics;
using Microsoft.Data.SqlClient;

namespace Architect.Api.Services;

/// <summary>以 Microsoft.Data.SqlClient 直接執行 SELECT 1，確認連線與驗證方式（Managed Identity）可用。</summary>
public sealed class SqlDatabaseProbe(IConfiguration configuration, ILogger<SqlDatabaseProbe> logger) : IDatabaseProbe
{
    /// <summary>Serverless 資料庫從自動暫停恢復可能需要數十秒，預設 15 秒的連線逾時不夠。</summary>
    internal const int MinimumConnectTimeoutSeconds = 60;

    public async Task<DatabaseProbeResult> CheckAsync(CancellationToken cancellationToken)
    {
        var stopwatch = Stopwatch.StartNew();
        var connectionString = configuration.GetConnectionString("DefaultConnection");
        if (string.IsNullOrWhiteSpace(connectionString))
        {
            logger.LogError("Database probe skipped: connection string 'DefaultConnection' is not configured.");
            return DatabaseProbeResult.Failed(stopwatch.ElapsedMilliseconds);
        }

        try
        {
            await using var connection = new SqlConnection(WithServerlessTimeout(connectionString));
            await connection.OpenAsync(cancellationToken);

            await using var command = new SqlCommand("SELECT 1, USER_NAME();", connection);
            await using var reader = await command.ExecuteReaderAsync(cancellationToken);
            if (!await reader.ReadAsync(cancellationToken) || reader.GetInt32(0) != 1)
            {
                logger.LogError("Database probe failed: SELECT 1 returned an unexpected result.");
                return DatabaseProbeResult.Failed(stopwatch.ElapsedMilliseconds);
            }

            var user = reader.IsDBNull(1) ? null : reader.GetString(1);
            logger.LogInformation("Database probe succeeded in {ElapsedMs} ms as database user {DatabaseUser}.",
                stopwatch.ElapsedMilliseconds, user);
            return new DatabaseProbeResult(true, user, stopwatch.ElapsedMilliseconds);
        }
        catch (Exception ex) when (ex is SqlException or InvalidOperationException or ArgumentException
                                       or TimeoutException or OperationCanceledException
                                       or Azure.Identity.AuthenticationFailedException
                                       or Azure.Identity.CredentialUnavailableException)
        {
            // 詳細原因只寫入伺服器日誌（App Service 記錄串流），不回傳給呼叫端。
            logger.LogError(ex, "Database probe failed after {ElapsedMs} ms.", stopwatch.ElapsedMilliseconds);
            return DatabaseProbeResult.Failed(stopwatch.ElapsedMilliseconds);
        }
    }

    internal static string WithServerlessTimeout(string connectionString)
    {
        var builder = new SqlConnectionStringBuilder(connectionString);
        if (builder.ConnectTimeout < MinimumConnectTimeoutSeconds)
        {
            builder.ConnectTimeout = MinimumConnectTimeoutSeconds;
        }

        return builder.ConnectionString;
    }
}
