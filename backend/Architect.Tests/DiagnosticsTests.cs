using System.Net;
using System.Text.Json;
using Architect.Api.Controllers;
using Architect.Api.Services;

namespace Architect.Tests;

[Collection("diagnostics")] // 診斷結果有靜態快取，測試依序執行
public sealed class DiagnosticsTests
{
    private static Dictionary<string, string?> Enabled(string? key = ApiFactory.ValidKey) => new()
    {
        ["Diagnostics:DatabaseCheckEnabled"] = "true",
        ["Diagnostics:AccessKey"] = key,
    };

    private static async Task<HttpResponseMessage> Call(ApiFactory factory, string? key)
    {
        DiagnosticsController.ResetCache();
        var request = new HttpRequestMessage(HttpMethod.Get, "/api/diagnostics/database");
        if (key is not null)
        {
            request.Headers.Add(DiagnosticsController.KeyHeader, key);
        }

        return await factory.CreateClient().SendAsync(request);
    }

    [Fact]
    public async Task Disabled_by_default_returns_404_even_with_key()
    {
        var probe = new FakeProbe(new(true, "architect-api", 1));
        using var factory = new ApiFactory(probe: probe);
        var response = await Call(factory, ApiFactory.ValidKey);
        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
        Assert.Equal(0, probe.Calls);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("wrong-key-0123456789abcdef0123456789abcdef")]
    [InlineData("")]
    public async Task Missing_or_wrong_key_returns_404(string? key)
    {
        var probe = new FakeProbe(new(true, "architect-api", 1));
        using var factory = new ApiFactory(Enabled(), probe);
        var response = await Call(factory, key);
        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
        Assert.Equal(0, probe.Calls);
    }

    [Fact]
    public async Task Short_configured_key_is_rejected()
    {
        var probe = new FakeProbe(new(true, "architect-api", 1));
        using var factory = new ApiFactory(Enabled("short"), probe);
        var response = await Call(factory, "short");
        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
    }

    [Fact]
    public async Task Valid_key_reports_reachable_and_expected_identity()
    {
        using var factory = new ApiFactory(Enabled(), new FakeProbe(new(true, "architect-api", 42)));
        var response = await Call(factory, ApiFactory.ValidKey);

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        using var json = JsonDocument.Parse(await response.Content.ReadAsStringAsync());
        Assert.Equal("reachable", json.RootElement.GetProperty("database").GetString());
        Assert.True(json.RootElement.GetProperty("select1").GetBoolean());
        Assert.True(json.RootElement.GetProperty("expectedIdentity").GetBoolean());
        Assert.False(json.RootElement.TryGetProperty("databaseUser", out _)); // 不回傳使用者名稱
    }

    [Fact]
    public async Task Failure_returns_503_without_details()
    {
        using var factory = new ApiFactory(Enabled(), new FakeProbe(DatabaseProbeResult.Failed(15000)));
        var response = await Call(factory, ApiFactory.ValidKey);
        var body = await response.Content.ReadAsStringAsync();

        Assert.Equal(HttpStatusCode.ServiceUnavailable, response.StatusCode);
        Assert.Contains("\"unavailable\"", body);
        foreach (var leak in new[] { "Server=", "database.windows.net", "Exception", "Authentication", "token" })
        {
            Assert.DoesNotContain(leak, body, StringComparison.OrdinalIgnoreCase);
        }
    }

    [Fact]
    public async Task Repeated_calls_are_cached_to_avoid_waking_serverless_database()
    {
        var probe = new FakeProbe(new(true, "architect-api", 1));
        using var factory = new ApiFactory(Enabled(), probe);
        DiagnosticsController.ResetCache();
        var client = factory.CreateClient();
        for (var i = 0; i < 3; i++)
        {
            var request = new HttpRequestMessage(HttpMethod.Get, "/api/diagnostics/database");
            request.Headers.Add(DiagnosticsController.KeyHeader, ApiFactory.ValidKey);
            Assert.Equal(HttpStatusCode.OK, (await client.SendAsync(request)).StatusCode);
        }

        Assert.Equal(1, probe.Calls);
    }
}
