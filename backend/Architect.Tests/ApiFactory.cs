using Architect.Api.Services;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;

namespace Architect.Tests;

/// <summary>以 Production 環境啟動 API，資料庫探測改用假物件，不連線任何真實資料庫。</summary>
public sealed class ApiFactory(IDictionary<string, string?>? settings = null, IDatabaseProbe? probe = null)
    : WebApplicationFactory<Program>
{
    public const string ValidKey = "test-key-0123456789abcdef0123456789abcdef";

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Production");
        foreach (var (key, value) in settings ?? new Dictionary<string, string?>())
        {
            builder.UseSetting(key, value);
        }

        builder.ConfigureServices(services =>
        {
            services.RemoveAll<IDatabaseProbe>();
            services.AddSingleton(probe ?? new FakeProbe(new DatabaseProbeResult(true, "architect-api", 5)));
        });
    }
}

public sealed class FakeProbe(DatabaseProbeResult result) : IDatabaseProbe
{
    public int Calls { get; private set; }

    public Task<DatabaseProbeResult> CheckAsync(CancellationToken cancellationToken)
    {
        Calls++;
        return Task.FromResult(result);
    }
}
