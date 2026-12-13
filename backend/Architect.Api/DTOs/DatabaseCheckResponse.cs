namespace Architect.Api.DTOs;

/// <summary>受限制診斷的回應：只說明是否連得上、是否以預期身分登入，不含連線字串、伺服器名稱或錯誤細節。</summary>
public sealed record DatabaseCheckResponse(string Database, bool Select1, bool ExpectedIdentity, long ElapsedMilliseconds, bool Cached);
