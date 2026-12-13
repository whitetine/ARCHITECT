using Architect.Api.DTOs;
using Microsoft.AspNetCore.Mvc;

namespace Architect.Api.Controllers;

/// <summary>應用程式健康狀態。不連線資料庫，因此不會喚醒 Serverless 資料庫。</summary>
[ApiController]
[Route("api/health")]
public sealed class HealthController : ControllerBase
{
    [HttpGet]
    public ActionResult<HealthResponse> Get() => new HealthResponse("healthy", "ARCHITECT API");
}
