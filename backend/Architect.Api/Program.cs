using Architect.Api.Data;
using Architect.Api.Services;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);

// 不在回應中透露伺服器軟體（Server: Kestrel）。
builder.WebHost.ConfigureKestrel(options => options.AddServerHeader = false);

// 連線字串只來自環境：Azure 為 App Service 設定 ConnectionStrings__DefaultConnection
// （Authentication=Active Directory Managed Identity）；本機為 User Secrets 或環境變數。
// appsettings*.json 不放任何連線字串。
var connectionString = builder.Configuration.GetConnectionString("DefaultConnection");

builder.Services.AddControllers();
builder.Services.AddProblemDetails();

builder.Services.Configure<DiagnosticsOptions>(
    builder.Configuration.GetSection(DiagnosticsOptions.SectionName));
builder.Services.AddSingleton<IDatabaseProbe, SqlDatabaseProbe>();
builder.Services.AddSingleton(TimeProvider.System);

// EF Core 10：目前沒有實體與 Migration，只確認套件與註冊方式；正式 Schema 留待後續階段。
builder.Services.AddDbContext<ArchitectDbContext>(options =>
{
    if (!string.IsNullOrWhiteSpace(connectionString))
    {
        options.UseSqlServer(connectionString);
    }
});

// CORS 只決定「哪個網站的瀏覽器腳本可以讀取回應」，不是身分驗證或資料權限。
// Origin 不含路徑：GitHub Pages 為 https://whitetine.github.io（不是 /ARCHITECT/）。
var allowedOrigins = builder.Configuration.GetSection("Cors:AllowedOrigins").Get<string[]>() ?? [];
builder.Services.AddCors(options =>
{
    options.AddPolicy(CorsPolicies.Frontend, policy => policy
        .WithOrigins(allowedOrigins)
        .WithMethods("GET")
        .WithHeaders("Content-Type"));
});

var app = builder.Build();

// 未處理的例外只回傳通用 ProblemDetails；細節寫入伺服器日誌，不回傳堆疊或設定。
app.UseExceptionHandler();
if (!app.Environment.IsDevelopment())
{
    // App Service 的 HTTPS 由前端負載平衡器終止；HTTP 是否導向 HTTPS 由 App Service 的 HTTPS Only 設定。
    app.UseHsts();
}

app.Use(async (context, next) =>
{
    context.Response.Headers.XContentTypeOptions = "nosniff";
    context.Response.Headers["Referrer-Policy"] = "no-referrer";
    context.Response.Headers.CacheControl = "no-store";
    await next();
});

app.UseCors(CorsPolicies.Frontend);
app.MapControllers();

app.Run();

/// <summary>讓整合測試（WebApplicationFactory）可以參考進入點。</summary>
public partial class Program;
