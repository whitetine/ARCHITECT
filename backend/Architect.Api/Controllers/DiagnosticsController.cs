using System.Security.Cryptography;
using System.Text;
using Architect.Api.DTOs;
using Architect.Api.Services;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Options;

namespace Architect.Api.Controllers;

/// <summary>
/// 受限制的資料庫連線診斷（Phase 5.1B 部署驗證用）。
/// 未開啟或金鑰不符時一律回 404，不透露端點存在；結果快取一段時間，避免重複喚醒 Serverless 資料庫。
/// </summary>
[ApiController]
[Route("api/diagnostics")]
public sealed class DiagnosticsController(
    IDatabaseProbe probe,
    IOptionsMonitor<DiagnosticsOptions> options,
    TimeProvider timeProvider) : ControllerBase
{
    public const string KeyHeader = "X-Diagnostics-Key";

    private static readonly SemaphoreSlim Gate = new(1, 1);
    private static (DatabaseProbeResult Result, DateTimeOffset At)? _last;

    [HttpGet("database")]
    public async Task<IActionResult> Database(CancellationToken cancellationToken)
    {
        var current = options.CurrentValue;
        if (!current.DatabaseCheckEnabled || !KeyMatches(current.AccessKey, Request.Headers[KeyHeader]))
        {
            return NotFound();
        }

        bool cached;
        DatabaseProbeResult result;
        await Gate.WaitAsync(cancellationToken);
        try
        {
            var now = timeProvider.GetUtcNow();
            if (_last is { } last && now - last.At < TimeSpan.FromSeconds(current.MinimumIntervalSeconds))
            {
                (result, cached) = (last.Result, true);
            }
            else
            {
                result = await probe.CheckAsync(cancellationToken);
                _last = (result, timeProvider.GetUtcNow());
                cached = false;
            }
        }
        finally
        {
            Gate.Release();
        }

        var expected = !string.IsNullOrEmpty(current.ExpectedDatabaseUser)
                       && string.Equals(result.DatabaseUser, current.ExpectedDatabaseUser, StringComparison.OrdinalIgnoreCase);
        var body = new DatabaseCheckResponse(
            result.Reachable ? "reachable" : "unavailable", result.Reachable, expected, result.ElapsedMilliseconds, cached);
        return result.Reachable ? Ok(body) : StatusCode(StatusCodes.Status503ServiceUnavailable, body);
    }

    /// <summary>測試用：清除快取結果。</summary>
    internal static void ResetCache() => _last = null;

    private static bool KeyMatches(string? configured, string? supplied)
    {
        // 金鑰過短視同未設定，避免弱金鑰。
        if (string.IsNullOrEmpty(configured) || configured.Length < 32 || string.IsNullOrEmpty(supplied))
        {
            return false;
        }

        return CryptographicOperations.FixedTimeEquals(
            SHA256.HashData(Encoding.UTF8.GetBytes(configured)),
            SHA256.HashData(Encoding.UTF8.GetBytes(supplied)));
    }
}
