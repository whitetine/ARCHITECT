using System.Net;

namespace Architect.Tests;

public sealed class CorsTests
{
    private static async Task<HttpResponseMessage> GetWithOrigin(ApiFactory factory, string origin)
    {
        var request = new HttpRequestMessage(HttpMethod.Get, "/api/health");
        request.Headers.Add("Origin", origin);
        return await factory.CreateClient().SendAsync(request);
    }

    [Fact]
    public async Task GitHub_Pages_origin_is_allowed()
    {
        using var factory = new ApiFactory();
        var response = await GetWithOrigin(factory, "https://whitetine.github.io");
        Assert.Equal("https://whitetine.github.io",
            response.Headers.GetValues("Access-Control-Allow-Origin").Single());
    }

    [Theory]
    [InlineData("https://evil.example")]
    [InlineData("http://whitetine.github.io")]
    [InlineData("http://localhost:8000")] // 本機來源只在 Development 允許
    public async Task Other_origins_get_no_cors_header(string origin)
    {
        using var factory = new ApiFactory();
        var response = await GetWithOrigin(factory, origin);
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        Assert.False(response.Headers.Contains("Access-Control-Allow-Origin"));
    }

    [Fact]
    public async Task Preflight_does_not_allow_write_methods()
    {
        using var factory = new ApiFactory();
        var request = new HttpRequestMessage(HttpMethod.Options, "/api/health");
        request.Headers.Add("Origin", "https://whitetine.github.io");
        request.Headers.Add("Access-Control-Request-Method", "DELETE");
        var response = await factory.CreateClient().SendAsync(request);
        Assert.False(response.Headers.Contains("Access-Control-Allow-Methods")
                     && response.Headers.GetValues("Access-Control-Allow-Methods").Any(v => v.Contains("DELETE")));
    }
}
