namespace Architect.Api.Services;

public interface IDatabaseProbe
{
    Task<DatabaseProbeResult> CheckAsync(CancellationToken cancellationToken);
}

/// <param name="Reachable">SELECT 1 是否成功。</param>
/// <param name="DatabaseUser">連線使用的資料庫使用者（只用來與預期值比對，不直接回傳給公開呼叫端）。</param>
/// <param name="ElapsedMilliseconds">連線加查詢的耗時；Serverless 從暫停恢復時會明顯較長。</param>
public sealed record DatabaseProbeResult(bool Reachable, string? DatabaseUser, long ElapsedMilliseconds)
{
    public static DatabaseProbeResult Failed(long elapsedMilliseconds) => new(false, null, elapsedMilliseconds);
}
