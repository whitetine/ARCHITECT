namespace Architect.Api.Services;

/// <summary>
/// 受限制的資料庫連線診斷。預設關閉；只有在 App Service 設定同時開啟
/// Diagnostics__DatabaseCheckEnabled 並提供 Diagnostics__AccessKey 時才可使用，
/// 且呼叫端必須帶相同的 X-Diagnostics-Key。驗證完成後應移除這兩個設定。
/// </summary>
public sealed class DiagnosticsOptions
{
    public const string SectionName = "Diagnostics";

    public bool DatabaseCheckEnabled { get; set; }

    /// <summary>只能來自環境設定（App Service 設定或 User Secrets），不得寫入 appsettings.json。</summary>
    public string? AccessKey { get; set; }

    /// <summary>預期的資料庫使用者名稱，用來確認是以 Managed Identity 登入。</summary>
    public string? ExpectedDatabaseUser { get; set; }

    /// <summary>每次實際查詢資料庫之間的最短間隔，避免一直喚醒 Serverless 資料庫。</summary>
    public int MinimumIntervalSeconds { get; set; } = 30;
}
