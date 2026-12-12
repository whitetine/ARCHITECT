// MVC 5 DefaultModelBinder 行為驗證：直接呼叫 System.Web.Mvc 5.2.9 的 DefaultModelBinder（不經過 HTTP、路由與篩選器）。
// 目的：驗證 Bind(Include) 的實際效果與限制、ViewModel 作為輸入邊界、以及「驗證在繫結時進行」（MS50）。
namespace Guestbook.Tests
{
    using System;
    using System.Collections.Generic;
    using System.Linq;
    using System.Web;
    using System.Web.Mvc;
    using System.Web.Routing;
    using Guestbook.Mvc5.Models;
    using Guestbook.Mvc5.ViewModels;

    public static class ModelBindingTests
    {
        public static void Register(List<KeyValuePair<string, Action>> tests)
        {
            tests.Add(Pair("UT-MB-01 ViewModel 作為輸入邊界：表單多送的 OwnerId、Id、CreatedAt 沒有屬性可繫結", ViewModel_IgnoresExtraFields));
            tests.Add(Pair("UT-MB-02 驗證在繫結時就完成：Action 執行前 ModelState 已含 [Required] 錯誤", Validation_HappensDuringBinding));
            tests.Add(Pair("UT-MB-03 Bind(Include=\"Id,Name,Content\")：表單送來的 OwnerId 不會被繫結", BindInclude_FiltersProperty));
            tests.Add(Pair("UT-MB-04 Bind 的限制：被排除的 [Required] OwnerId 仍會被驗證，ModelState 因此無效", BindInclude_ExcludedRequiredStillValidated));
            tests.Add(Pair("UT-MB-05 Bind(Include) 對 Create 有效：只繫結 Name、Content，其餘由伺服器設定", BindInclude_CreateOnlyNameContent));
            tests.Add(Pair("UT-MB-07 Database First 的 partial class + MetadataType：驗證屬性在 Model Binding 時生效", DbFirstMetadata_Validates));
            tests.Add(Pair("UT-VD-01 Controller 的 ViewBag 與 ViewData 是同一份資料（不同寫法）", ViewBag_SharesViewData));
            tests.Add(Pair("UT-MB-06 沒有無參數建構式的模型：DefaultModelBinder 建立物件時丟出 MissingMethodException", NoParameterlessCtor_Throws));
            tests.Add(Pair("UT-JS-01 Controller.Json(...) 預設 DenyGet：以 GET 執行 JsonResult 會丟出 InvalidOperationException", Json_DeniesGetByDefault));
        }

        public sealed class OnlyCtorWithArgs
        {
            public OnlyCtorWithArgs(string name) { Name = name; }
            public string Name { get; set; }
        }

        private static void NoParameterlessCtor_Throws()
        {
            var form = new FormCollection { { "Name", "小明" } };
            ModelStateDictionary ms;
            var ex = Assert.Throws<MissingMethodException>(() => Bind(typeof(OnlyCtorWithArgs), form, null, out ms), "應丟出 MissingMethodException");
            Console.WriteLine("  evidence: " + ex.GetType().Name + "：" + ex.Message);
        }

        private static void DbFirstMetadata_Validates()
        {
            var form = new FormCollection { { "Name", "" }, { "Content", "嗨" } };
            ModelStateDictionary ms;
            Bind(typeof(DbFirst.Guestbooks), form, null, out ms);
            Console.WriteLine("  evidence: ModelState.IsValid=" + ms.IsValid + "; " + Errors(ms));
            Assert.True(!ms.IsValid, "metadata 類別上的 [Required] 生效");
            Assert.True(ms["Name"].Errors.Any(e => e.ErrorMessage == "請輸入名稱"), "錯誤訊息來自 metadata 類別");
        }

        private sealed class ProbeController : Controller
        {
            public JsonResult MakeJson(object data)
            {
                return Json(data);
            }
        }

        private sealed class FakeRequest : HttpRequestBase
        {
            private readonly string _method;
            public FakeRequest(string method) { _method = method; }
            public override string HttpMethod { get { return _method; } }
        }

        private sealed class FakeContext : HttpContextBase
        {
            private readonly HttpRequestBase _request;
            public FakeContext(string method) { _request = new FakeRequest(method); }
            public override HttpRequestBase Request { get { return _request; } }
        }

        private static void Json_DeniesGetByDefault()
        {
            var controller = new ProbeController();
            JsonResult result = controller.MakeJson(new { name = "小明" });
            var context = new ControllerContext(new FakeContext("GET"), new RouteData(), controller);
            var ex = Assert.Throws<InvalidOperationException>(() => result.ExecuteResult(context), "GET + DenyGet 應丟出例外");
            Console.WriteLine("  evidence: JsonRequestBehavior=" + result.JsonRequestBehavior + "；GET 執行結果：" + ex.GetType().Name);
            Assert.Equal(JsonRequestBehavior.DenyGet, result.JsonRequestBehavior, "Json(data) 的預設值");
        }

        private static void ViewBag_SharesViewData()
        {
            var controller = new ProbeController();
            controller.ViewBag.Title = "留言板";
            controller.ViewData["Count"] = 3;
            int countFromViewBag = controller.ViewBag.Count;
            Console.WriteLine("  evidence: ViewBag.Title → ViewData[\"Title\"]=" + controller.ViewData["Title"]
                + "；ViewData[\"Count\"] → ViewBag.Count=" + countFromViewBag);
            Assert.Equal<object>("留言板", controller.ViewData["Title"], "ViewBag 寫入、ViewData 讀出");
            Assert.Equal(3, countFromViewBag, "ViewData 寫入、ViewBag 讀出");
        }

        private static KeyValuePair<string, Action> Pair(string name, Action action)
        {
            return new KeyValuePair<string, Action>(name, action);
        }

        private static object Bind(Type type, FormCollection form, string include, out ModelStateDictionary modelState)
        {
            var bindingContext = new ModelBindingContext
            {
                ModelMetadata = ModelMetadataProviders.Current.GetMetadataForType(null, type),
                ModelName = "",
                ValueProvider = form.ToValueProvider(),
                ModelState = new ModelStateDictionary()
            };
            if (include != null)
            {
                // 與 Action 參數上的 [Bind(Include = ...)] 相同：框架把它轉成 PropertyFilter
                var bind = new BindAttribute { Include = include };
                bindingContext.PropertyFilter = bind.IsPropertyAllowed;
            }
            object model = new DefaultModelBinder().BindModel(new ControllerContext(), bindingContext);
            modelState = bindingContext.ModelState;
            return model;
        }

        private static string Errors(ModelStateDictionary modelState)
        {
            return string.Join("; ", modelState.Where(kv => kv.Value.Errors.Count > 0)
                .Select(kv => kv.Key + "=" + string.Join("/", kv.Value.Errors.Select(e => e.ErrorMessage))));
        }

        private static void ViewModel_IgnoresExtraFields()
        {
            var form = new FormCollection { { "Name", "小明" }, { "Content", "嗨" }, { "OwnerId", "attacker" }, { "Id", "999" }, { "CreatedAt", "2000-01-01" } };
            ModelStateDictionary ms;
            var vm = (GuestbookFormViewModel)Bind(typeof(GuestbookFormViewModel), form, null, out ms);
            Console.WriteLine("  evidence: Name=" + vm.Name + ", Content=" + vm.Content + ", ModelState.IsValid=" + ms.IsValid);
            Assert.Equal("小明", vm.Name, "Name 已繫結");
            Assert.True(ms.IsValid, "沒有錯誤");
            Assert.True(typeof(GuestbookFormViewModel).GetProperty("OwnerId") == null, "ViewModel 沒有 OwnerId 屬性");
        }

        private static void Validation_HappensDuringBinding()
        {
            var form = new FormCollection { { "Name", "" }, { "Content", new string('x', 501) } };
            ModelStateDictionary ms;
            Bind(typeof(GuestbookFormViewModel), form, null, out ms);
            Console.WriteLine("  evidence: " + Errors(ms));
            Assert.True(!ms.IsValid, "繫結結束時 ModelState 已無效");
            Assert.True(ms["Name"].Errors.Any(e => e.ErrorMessage == "請輸入名稱"), "Name 的 [Required] 訊息");
            Assert.True(ms["Content"].Errors.Any(e => e.ErrorMessage == "留言最多 500 字"), "Content 的 [StringLength] 訊息");
        }

        private static void BindInclude_FiltersProperty()
        {
            var form = new FormCollection { { "Id", "5" }, { "Name", "小明" }, { "Content", "改過" }, { "OwnerId", "attacker" } };
            ModelStateDictionary ms;
            var entity = (Guestbooks)Bind(typeof(Guestbooks), form, "Id,Name,Content", out ms);
            Console.WriteLine("  evidence: Id=" + entity.Id + ", OwnerId=" + (entity.OwnerId ?? "null") + ", CreatedAt=" + entity.CreatedAt.ToString("yyyy-MM-dd"));
            Assert.Equal(5, entity.Id, "Id 已繫結");
            Assert.Equal<string>(null, entity.OwnerId, "OwnerId 不在 Include 中，表單的值被忽略");
            Assert.Equal(DateTime.MinValue, entity.CreatedAt, "CreatedAt 是預設值 0001-01-01");
        }

        private static void BindInclude_ExcludedRequiredStillValidated()
        {
            var form = new FormCollection { { "Id", "5" }, { "Name", "小明" }, { "Content", "改過" } };
            ModelStateDictionary ms;
            Bind(typeof(Guestbooks), form, "Id,Name,Content", out ms);
            Console.WriteLine("  evidence: ModelState.IsValid=" + ms.IsValid + "; " + Errors(ms));
            Assert.True(!ms.IsValid, "ModelState 無效");
            Assert.True(ms.ContainsKey("OwnerId") && ms["OwnerId"].Errors.Count > 0, "錯誤出現在沒被繫結的 OwnerId 上");
        }

        private static void BindInclude_CreateOnlyNameContent()
        {
            var form = new FormCollection { { "Name", "小明" }, { "Content", "嗨" }, { "OwnerId", "attacker" }, { "CreatedAt", "2000-01-01" } };
            ModelStateDictionary ms;
            var entity = (Guestbooks)Bind(typeof(Guestbooks), form, "Name,Content", out ms);
            Console.WriteLine("  evidence: OwnerId=" + (entity.OwnerId ?? "null") + ", CreatedAt=" + entity.CreatedAt.ToString("yyyy-MM-dd") + ", ModelState.IsValid=" + ms.IsValid + "; " + Errors(ms));
            Assert.Equal<string>(null, entity.OwnerId, "OwnerId 沒有從表單繫結");
            Assert.Equal(DateTime.MinValue, entity.CreatedAt, "CreatedAt 沒有從表單繫結");
        }
    }
}
