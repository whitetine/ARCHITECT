// MVC 5 路由比對驗證：以 examples 的 RouteConfig 建立路由表，直接呼叫 Route.GetRouteData（不經過 IIS）。
// 目的：驗證「Routing 只做網址樣式比對，決定 controller / action / id」，不檢查型別或資料是否存在。
namespace Guestbook.Tests
{
    using System;
    using System.Collections.Generic;
    using System.Web;
    using System.Web.Routing;
    using Guestbook.Mvc5;

    public static class RoutingTests
    {
        public static void Register(List<KeyValuePair<string, Action>> tests)
        {
            tests.Add(new KeyValuePair<string, Action>("UT-RT-01 預設路由：/ → Guestbooks/Index；/Guestbooks/Edit/5 → Edit、id=5", DefaultRoute_Maps));
            tests.Add(new KeyValuePair<string, Action>("UT-RT-02 Routing 不檢查型別：/Guestbooks/Edit/abc 仍比對成功，id 為字串 abc", Routing_DoesNotCheckTypes));
        }

        private sealed class PathRequest : HttpRequestBase
        {
            private readonly string _path;
            public PathRequest(string path) { _path = path; }
            public override string AppRelativeCurrentExecutionFilePath { get { return _path; } }
            public override string PathInfo { get { return ""; } }
        }

        private sealed class PathContext : HttpContextBase
        {
            private readonly HttpRequestBase _request;
            public PathContext(string path) { _request = new PathRequest(path); }
            public override HttpRequestBase Request { get { return _request; } }
        }

        private static RouteData Match(string appRelativePath)
        {
            var routes = new RouteCollection();
            RouteConfig.RegisterRoutes(routes);
            return routes["Default"].GetRouteData(new PathContext(appRelativePath));
        }

        private static string Describe(RouteData data)
        {
            if (data == null) return "不符合";
            object id;
            data.Values.TryGetValue("id", out id);
            return "controller=" + data.Values["controller"] + ", action=" + data.Values["action"] + ", id=" + (id ?? "null");
        }

        private static void DefaultRoute_Maps()
        {
            RouteData root = Match("~/");
            RouteData edit = Match("~/Guestbooks/Edit/5");
            Console.WriteLine("  evidence: ~/ → " + Describe(root) + "；~/Guestbooks/Edit/5 → " + Describe(edit));
            Assert.Equal<object>("Guestbooks", root.Values["controller"], "預設 controller");
            Assert.Equal<object>("Index", root.Values["action"], "預設 action");
            Assert.Equal<object>("Edit", edit.Values["action"], "action 片段");
            Assert.Equal<object>("5", edit.Values["id"], "id 片段在路由中是字串，轉成 int 是 Model Binding 的工作");
        }

        private static void Routing_DoesNotCheckTypes()
        {
            RouteData data = Match("~/Guestbooks/Edit/abc");
            Console.WriteLine("  evidence: ~/Guestbooks/Edit/abc → " + Describe(data));
            Assert.True(data != null, "路由比對成功");
            Assert.Equal<object>("abc", data.Values["id"], "id 是字串 abc；型別轉換失敗發生在之後的 Model Binding（HT-27）");
        }
    }
}
