// Phase 4 Task 1：補上 Phase 3 只有原始碼依據的兩項行為，改以實際執行 MVC 5.2.9 的元件驗證。
//   UT-NA-01  [NonAction]：ControllerActionInvoker 找不到被標記的方法（InvokeAction 傳回 false）。
//   UT-CF-01  預設 Controller Factory：Controller 沒有無參數建構式時丟出 InvalidOperationException。
//   UT-CF-02  同上，有無參數建構式時可以建立。
//   UT-CF-03  設定自訂 DependencyResolver 後，帶參數建構式的 Controller 也能建立（MVC 5 的擴充點，不是內建 DI 容器）。
// 這些測試直接呼叫框架類別，不經過 IIS；「InvokeAction 傳回 false 之後呼叫 HandleUnknownAction（404）」
// 是 Controller.ExecuteCore 的行為，HTTP 層的 404 已由 HT-24（不存在的 Action）觀察。
namespace Guestbook.Tests
{
    using System;
    using System.Collections.Generic;
    using System.Web;
    using System.Web.Mvc;
    using System.Web.Routing;

    public static class ControllerPipelineTests
    {
        public static void Register(List<KeyValuePair<string, Action>> tests)
        {
            tests.Add(new KeyValuePair<string, Action>("UT-NA-01 [NonAction]：public 方法加上 [NonAction] 後，ControllerActionInvoker 找不到它（InvokeAction=false）；一般 public 方法可以執行", NonAction_IsNotInvokable));
            tests.Add(new KeyValuePair<string, Action>("UT-CF-01 預設 Controller Factory：Controller 只有帶參數建構式 → InvalidOperationException（內層 MissingMethodException）", Factory_NoParameterlessCtor_Throws));
            tests.Add(new KeyValuePair<string, Action>("UT-CF-02 預設 Controller Factory：有無參數建構式的 Controller 可以建立", Factory_ParameterlessCtor_Works));
            tests.Add(new KeyValuePair<string, Action>("UT-CF-03 設定自訂 DependencyResolver 後，帶參數建構式的 Controller 可以建立（測試結束後還原）", Factory_CustomResolver_Works));
        }

        // ---------------------------------------------------------------- NonAction
        public sealed class NonActionProbeController : Controller
        {
            public static int VisibleCalls;
            public static int HelperCalls;

            public ActionResult Visible()
            {
                VisibleCalls++;
                return new EmptyResult();
            }

            [NonAction]
            public ActionResult Helper()
            {
                HelperCalls++;
                return new EmptyResult();
            }
        }

        private sealed class GetRequest : HttpRequestBase
        {
            public override string HttpMethod { get { return "GET"; } }
            public override System.Collections.Specialized.NameValueCollection Headers { get { return new System.Collections.Specialized.NameValueCollection(); } }
        }

        private sealed class GetContext : HttpContextBase
        {
            private readonly HttpRequestBase _request = new GetRequest();
            private readonly System.Collections.IDictionary _items = new System.Collections.Hashtable();
            public override HttpRequestBase Request { get { return _request; } }
            public override System.Collections.IDictionary Items { get { return _items; } }
            public override System.Security.Principal.IPrincipal User { get; set; }
        }

        private static void NonAction_IsNotInvokable()
        {
            NonActionProbeController.VisibleCalls = 0;
            NonActionProbeController.HelperCalls = 0;
            var controller = new NonActionProbeController { ValidateRequest = false };
            var routeData = new RouteData();
            routeData.Values["controller"] = "NonActionProbe";
            var context = new ControllerContext(new GetContext(), routeData, controller);
            var invoker = new ControllerActionInvoker();

            routeData.Values["action"] = "Visible";
            bool visible = invoker.InvokeAction(context, "Visible");
            routeData.Values["action"] = "Helper";
            bool helper = invoker.InvokeAction(context, "Helper");

            Console.WriteLine("  evidence: InvokeAction(\"Visible\")=" + visible + "（執行次數 " + NonActionProbeController.VisibleCalls
                + "）；InvokeAction(\"Helper\")=" + helper + "（執行次數 " + NonActionProbeController.HelperCalls + "）");
            Assert.True(visible && NonActionProbeController.VisibleCalls == 1, "一般 public 方法被找到並執行");
            Assert.True(!helper && NonActionProbeController.HelperCalls == 0, "[NonAction] 方法沒有被找到、沒有執行");
        }

        // ---------------------------------------------------------------- Controller Factory
        public sealed class NeedsServiceController : Controller
        {
            public readonly string Service;

            public NeedsServiceController(string service)
            {
                Service = service;
            }
        }

        public sealed class PlainController : Controller
        {
        }

        /// <summary>DefaultControllerFactory.GetControllerInstance 是 protected；以子類別公開它（不改變行為）。</summary>
        private sealed class ExposedFactory : DefaultControllerFactory
        {
            public IController Create(Type type)
            {
                var rc = new RequestContext(new GetContext(), new RouteData());
                return GetControllerInstance(rc, type);
            }
        }

        private static void Factory_NoParameterlessCtor_Throws()
        {
            var ex = Assert.Throws<InvalidOperationException>(() => new ExposedFactory().Create(typeof(NeedsServiceController)),
                "沒有無參數建構式");
            string inner = ex.InnerException == null ? "(無)" : ex.InnerException.GetType().Name;
            Console.WriteLine("  evidence: " + ex.GetType().Name + "：" + ex.Message + "｜內層：" + inner);
            Assert.True(ex.InnerException is MissingMethodException, "內層例外為 MissingMethodException");
        }

        private static void Factory_ParameterlessCtor_Works()
        {
            IController c = new ExposedFactory().Create(typeof(PlainController));
            Console.WriteLine("  evidence: 建立 " + c.GetType().Name);
            Assert.True(c is PlainController, "建立成功");
        }

        private sealed class TinyResolver : IDependencyResolver
        {
            public object GetService(Type serviceType)
            {
                return serviceType == typeof(NeedsServiceController) ? new NeedsServiceController("由 resolver 提供") : null;
            }

            public IEnumerable<object> GetServices(Type serviceType)
            {
                return new object[0];
            }
        }

        private static void Factory_CustomResolver_Works()
        {
            IDependencyResolver original = DependencyResolver.Current;
            try
            {
                DependencyResolver.SetResolver(new TinyResolver());
                var c = (NeedsServiceController)new ExposedFactory().Create(typeof(NeedsServiceController));
                Console.WriteLine("  evidence: 自訂 resolver 建立 NeedsServiceController，Service=" + c.Service);
                Assert.Equal("由 resolver 提供", c.Service, "resolver 提供建構式參數");
            }
            finally
            {
                DependencyResolver.SetResolver(original);
            }
        }
    }
}
