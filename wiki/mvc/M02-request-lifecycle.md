---
id: M02
kind: lesson
title: 請求生命週期
summary: 一個請求從網址到 HTML 的完整旅程：Routing 找到 Controller 與 Action、框架建立 Controller、參數繫結、Action 回傳 ActionResult、框架執行結果並產生回應。
tags: [mvc, routing, controller, action, actionresult, view]
prerequisites: [M01]
related: [K-routing, K-model-binding, M03, M04, K-http-request-response]
sources: [MS02, MS03, MS05, MS19, MS24, MS23, MS34, MS36, MS45, MS50, MS51, SELF]
version_scope: ASP.NET MVC 5.2（.NET Framework 4.8、C# 7.3）
status: published
updated: 2026-12-09
---

## 學習目標

1. 依序說出 MVC 5 處理一個請求的主要步驟，並標出哪些由框架完成、哪些由開發者撰寫。
2. 讀懂預設路由 `{controller}/{action}/{id}`，能把 URL 對應到 Controller 類別與 Action 方法。
3. 說出 Action 參數可以從哪裡取得值（路由片段、查詢字串、表單）。
4. 理解 Action 回傳的 `ActionResult` 只是「結果的描述」，真正產生回應的是框架。

## 先修知識

- [M01 MVC 概念](M01-mvc-concept.md)：三個角色的職責。
- [W01 Web 基礎](../web/W01-web-basics.md)：URL 結構、GET 與 POST、查詢字串。
- [O04 繼承與多型](../oop/O04-inheritance-polymorphism.md)：`ViewResult` 等類別都繼承自 `ActionResult`。

## 白話解釋

把請求想成一封寄到大公司的信：

1. **收發室（Routing）** 看信封上的地址 `/Guestbooks/Details/3`，判斷要送到「留言部（GuestbooksController）」的「查詢窗口（Details）」，附註「編號 3」。
2. **人事（框架）** 確認留言部有人上班：建立 Controller 物件。
3. **窗口人員（Action 方法）** 拿到編號 3（參數繫結），查資料，寫一張「回覆單」：要用哪個版面、附哪些資料（`ActionResult`）。
4. **印刷部（框架 + View 引擎）** 照回覆單印出正式回信（HTML），寄回給寄件人。

窗口人員自己不印信，只決定「要回什麼」。

## 正式定義

- **Routing**：預設路由定義在 `App_Start/RouteConfig.cs`，URL 樣式為 `{controller}/{action}/{id}`，預設 Controller 為 `Home`、Action 為 `Index`，`id` 為選擇性。[MS02] 對應方式為 `/[Controller]/[ActionName]/[Parameters]`。[MS02] 本課程的 examples/mvc5 沒有 HomeController，所以把預設 Controller 改成 `Guestbooks`（見下方 RouteConfig），網址 `/` 直接進入留言列表。
- **Controller**：類別名稱以 `Controller` 結尾，繼承 `System.Web.Mvc.Controller`；URL 中的 `Guestbooks` 對應到 `GuestbooksController`。
- **Action**：Controller 中可被請求呼叫的公開方法。[MS02] 沒有標示的 Action 預設回應 GET；`[HttpPost]` 表示只回應 POST。[MS05] 更精確地說：同名的多個方法中，標有選擇器屬性（例如 `[HttpPost]`）且符合本次請求的方法優先；沒有標示的方法其實接受任何 HTTP 方法，只是在 POST 時被標有 `[HttpPost]` 的同名方法取代。[MS50]
- **參數繫結（Model Binding）**：查詢字串與路由片段的值會依名稱自動對應到 Action 方法的參數。[MS02] 由框架的 model binder（預設為 `DefaultModelBinder`）完成，它「把瀏覽器請求對應到資料物件」。[MS23] 值的來源有固定的優先順序：表單 → 路由值 → 查詢字串（同名時先找到的優先）。[MS51] 詳見 M04。
- **ActionResult**：Action 一般回傳 `ActionResult`，它是各種結果類別的基底類別。[MS03] [MS45] 常見的衍生類別：

| Controller 上的方法 | 回傳的結果類別 | 意義 | 來源 |
|---|---|---|---|
| `View(model)` | `ViewResult` | 執行 View 範本產生 HTML | [MS03] |
| `PartialView(model)` | `PartialViewResult` | 執行部分檢視，產生 HTML 片段 | [MS24] |
| `RedirectToAction("Index")` | `RedirectToRouteResult` | 要求瀏覽器重新導向到另一個 Action（HTTP 302） | [MS19] [MS34] [MS36] |
| `HttpNotFound()` | `HttpNotFoundResult` | 回應「找不到」 | [MS05] |
| `new HttpStatusCodeResult(HttpStatusCode.BadRequest)` | `HttpStatusCodeResult` | 回應指定狀態碼 | [MS05] |

- **ExecuteResult**：結果物件的 `ExecuteResult` 由 action invoker（框架）呼叫，把檢視渲染到回應中。[MS24] MVC 5.2.9 的 `ControllerActionInvoker.InvokeAction` 依序執行：驗證篩選器 → 授權篩選器（`[ValidateAntiForgeryToken]` 屬於這一類）→ 取得參數值（Model Binding）→ Action 與 action filter → 執行結果。[MS50]
- **View 的尋找慣例**：`return View();` 預設尋找 `Views/{Controller}/{Action}.cshtml`。[MS03]

## 為何需要

不懂生命週期，常見的困惑都來自這裡：

- 「我沒有 `new` Controller，它從哪裡來？」→ 框架建立。
- 「Action 的參數是誰傳的？」→ Model Binding 依名稱從請求中取值。
- 「`return View()` 之後 HTML 是誰產生的？」→ 框架呼叫結果物件的 `ExecuteResult`。
- 「`RedirectToAction` 為什麼不會直接執行另一個 Action？」→ 它只回傳「重新導向」的結果，瀏覽器收到後才會送出新請求（M04、[RedirectToAction 與 PRG](K-prg-redirecttoaction.md)）。

## 範例：留言詳細頁 `/Guestbooks/Details/3`

```csharp src=examples/mvc5/Guestbook.Mvc5/App_Start/RouteConfig.cs#RouteConfig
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
```

下面的 `Details` 是**示意片段**（examples/mvc5 沒有 Details Action），用來說明參數從哪裡來；同樣的結構（檢查 id → 400、找不到 → 404、回傳 View）在 examples/mvc5 的 `Edit`（GET）中實作並以 HTTP 測試驗證（M04）。

```csharp sketch
// 自製範例：Controllers/GuestbooksController.cs（延續 M01，仍使用記憶體儲存）
using System.Linq;
using System.Net;
using System.Web.Mvc;

public class GuestbooksController : Controller
{
    private static readonly GuestbookService Service =
        new GuestbookService(new MemoryGuestbookStore());

    // GET /Guestbooks/Details/3?highlight=true
    public ActionResult Details(int? id, bool highlight = false)
    {
        if (id == null)
        {
            return new HttpStatusCodeResult(HttpStatusCode.BadRequest);  // 沒給 id
        }

        Guestbooks entry = Service.FindById(id.Value);   // 假設記憶體版 Service 提供 FindById（EF6 版本為 GuestbookService.Find）
        if (entry == null)
        {
            return HttpNotFound();                       // 找不到這則留言
        }

        ViewBag.Highlight = highlight;                   // 額外的顯示用資料（M05 會改用 ViewModel）
        return View(entry);                              // 交給 Views/Guestbooks/Details.cshtml
    }
}
```

## 逐步解說

請求：`GET /Guestbooks/Details/3?highlight=true`

| # | 步驟 | 由誰完成 | 說明 |
|---|---|---|---|
| 1 | 瀏覽器送出 GET 請求 | 瀏覽器 | W01 |
| 2 | 比對路由 | 框架 | `{controller}/{action}/{id}` → controller=`Guestbooks`、action=`Details`、id=`3`。`?highlight=true` 不屬於路由樣式，是查詢字串 |
| 3 | 找到 `GuestbooksController` 並建立物件 | 框架 | 開發者沒有寫 `new GuestbooksController()`；預設以無參數建構式建立 [MS50]；只有帶參數建構式時丟出 InvalidOperationException（UT-CF-01） |
| 4 | 選擇 Action | 框架 | 找名為 `Details` 的公開方法；這是 GET 請求，沒有 `[HttpPost]` 限制，所以符合 [MS05] [MS50] |
| 5 | 繫結參數 | 框架（model binder） | `id`：從路由片段取得字串 `"3"`，轉成 `int?` 的 3。`highlight`：從查詢字串取得 `"true"`，轉成 `bool`。名稱比對不分大小寫（官方範例用 `numtimes` 對應參數 `numTimes`）[MS02] |
| 6 | 執行 `Details` | 開發者的程式 | 檢查 id、呼叫 Service、設定 ViewBag |
| 7 | `return View(entry)` | 開發者的程式 | 建立 `ViewResult` 物件，把 `entry` 放進它的 Model。**此時尚未產生 HTML** |
| 8 | 執行結果 | 框架 | action invoker 呼叫 `ExecuteResult` [MS24]，View 引擎依慣例找到 `Views/Guestbooks/Details.cshtml` [MS03] |
| 9 | 執行 Razor 範本 | 框架執行開發者寫的範本 | 產生 HTML（M05） |
| 10 | 送出 Response | 框架 | 狀態碼 200 與 HTML |

如果網址是 `/Guestbooks/Details`（沒有 id）：步驟 5 中 `id` 得到 `null`（`UrlParameter.Optional` 允許省略；參數型別 `int?` 可以接受 null），步驟 6 回傳 `HttpStatusCodeResult(BadRequest)`，框架不會去找 View。

如果網址是 `/Guestbooks/Details/abc`：`"abc"` 無法轉成整數，`id` 會是 null，同時在 ModelState 記錄錯誤（ModelState 見 M04）。依據：`DefaultModelBinder` 轉換失敗時把例外加入 ModelState 並傳回 null [MS50]；Phase 3 以 examples/mvc5 的 `GET /Guestbooks/Edit/abc` 實測：流程紀錄顯示 `id=null`、`ModelState.IsValid=False`，Action 回應 400（HT-27）。

## 常見誤解

1. **「URL 對應到 Views 資料夾裡的檔案。」** 不是。URL 先對應到 Controller 與 Action（程式碼），View 由 Action 的結果決定。同一個 Action 也可以回傳不同的 View，或根本不回傳 View。
2. **「Action 回傳 View() 時就把 HTML 送出了。」** `View()` 只建立結果物件；HTML 是框架之後呼叫 `ExecuteResult` 才產生的。[MS24]
3. **「Model Binding 會去查資料庫。」** 不會。Model Binding 只把請求中的值（路由、查詢字串、表單）轉成參數；`Details` 中查資料的是開發者呼叫的 `Service.FindById`。（AGENTS §2）
4. **「Controller 的公開方法都是給 Action 用的，所以可以隨便加 public 方法。」** 在 MVC 5 中，Controller 的公開方法預設都可能被網址呼叫。只供內部使用的輔助方法應設為 `private`，或加上 `[NonAction]`。MVC 5.2.9 原始碼的註解明確說明：公開方法除非標示 `[NonAction]`，否則可由網址呼叫；定義在 `Controller` 基底類別上的方法（例如 `Dispose()`）不會被當成 Action。[MS50] 以 MVC 5.2.9 的 `ControllerActionInvoker` 實際執行：標上 `[NonAction]` 的 public 方法找不到（`InvokeAction` 傳回 false、方法沒有執行），一般 public 方法則被找到並執行（UT-NA-01）。`InvokeAction` 傳回 false 之後，`Controller` 會呼叫 `HandleUnknownAction` 回應 404 [MS50]；HTTP 層的 404 以「不存在的 Action」觀察（HT-24），沒有另外以 HTTP 請求呼叫 `[NonAction]` 方法。
5. **「`RedirectToAction` 會在伺服器內直接呼叫另一個 Action。」** 它回傳 `RedirectToRouteResult`，由瀏覽器再送一次請求。[MS19]

## 練習與解析

**練習 1**：依預設路由，下列網址分別對應到哪個 Controller、Action 與 id？(a) `/` (b) `/Guestbooks` (c) `/Guestbooks/Edit/7`

> **解析**：(a) 範本預設路由下是 `HomeController.Index`，id 無；examples/mvc5 已把預設 Controller 改成 Guestbooks，所以是 `GuestbooksController.Index`。(b) `GuestbooksController.Index`，id 無（Action 預設 Index）。(c) `GuestbooksController.Edit`，id=7。[MS02]
>
> 延伸觀察：因為預設值是 Guestbooks / Index，examples/mvc5 中 `RedirectToAction("Index")` 產生的網址就是 `/`（HTTP 測試中 `Location: /`，HT-03）。路由產生網址時會省略與預設值相同的片段。

**練習 2**：`public ActionResult Search(string keyword, int page = 1)`，網址 `/Guestbooks/Search?keyword=hi` 時，兩個參數的值是多少？

> **解析**：`keyword="hi"`（來自查詢字串）；`page=1`（請求中沒有 `page`，使用 C# 的預設參數值）。

**練習 3**：把步驟表中「由框架完成」的步驟挑出來，並說明開發者在哪些地方可以影響它們。

> **解析**：路由比對（開發者在 RouteConfig 定義規則）、建立 Controller（開發者決定類別名稱）、選擇 Action（開發者用方法名稱與 `[HttpPost]` 等屬性影響）、參數繫結（開發者以參數名稱與型別影響）、執行結果與尋找 View（開發者以 `View("名稱")` 或檔案位置影響）。

## 重點整理

- 生命週期：Routing → 建立 Controller → 選擇 Action → 參數繫結 → 執行 Action → 回傳 ActionResult → 框架執行結果 → Response。
- 預設路由 `{controller}/{action}/{id}`，預設 Home / Index，id 可省略。[MS02]
- 參數值依名稱從路由片段與查詢字串（以及 POST 表單，M04）取得，由 model binder 完成。[MS02] [MS23]
- Action 只回傳「結果的描述」；HTML 由框架呼叫 `ExecuteResult` 產生。[MS24]
- `RedirectToAction` 回傳 `RedirectToRouteResult`，不是直接呼叫另一個 Action。[MS19]

## 延伸與來源

- [MS02] 預設路由、Controller 與 Action、查詢字串與路由片段的繫結。
- [MS03] `ActionResult`、`View()` 的檔案尋找慣例。
- [MS05] `HttpNotFound()`、`HttpStatusCodeResult`、預設 HttpGet。
- [MS19] `RedirectToAction` 回傳 `RedirectToRouteResult`。
- [MS24] `ExecuteResult` 由 action invoker 呼叫。
- [MS23] `DefaultModelBinder` 的角色。
- [MS34] [MS36] 重新導向結果與 302；[MS45] `ActionResult` 類別。
- [MS50] ASP.NET MVC 5.2.9 原始碼：Controller 建立、Action 選擇、`InvokeAction` 順序、轉換失敗的 ModelState 錯誤、`[NonAction]`。
- [MS51] value provider 的優先順序（表單 → 路由 → 查詢字串）。
- 實際流程證據：reports/evidence/mvc5-flow-get-edit.log（GET Edit 的完整流程紀錄）。
- 生命週期表是本專案依上述來源整理的簡化流程（SELF）；省略了驗證 / 授權篩選器、action filter 等步驟（見上方 ExecuteResult 一項）。Controller factory、action invoker 的其餘實作細節超出本課程範圍。

## 相關知識頁面

- [Routing](K-routing.md)
- [Model Binding](K-model-binding.md)
- [HTTP 請求與回應](../web/K-http-request-response.md)
- 下一單元：[M03 Model 深入](M03-model-deep-dive.md)
