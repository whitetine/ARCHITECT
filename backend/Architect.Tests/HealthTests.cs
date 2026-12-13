using System.Net;
using System.Text.Json;

namespace Architect.Tests;

public sealed class HealthTests
{
    [Fact]
    public async Task Health_returns_healthy_without_touching_database()
    {
        var probe = new FakeProbe(new(true, "architect-api", 1));
        using var factory = new ApiFactory(probe: probe);
        var response = await factory.CreateClient().GetAsync("/api/health");

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        Assert.Equal("application/json", response.Content.Headers.ContentType?.MediaType);
        using var json = JsonDocument.Parse(await response.Content.ReadAsStringAsync());
        Assert.Equal("healthy", json.RootElement.GetProperty("status").GetString());
        Assert.Equal("ARCHITECT API", json.RootElement.GetProperty("service").GetString());
        Assert.Equal(2, json.RootElement.EnumerateObject().Count());
        Assert.Equal(0, probe.Calls);
    }

    [Fact]
    public async Task Responses_carry_security_headers()
    {
        using var factory = new ApiFactory();
        var response = await factory.CreateClient().GetAsync("/api/health");

        Assert.Equal("nosniff", response.Headers.GetValues("X-Content-Type-Options").Single());
        Assert.Equal("no-referrer", response.Headers.GetValues("Referrer-Policy").Single());
        Assert.Contains("no-store", response.Headers.CacheControl!.ToString());
        Assert.False(response.Headers.Contains("Server"));
    }

    [Fact]
    public async Task Unknown_route_returns_404()
    {
        using var factory = new ApiFactory();
        var response = await factory.CreateClient().GetAsync("/api/does-not-exist");
        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
    }
}
