---
id: K-routing
kind: concept
title: Routing（路由）
summary: Routing 依 URL 樣式決定由哪個 Controller 的哪個 Action 處理請求；MVC 5 的預設樣式是 {controller}/{action}/{id}。
tags: [mvc, routing, http]
prerequisites: [K-http-request-response]
related: [M02, K-model-binding, C01]
sources: [MS02, MS18, MS51, SELF]
version_scope: ASP.NET MVC 5.2
status: published
updated: 2026-12-08
code_verified: true
---

## 白話解釋

Routing 是收發室：看信封上的地址（URL 路徑），決定這封信交給哪個部門（Controller）的哪個窗口（Action），順便把地址中的編號（id）抄下來交給窗口。

## 正式定義

- MVC 5 的預設路由在 `App_Start/RouteConfig.cs` 以 `routes.MapRoute` 註冊：URL 樣式 `{controller}/{action}/{id}`，預設 `controller = "Home"`、`action = "Index"`、`id = UrlParameter.Optional`。[MS02]
- 對應規則：`/[Controller]/[ActionName]/[Parameters]`；未指定 Action 時使用 `Index`。[MS02]
- 路由片段（例如 `{id}`）的值會對應到同名的 Action 參數。[MS02] 路由比對出的值是**字串**；轉成 `int` 是之後 Model Binding 的工作，而且表單或查詢字串中的同名值也會參與（表單優先於路由值，路由值優先於查詢字串）。[MS51]

examples/mvc5 的路由設定（預設 Controller 改成 Guestbooks）：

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

Visual Studio 範本的預設 Controller 是 Home；examples/mvc5 改成 Guestbooks，所以下表的 `/` 對應 GuestbooksController（UT-RT-01 以這份 RouteConfig 實測）。

| URL | Controller | Action | id |
|---|---|---|---|
| `/` | GuestbooksController | Index | — |
| `/Guestbooks` | GuestbooksController | Index | — |
| `/Guestbooks/Edit/5` | GuestbooksController | Edit | 5 |
| `/Guestbooks/Edit/5?from=list` | GuestbooksController | Edit | 5（`from` 是查詢字串，不是路由片段） |

**版本差異**：ASP.NET Core MVC 的慣例式路由寫法是 `{controller=Home}/{action=Index}/{id?}`，並另有屬性路由等功能。[MS18] 這是 Core 的寫法，不可直接用在 MVC 5 專案（見 [C01](../comparisons/C01-architecture-comparison.md)）。

## 常見誤解

1. **Routing 找的是 View 檔案**：Routing 找的是 Controller 與 Action；View 由 Action 決定。
2. **查詢字串也是路由的一部分**：`?` 之後是查詢字串，不參與路由樣式比對，但仍會由 Model Binding 對應到參數。
3. **Routing 會檢查 id 是否存在於資料庫**：不會，Routing 只做字串樣式比對；資料是否存在由 Action 自行檢查（例如 `HttpNotFound()`，HT-10：`/Guestbooks/Edit/99999` → 404）。
4. **Routing 會檢查 id 是不是數字**：預設路由沒有限制，`/Guestbooks/Edit/abc` 一樣比對成功，id 是字串 `abc`（UT-RT-02）；轉型失敗發生在 Model Binding（HT-27）。

## 延伸與來源

- [MS02] MVC 5 預設路由與對應規則。
- [MS18] ASP.NET Core MVC 的路由寫法（僅供比較）。
- [MS51] value provider 的優先順序。
- 行為證據：UT-RT-01、UT-RT-02（以 examples 的 RouteConfig 直接比對）、HT-10、HT-24、HT-27。
- 本專案不登錄位於 `older-versions-1` 的舊版路由文件（決策 I10），自訂路由與屬性路由暫不納入初學單元。

## 相關知識頁面

- [M02 請求生命週期](M02-request-lifecycle.md)
- [Model Binding](K-model-binding.md)
- [C01 架構比較](../comparisons/C01-architecture-comparison.md)
