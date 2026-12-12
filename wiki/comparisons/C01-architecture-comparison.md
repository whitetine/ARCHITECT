---
id: C01
kind: lesson
title: 架構比較
summary: 區分三組常被混為一談的概念：MVC 與三層式架構（N-Layer）、layer 與 tier、ASP.NET MVC 5 與 ASP.NET Core MVC（以及 EF6 與 EF Core）。回答「MVC 是否等於三層式架構？」
tags: [comparisons, architecture, mvc, n-layer, layer, tier, aspnet-core, ef-core]
prerequisites: [M01]
related: [K-mvc-vs-three-tier, K-separation-of-concerns, M03, W02, K-code-first-vs-database-first, P02]
sources: [MS22, MS18, MS17, MS01, MS04, MS50, MS53, SELF]
version_scope: 概念比較；主線為 ASP.NET MVC 5.2 / .NET Framework 4.8 / EF6；ASP.NET Core MVC 與 EF Core 僅作對照
status: published
updated: 2026-12-09
---

## 學習目標

1. 說明 MVC（職責分離模式）與三層式架構（UI / BLL / DAL）的差異，以及兩者如何同時出現在一個專案中。
2. 區分 layer（邏輯分層）與 tier（實體部署）。
3. 指出 ASP.NET MVC 5 與 ASP.NET Core MVC 的主要差異，避免把 Core 的 API 用在 MVC 5。
4. 指出 EF6 與 EF Core 的關係，避免混用。
5. 回答常見疑問：**MVC 是否等於三層式架構？**

## 先修知識

- [M01 MVC 概念](../mvc/M01-mvc-concept.md)：Model、View、Controller 的職責。
- 建議已讀 [M03 Model 深入](../mvc/M03-model-deep-dive.md)：Service 與資料存取的位置。
- 建議已讀 [W02 為何需要架構](../web/W02-why-architecture.md)：關注點分離。

## 白話解釋

「MVC」和「三層式架構」都在回答「程式要怎麼分工」，但切的方向不同：

- **MVC** 像餐廳的「前場」分工：誰接待客人（Controller）、誰端出餐點的樣子（View）、餐點本身是什麼（Model）。它關心的是**一次請求怎麼被處理、畫面怎麼產生**。
- **三層式架構** 像整間餐廳的「部門」分工：外場（UI）、廚房（商業邏輯）、倉庫（資料存取）。它關心的是**整個應用程式的程式碼依職責放在哪一層、哪一層可以呼叫哪一層**。

所以常見的情況是：MVC 只是三層中「UI 那一層」的內部組織方式，廚房與倉庫另外存在。

> 比喻的限制：真實的分層不只三層，名稱也不固定；Model 在 MVC 裡的範圍會隨架構不同，可能同時包含部分商業邏輯（見 M03）。

「layer 與 tier」是另一個常混淆的點：layer 是「程式碼放在哪個抽屜」，tier 是「程式實際跑在哪台機器」。三個抽屜可以放在同一個櫃子（同一台伺服器）裡。

## 正式定義

- **Layer（層）**：應用程式內的**邏輯**分離。[MS22 §What are layers?]
- **Tier（階層）**：應用程式邏輯實際分散到不同伺服器或程序時，這些**實體部署目標**稱為 tier；N-Layer 應用程式部署在單一 tier 很常見。[MS22 §What are layers?]
- **傳統 N-Layer**：UI、BLL（Business Logic Layer）、DAL（Data Access Layer）。UI 只與 BLL 互動，BLL 透過 DAL 存取資料；UI 不應直接呼叫 DAL。[MS22 §Traditional "N-Layer" architecture applications]
- **MVC**：把應用程式分成 Model、View、Controller 三組元件以達成關注點分離的架構模式；View 與 Controller 依賴 Model，Model 不依賴兩者。[MS18 §MVC pattern] [MS01]
- **ASP.NET MVC 5**：以「ASP.NET Web Application（.NET Framework）」專案範本建立的 MVC 框架 [MS01]；它建立在 System.Web 上：Controller 基底類別是 `System.Web.Mvc.Controller`，請求物件是 `System.Web` 的 `HttpRequestBase` [MS50]；examples/mvc5 的專案也必須參考 System.Web 才能建置。MS01 頁首也提示：有使用 ASP.NET Core MVC 的新版教學。本課程依 AGENTS §2 仍以 MVC 5 為主線。
- **ASP.NET Core MVC**：建立在 ASP.NET Core 上的輕量、開源 MVC 框架。[MS18 §ASP.NET Core MVC]
- **EF6 與 EF Core**：EF6 是為 .NET Framework 設計的 ORM，穩定且受支援但不再積極開發；EF Core 不是 EF6 的直接替代品，搬移通常需要修改程式。[MS17 §EF6] [MS17 §Guidance for existing EF6 applications]

## 為何需要

1. **避免錯誤的架構判斷**：以為「用了 MVC 就分好層」，結果把 SQL 寫在 Controller 裡，UI 直接碰資料存取，違反分層的規則。[MS22]
2. **避免錯誤的部署想像**：以為三層就要三台伺服器；其實 layer 是邏輯分離，可以全部部署在一台。[MS22]
3. **避免版本混用**：網路上大量範例是 ASP.NET Core 與 EF Core；複製到 MVC 5 / EF6 專案會無法編譯，或意思不同。
4. **為綜合評量（P02）做準備**：情境題常要求說出「這段程式屬於哪一層、MVC 的哪個角色」。

## 範例：同一個 Guestbook，兩種視角

```text
                    ┌──────────────── UI layer（MVC 在這一層內部分工）────────────────┐
  瀏覽器 ──HTTP──▶  │  GuestbooksController ──選擇──▶ View（Index.cshtml）              │
                    │        │  使用 ViewModel（GuestbookFormViewModel）                 │
                    └────────┼──────────────────────────────────────────────────────────┘
                             ▼
                    ┌──── Business logic layer ────┐
                    │  GuestbookService             │  規則：只能回覆一層、只有作者能編輯
                    └────────┬─────────────────────┘
                             ▼
                    ┌──── Data access layer ───────┐
                    │  GuestbookContext（EF6）       │  DbSet<Guestbooks>
                    └────────┬─────────────────────┘
                             ▼
                         SQL Server
```

同一份程式碼用兩種視角標記（自撰對照，不是框架規定）：

| 類別 | MVC 視角 | N-Layer 視角 |
|---|---|---|
| `GuestbooksController` | Controller | UI layer |
| `Index.cshtml`、`_ReplyItem.cshtml` | View | UI layer |
| `GuestbookFormViewModel` | Model（給 View 用的 ViewModel） | UI layer |
| `GuestbookService` | Model（廣義：商業邏輯） | Business logic layer |
| `Guestbooks`（Entity） | Model（廣義：領域資料） | 跨層共用的資料類別 |
| `GuestbookContext` | 不屬於 MVC 三角色 | Data access layer |

MVC 5 與 ASP.NET Core MVC 的對照（下方 Core 程式碼**不可**用在本課程的 MVC 5 專案）：

```csharp sketch
// ASP.NET MVC 5（本課程主線；示意片段，完整且經建置與測試的版本見 M04）
public class GuestbooksController : Controller          // System.Web.Mvc.Controller
{
    public ActionResult Edit(int? id)
    {
        if (id == null) return new HttpStatusCodeResult(HttpStatusCode.BadRequest);
        var entry = _service.Find(id.Value);
        if (entry == null) return HttpNotFound();
        // ...
        return View(model);
    }
}
```

```csharp core
// ASP.NET Core MVC（僅供對照，不可混入 MVC 5）
public class GuestbooksController : Controller          // Microsoft.AspNetCore.Mvc.Controller
{
    private readonly GuestbookService _service;
    public GuestbooksController(GuestbookService service) // 由內建 DI 提供
    {
        _service = service;
    }

    public IActionResult Edit(int? id)
    {
        if (id == null) return BadRequest();
        var entry = _service.Find(id.Value);
        if (entry == null) return NotFound();
        // ...
        return View(model);
    }
}
```

## 逐步解說

**A. 一次「編輯留言」請求，兩種視角怎麼描述**

1. 瀏覽器送出 `POST /Guestbooks/Edit/5`。框架依路由找到 `GuestbooksController.Edit`（MVC：Controller 是請求進入點 [MS18 §Controller Responsibilities]；N-Layer：進入 UI layer）。
2. 框架以 Model Binding 建立 `GuestbookFormViewModel`（框架行為，見 M04）。
3. Controller 呼叫 `_service.Find(5)`、`_service.CanModify(...)`、`_service.Update(...)`（N-Layer：UI 只與 BLL 互動 [MS22]）。
4. Service 透過 `GuestbookContext` 讀寫資料（N-Layer：BLL 經由 DAL 存取資料）。
5. Controller 回傳 `RedirectToAction("Index")`，回應 302；瀏覽器的下一個 GET 請求由 View 產生 HTML（MVC：View 負責呈現）。

→ MVC 說明的是步驟 1、2、5 中「誰處理請求、誰產生畫面」；N-Layer 說明的是步驟 3、4 中「哪一層可以呼叫哪一層」。

**B. 如果 Controller 直接寫 `db.Guestbooks.Find(5)`？**

- 從 MVC 的角度：仍然是「Controller 操作 Model」，沒有違反 MVC 的定義（MVC 本身不規定資料存取放哪裡）。
- 從 N-Layer 的角度：UI 直接呼叫 DAL，違反「UI 不應直接呼叫 DAL」。[MS22]
- 本課程的教學主線是 Controller → Service → Context（開發者設計的選擇，不是 MVC 規定；小型範例中 Controller 直接用 Context 也很常見）。

**C. MVC 5 → Core 的差異逐行看**

| MVC 5 寫法 | Core 寫法 | 說明 |
|---|---|---|
| `System.Web.Mvc.Controller` | `Microsoft.AspNetCore.Mvc.Controller` | 同名不同類別 |
| `ActionResult` | 常用 `IActionResult` | Core 的 Action 常回傳介面 |
| `HttpNotFound()` | `NotFound()` [MS53] | 方法名稱不同；都產生 404 |
| `new HttpStatusCodeResult(HttpStatusCode.BadRequest)` | `BadRequest()` [MS53] | 都產生 400 |
| 在建構式中 `new GuestbookContext()` | 建構式參數由內建 DI 提供 [MS18 §Dependency injection] | MVC 5 沒有內建 DI 容器，只有 `DependencyResolver` 擴充點；沒有設定時以無參數建構式建立 Controller [MS50]；只有帶參數建構式會建立失敗（UT-CF-01），設定自訂 `DependencyResolver` 後可以建立（UT-CF-03） |
| HTML helper：`@Html.EditorFor(m => m.Name)` | 另有 Tag Helper：`<input asp-for="Name" />` [MS18 §Tag Helpers] | MVC 5 沒有 Tag Helper |

（依據：MVC 5 欄的寫法都出現在 examples/mvc5 中，經建置並以 HTTP 測試驗證回應碼：缺少 id → 400、不存在 → 404（HT-10、HT-15）。Core 欄的 `NotFound()`、`BadRequest()` 依 ASP.NET Core 8.0 的 `ControllerBase` API 頁 [MS53]，`IActionResult` 出現在 MS18 的範例中 [MS18]；本專案**沒有**建置或執行任何 ASP.NET Core 程式碼，Core 欄只是名稱對照。）

## 常見誤解

1. **MVC 就是三層式架構**：不是。MVC 是職責分離模式，主要組織 UI 與請求處理；三層式架構是整個應用程式的邏輯分層。兩者可以同時使用（AGENTS §2）。詳見 [MVC 與三層式架構](K-mvc-vs-three-tier.md)。
2. **Model = DAL**：Model 的範圍依架構而異，可能包含商業邏輯與領域資料（M03）。例如 MS04 的教學把實體類別與 DbContext 都放在 Models 資料夾 [MS04]，但這是專案的組織方式，不代表 Model 就等於資料存取。
3. **三層就是三台伺服器**：layer 是邏輯分離，tier 才是實體部署；N-Layer 部署在單一 tier 很常見。[MS22]
4. **View 屬於 UI layer，所以可以直接查資料庫**：同一層不代表可以做所有事；View 只負責呈現，資料應由 Controller 準備好。[MS18 §View Responsibilities]
5. **ASP.NET Core MVC 是 MVC 5 的新版，程式碼可以直接套用**：兩者建立在不同平台（System.Web 與 ASP.NET Core），API 不同。
6. **EF Core 是 EF6 的升級版**：EF Core 不是 EF6 的直接替代品，搬移需要修改程式，EDMX 也沒有支援計畫。[MS17]

## 練習與解析

**練習 1**：下列敘述對嗎？「我們的專案用 MVC，所以已經是三層式架構了。」

> **解析**：不對。MVC 只規定 Model、View、Controller 的職責；如果 Controller 直接寫 SQL、商業規則散在 Action 裡，就沒有分出 BLL 與 DAL。是否分層要看程式碼的依賴方向。

**練習 2**：一個 MVC 5 網站，Controller、Service、DbContext 分成三個專案（.csproj），全部發布到同一台 IIS 伺服器，資料庫在另一台機器。請問有幾個 layer、幾個 tier？

> **解析**：layer 至少三個（UI、BLL、DAL，邏輯分離）；tier 可以說有兩個：Web 伺服器與資料庫伺服器（實體部署目標）。專案數量不等於 tier 數量。[MS22]

**練習 3**：找出下列程式碼不能放進 MVC 5 專案的地方，並改寫。

```csharp core
public IActionResult Details(int id)
{
    var entry = _service.Find(id);
    if (entry == null) return NotFound();
    return View(entry);
}
```

> **解析**：`IActionResult` 與 `NotFound()` 是 ASP.NET Core 的寫法。MVC 5 改為：
>
> ```csharp sketch
> public ActionResult Details(int id)
> {
>     var entry = _service.Find(id);
>     if (entry == null) return HttpNotFound();
>     return View(entry);
> }
> ```
>
> （`HttpNotFound()` 是 MVC 5 `Controller` 的方法；examples/mvc5 的 Edit 就用它回應 404，HT-15 實測。）

**練習 4**：在本課程的 Guestbook 中，「只能回覆一層」這條規則應該放在哪一層？如果放在 View（只是不顯示回覆按鈕）夠不夠？

> **解析**：放在 Business logic layer（`GuestbookService`），由 Controller 呼叫並在伺服端拒絕。只在 View 隱藏按鈕不夠，因為使用者可以自己送出 HTTP 請求繞過畫面（伺服端驗證，見 M04、P01）。

## 重點整理

- MVC 是職責分離模式；三層式架構是應用程式的邏輯分層；兩者處理的問題不同，可以同時使用。
- 常見組合：MVC 是 UI layer 的內部組織；Service 是 BLL；DbContext 是 DAL。這是設計選擇，不是 MVC 的規定。
- layer 是邏輯分離，tier 是實體部署。
- ASP.NET MVC 5 與 ASP.NET Core MVC、EF6 與 EF Core 是不同的產品；範例不可混用。

## 延伸與來源

- [MS22] Layer 與 tier、傳統 N-Layer、Clean Architecture（依賴反轉，需要 DI 前置知識，本課程不展開）。
- [MS18] MVC 模式的職責與依賴方向；ASP.NET Core MVC 的 DI 與 Tag Helper（僅供對照）。
- [MS17] EF6 與 EF Core 的定位與搬移建議。
- [MS01] ASP.NET MVC 5 概觀。
- [MS04] Model 的範圍。
- [MS50] MVC 5.2.9 原始碼：Controller 建立方式（DependencyResolver 與無參數建構式）。
- [MS53] ASP.NET Core 的 `ControllerBase`（`NotFound()`、`BadRequest()`；僅供對照）。
- 限制：Core 欄沒有實際建置或執行；MVC 5 欄的完整程式碼見 M04（與 examples/mvc5 同步）。

## 相關知識頁面

- [MVC 與三層式架構](K-mvc-vs-three-tier.md)
- [關注點分離](../web/K-separation-of-concerns.md)
- [M03 Model 深入](../mvc/M03-model-deep-dive.md)
- [W02 為何需要架構](../web/W02-why-architecture.md)
- [Code First 與 Database First](../data-access/K-code-first-vs-database-first.md)
- [P02 綜合評量](../practice/P02-assessment.md)
