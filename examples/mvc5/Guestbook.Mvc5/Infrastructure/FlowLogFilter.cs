namespace Guestbook.Mvc5.Infrastructure
{
    using System.Linq;
    using System.Web.Mvc;

    /// <summary>
    /// 全域篩選器：在 MVC 框架呼叫 Action 前後、執行結果前後各記一筆（教學證據用，FlowLog 關閉時不做任何事）。
    /// OnActionExecuting 被呼叫時，框架已完成 Action 選擇、授權篩選器（含 ValidateAntiForgeryToken）與 Model Binding（MS50）。
    /// </summary>
    public class FlowLogFilter : IActionFilter, IResultFilter
    {
        public void OnActionExecuting(ActionExecutingContext filterContext)
        {
            if (!FlowLog.Enabled)
            {
                return;
            }
            string action = filterContext.ActionDescriptor.ControllerDescriptor.ControllerName + "."
                            + filterContext.ActionDescriptor.ActionName;
            string args = string.Join(", ", filterContext.ActionParameters.Select(p => p.Key + "=" + Describe(p.Value)));
            FlowLog.Write("MVC 框架", "已選擇 Action " + action + "（" + filterContext.HttpContext.Request.HttpMethod
                                     + "），Model Binding 完成：" + args
                                     + "；ModelState.IsValid=" + filterContext.Controller.ViewData.ModelState.IsValid);
        }

        public void OnActionExecuted(ActionExecutedContext filterContext)
        {
            if (FlowLog.Enabled)
            {
                FlowLog.Write("MVC 框架", "Action 回傳 " + (filterContext.Result == null ? "null" : filterContext.Result.GetType().Name));
            }
        }

        public void OnResultExecuting(ResultExecutingContext filterContext)
        {
            if (!FlowLog.Enabled)
            {
                return;
            }
            var view = filterContext.Result as ViewResultBase;
            string extra = view == null ? "" : "（View 名稱：" + (string.IsNullOrEmpty(view.ViewName) ? "依 Action 名稱" : view.ViewName) + "）";
            FlowLog.Write("MVC 框架", "開始執行結果 " + filterContext.Result.GetType().Name + extra);
        }

        public void OnResultExecuted(ResultExecutedContext filterContext)
        {
            if (FlowLog.Enabled)
            {
                FlowLog.Write("MVC 框架", "結果執行完畢（Razor 已產生 HTML，或已設定重新導向）");
            }
        }

        private static string Describe(object value)
        {
            if (value == null)
            {
                return "null";
            }
            var form = value as ViewModels.GuestbookFormViewModel;
            if (form != null)
            {
                return "GuestbookFormViewModel{Name=" + form.Name + ", Content=" + form.Content + "}";
            }
            return value.ToString();
        }
    }
}
