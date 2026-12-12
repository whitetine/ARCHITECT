// Wiki 對照：M02、K-routing（wiki:RouteConfig）
namespace Guestbook.Mvc5
{
    #region wiki:RouteConfig
    // 自製範例：App_Start/RouteConfig.cs——網址如何對應到 Controller 與 Action
    using System.Web.Mvc;
    using System.Web.Routing;

    public static class RouteConfig
    {
        public static void RegisterRoutes(RouteCollection routes)
        {
            routes.IgnoreRoute("{resource}.axd/{*pathInfo}");

            routes.MapRoute(
                name: "Default",
                url: "{controller}/{action}/{id}",
                defaults: new { controller = "Guestbooks", action = "Index", id = UrlParameter.Optional }
            );
        }
    }
    #endregion
}
