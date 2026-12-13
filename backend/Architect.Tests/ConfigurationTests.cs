using Architect.Api.Services;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;

namespace Architect.Tests;

public sealed class ConfigurationTests
{
    private static string ApiDir([System.Runtime.CompilerServices.CallerFilePath] string here = "")
        => Path.GetFullPath(Path.Combine(Path.GetDirectoryName(here)!, "..", "Architect.Api"));

    [Theory]
    [InlineData("appsettings.json")]
    [InlineData("appsettings.Development.json")]
    public void Committed_settings_contain_no_connection_strings_or_keys(string file)
    {
        var text = File.ReadAllText(Path.Combine(ApiDir(), file));
        foreach (var forbidden in new[] { "ConnectionStrings", "Password", "AccessKey", "database.windows.net", "User ID" })
        {
            Assert.DoesNotContain(forbidden, text, StringComparison.OrdinalIgnoreCase);
        }
    }

    [Fact]
    public void Production_cors_origin_has_no_path()
    {
        var config = new ConfigurationBuilder().AddJsonFile(Path.Combine(ApiDir(), "appsettings.json")).Build();
        var origins = config.GetSection("Cors:AllowedOrigins").Get<string[]>()!;
        Assert.Equal(["https://whitetine.github.io"], origins);
    }

    [Fact]
    public void Serverless_timeout_is_raised_but_not_lowered()
    {
        const string cs = "Server=tcp:example.invalid,1433;Database=db;Authentication=Active Directory Managed Identity;Encrypt=True;";
        Assert.Equal(60, new SqlConnectionStringBuilder(SqlDatabaseProbe.WithServerlessTimeout(cs)).ConnectTimeout);
        Assert.Equal(90, new SqlConnectionStringBuilder(SqlDatabaseProbe.WithServerlessTimeout(cs + "Connect Timeout=90;")).ConnectTimeout);
        Assert.Equal(SqlAuthenticationMethod.ActiveDirectoryManagedIdentity,
            new SqlConnectionStringBuilder(SqlDatabaseProbe.WithServerlessTimeout(cs)).Authentication);
    }

    [Fact]
    public async Task Probe_without_connection_string_fails_safely()
    {
        var config = new ConfigurationBuilder().Build();
        var probe = new SqlDatabaseProbe(config, NullLogger<SqlDatabaseProbe>.Instance);
        var result = await probe.CheckAsync(CancellationToken.None);
        Assert.False(result.Reachable);
        Assert.Null(result.DatabaseUser);
    }
}
