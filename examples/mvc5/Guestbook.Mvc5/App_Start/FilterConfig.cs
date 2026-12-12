namespace Guestbook.Mvc5
{
    using System.Web.Mvc;
    using Guestbook.Mvc5.Infrastructure;

    public static class FilterConfig
    {
        public static void RegisterGlobalFilters(GlobalFilterCollection filters)
        {
            filters.Add(new FlowLogFilter());   // 教學證據用；FlowLog:Enabled 為 false 時不做任何事
        }
    }
}
