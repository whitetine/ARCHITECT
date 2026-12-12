namespace Guestbook.Mvc5
{
    using System.Data.Entity;
    using System.Data.Entity.Infrastructure.Interception;
    using System.Web;
    using System.Web.Mvc;
    using System.Web.Routing;
    using Guestbook.Mvc5.Data;
    using Guestbook.Mvc5.Infrastructure;

    public class MvcApplication : HttpApplication
    {
        protected void Application_Start()
        {
            FilterConfig.RegisterGlobalFilters(GlobalFilters.Filters);
            RouteConfig.RegisterRoutes(RouteTable.Routes);

            // Code First：資料庫不存在時建立並放入示範資料（第一次使用 GuestbookContext 時執行）
            Database.SetInitializer(new GuestbookDbInitializer());

            if (FlowLog.Enabled)
            {
                // 教學證據：記錄所有 context 的 SQL、連線與交易事件（MS29 的 DatabaseLogFormatter）
                DbInterception.Add(new DatabaseLogFormatter(FlowLog.WriteSql));
            }
        }

        protected void Application_BeginRequest()
        {
            FlowLog.Write("瀏覽器 → 伺服器", Request.HttpMethod + " " + Request.RawUrl);
        }

        protected void Application_EndRequest()
        {
            string location = Response.RedirectLocation == null ? "" : "，Location: " + Response.RedirectLocation;
            FlowLog.Write("伺服器 → 瀏覽器", "HTTP " + Response.StatusCode + location);
        }
    }
}
