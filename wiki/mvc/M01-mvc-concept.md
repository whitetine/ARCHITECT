---
id: M01
kind: lesson
title: MVC 概念
summary: Model、View、Controller 各自負責什麼、彼此如何依賴，以及 MVC 與 OOP、三層式架構的關係；把 W02 的混雜留言板拆成 MVC 的骨架。
tags: [mvc, architecture, separation-of-concerns, guestbook]
prerequisites: [O05, W02]
related: [K-separation-of-concerns, M02, M03, C01, K-mvc-vs-three-tier, K-model-entity-viewmodel]
sources: [MS02, MS03, MS18, MS01, S04, MS22, MS50, SELF]
version_scope: ASP.NET MVC 5（.NET Framework 4.8、C# 7.3）；MVC 職責定義與框架無關
status: published
updated: 2026-12-09
---

## 學習目標

1. 說出 Model、View、Controller 的職責，以及什麼「不該」放在各自裡面。
2. 畫出三者的依賴方向：誰知道誰、誰不知道誰。
3. 把 W02 的混雜留言板對應到 MVC 三個角色。
4. 回答常見疑問：**OOP 與 MVC 有何關聯？MVC 是否等於三層式架構？Model 是否等於資料庫？**

## 先修知識

- [W02 為何需要架構](../web/W02-why-architecture.md)：混雜程式碼的問題、關注點分離。
- [O05 物件協作](../oop/O05-object-collaboration.md)：`GuestbookService`、依賴與組合。
- [W01 Web 基礎](../web/W01-web-basics.md)：Request / Response。

## 白話解釋

把網站想成一間餐廳：

- **Controller 是服務生**：接待客人（接收請求），把點單交給廚房，拿到菜後決定用哪個盤子端出去。服務生不自己煮菜。
- **Model 是廚房與食材**：真正處理資料與規則的地方，例如「留言內容不能空白」、「讀出所有留言」。廚房不在乎菜最後裝在哪個盤子。
- **View 是擺盤**：把做好的菜（資料）漂亮地呈現給客人（產生 HTML）。擺盤的人不去冰箱拿食材。

> 比喻的限制：真實的服務生可以自己決定很多事；MVC 的 Controller 應該保持精簡，商業規則要放到 Model（或 Model 中的 Service），而不是讓 Controller 越長越大。[MS18]

## 正式定義

ASP.NET MVC 5 官方教學的定義：[MS02]

- **Model**：代表應用程式資料的類別，並以驗證邏輯執行該資料的商業規則。
- **View**：應用程式用來動態產生 HTML 回應的範本檔案。
- **Controller**：處理傳入的瀏覽器請求、取得 Model 資料，並指定要回傳給瀏覽器的 View 範本。

MVC 模式的一般說明（取自 ASP.NET Core 文件，但這部分與框架無關）：[MS18]

- MVC 把應用程式分成三組元件，以達成關注點分離；使用者請求會被導向 Controller。
- **依賴方向**：View 與 Controller 都依賴 Model；Model 不依賴 View 或 Controller。這讓 Model 可以獨立於畫面建置與測試。
- View 內的邏輯應該只和呈現有關；Controller 不應承擔太多職責，商業邏輯應從 Controller 移到領域模型（domain model）。

```text
          使用者的瀏覽器
            │  Request          ▲ Response（HTML）
            ▼                   │
      ┌────────────┐     選擇並提供資料  ┌──────────┐
      │ Controller │ ────────────────▶ │   View   │
      └────────────┘                   └──────────┘
            │ 呼叫                           │ 讀取（顯示用）
            ▼                               ▼
      ┌──────────────────────────────────────────┐
      │                 Model                    │
      │  （資料、規則；不知道 View 與 Controller）   │
      └──────────────────────────────────────────┘
```

## 為何需要

W02 的混雜留言板把取得輸入、規則、資料存取、輸出 HTML 混在一個方法。MVC 給每種職責固定的位置：

| W02 反例中的程式 | MVC 中的位置 |
|---|---|
| 讀 `Request.Form` | Controller 的 Action 參數（Model Binding 自動完成，M04） |
| `if (內容空白)` | Model 的驗證規則 |
| `INSERT` / `SELECT` | Model 一側的資料存取（Service、DbContext，M03、D01） |
| 串接 HTML 字串 | View（Razor 範本，M05） |

來源 S04 以留言板為例描述同樣的重構：資料相關操作集中到 Model；畫面放在 View，View 只把資料填入範本；中間由一段程式負責「先向 Model 拿資料，再交給 View 輸出」，這就是 Controller。[S04 §第二幕：痛改前非]

## 範例：Guestbook 演進第 5 步：第一個 Controller

ASP.NET MVC 5 專案可以用 Visual Studio 的「ASP.NET Web 應用程式（.NET Framework）」範本建立，並選擇 MVC。[MS01] 以下沿用 O05 的 `GuestbookService`，資料暫時存在記憶體（D01 會換成 EF6）。這兩段是**演進中的示意片段**：用來說明 MVC 的分工，沒有單獨建立專案編譯；最後完成、已實際建置與測試的版本在本節最後。

```csharp sketch
// 自製範例：Controllers/GuestbooksController.cs（ASP.NET MVC 5）
using System.Web.Mvc;

public class GuestbooksController : Controller
{
    // 教學簡化：用 static 讓記憶體中的資料在請求之間保留。
    // List 不是執行緒安全的，多人同時使用會出問題；D01 會改用資料庫。
    private static readonly GuestbookService Service =
        new GuestbookService(new MemoryGuestbookStore());

    // GET /Guestbooks 或 /Guestbooks/Index
    public ActionResult Index()
    {
        var entries = Service.ListNewestFirst();  // 向 Model 一側要資料
        return View(entries);                      // 選擇 View，並把資料交給它
    }
}
```

```cshtml sketch
@* 自製範例：Views/Guestbooks/Index.cshtml
   實際專案要寫完整命名空間，例如 @model IList<GuestbookApp.Models.Guestbooks>（GuestbookApp 為假設的專案名稱） *@
@model IList<Guestbooks>

<h2>留言板</h2>
@foreach (var e in Model)
{
    <p>@e.Name：@e.Content</p>   @* @ 輸出會自動做 HTML 編碼（M05） *@
}
```

對照：examples/mvc5 的最終版本把資料改存在資料庫（EF6），Controller 透過 `GuestbookService` 取得列表專用的 ViewModel（M03），但 `Index` 的結構完全相同：向 Model 一側要資料，再選擇 View。

```csharp src=examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Index
// GET /Guestbooks 或 /：列出主留言與回覆
public ActionResult Index()
{
    var model = _service.ListForUser(SimulatedCurrentUser.UserId);
    return View(model);                       // 找 Views/Guestbooks/Index.cshtml
}
```

## 逐步解說

使用者在瀏覽器輸入 `/Guestbooks`：

1. **框架**：Routing 依網址找到 `GuestbooksController` 的 `Index` 方法（M02 詳述），並建立 Controller 物件。**開發者沒有寫 `new GuestbooksController()`**，這一步由框架完成：MVC 5.2.9 的 `DefaultControllerActivator` 在沒有設定 DependencyResolver 時，以 `Activator.CreateInstance` 呼叫無參數建構式。[MS50] 以預設 Controller Factory 實際執行：Controller 只有帶參數建構式時，建立失敗並丟出 InvalidOperationException（訊息要求 Controller 要有 public 無參數建構式，UT-CF-01）。
2. **開發者的程式**：`Index` 呼叫 `Service.ListNewestFirst()`，取得 `IList<Guestbooks>`。
3. **開發者的程式**：`return View(entries);` 建立一個「要呈現 View」的結果物件，並把清單當作 Model 交給它。此時還**沒有**產生任何 HTML。
4. **框架**：依慣例找到 `Views/Guestbooks/Index.cshtml`，執行 Razor 範本，把 `@model` 宣告的型別對應到傳入的清單。[MS03]
5. **View**：逐筆輸出留言；`@e.Content` 會先編碼再輸出，所以內容中的 `<script>` 只會以文字顯示。
6. **框架**：把產生的 HTML 放進 Response 送回瀏覽器。

依賴方向檢查：Controller 知道 `GuestbookService`、知道要呈現 `Index` View；View 只知道 `IList<Guestbooks>`；`Guestbooks` 與 `GuestbookService` 完全不知道 Controller 或 View 存在，符合「Model 不依賴 View 與 Controller」。[MS18]

## 常見誤解

1. **「Model 就是資料庫。」** 不是。官方定義的 Model 是「代表資料、並執行商業規則的類別」[MS02]，可以完全不碰資料庫（本單元的資料在記憶體中）。資料庫存取只是 Model 一側可能包含的一部分。M03 會區分 Model、Entity、ViewModel、Service。
2. **「MVC 就是三層式架構。」** 不是。三層式架構（UI / BLL / DAL）是整個應用程式的分層方式；MVC 是 UI 層內的職責分工。在三層式架構中，MVC 通常位於最上面的 UI 層。[MS22 §Traditional "N-Layer" architecture applications] 詳見 [C01](../comparisons/C01-architecture-comparison.md)。
3. **「OOP 與 MVC 是同一件事，或 MVC 必須用 OOP。」** 兩者層次不同：OOP 是組織程式的語言範式（類別、物件、封裝……），MVC 是呈現層的職責分工模式。MVC 不要求一定使用 OOP（來源 S04 的範例就是 PHP 腳本，也能切成 MVC）。[S04] 它們的關聯在於：ASP.NET MVC 5 以 C# 寫成，Controller、Model、ViewModel 都是類別；O05 學到的「職責拆分、依賴介面」是把 MVC 寫好的基礎。
4. **「Controller 負責所有邏輯。」** Controller 應該精簡，負責協調：接收輸入、呼叫 Model、選擇 View。把規則塞進 Controller，就會變成「換了檔案的混雜程式碼」。[MS18]
5. **「View 可以直接查資料庫，比較方便。」** View 不應執行商業邏輯或直接存取資料庫。[MS03]（M05 會回答「View 能不能直接操作資料庫」。）

## 練習與解析

**練習 1**：以下程式碼各應放在 Model、View 或 Controller？(a) 判斷留言是否超過 500 字 (b) 決定新增成功後要回到列表頁 (c) 把日期顯示成「2026 年 12 月 6 日」 (d) 從資料庫讀出所有留言

> **解析**：(a) Model（規則）。(b) Controller（流程控制）。(c) View（呈現格式）。(d) Model 一側的資料存取（Service 或 DbContext），由 Controller 呼叫。

**練習 2**：如果 `Guestbooks` 類別裡有一個方法 `RenderHtml()` 回傳 `<p>...</p>`，違反了哪一條原則？

> **解析**：Model 不應該知道呈現方式；HTML 屬於 View。這樣做會讓 Model 依賴畫面，改版面時必須修改 Model。

**練習 3**：在範例中，哪一行是開發者寫的、哪一步是框架做的？

> **解析**：開發者寫了 Controller 類別、`Index` 方法、`Service` 的呼叫、`return View(entries)` 與 `.cshtml` 範本。框架負責：依網址找到 Controller 與 Action、建立 Controller 物件、尋找 View 檔案、執行 Razor、送出 Response。

## 重點整理

- Model：資料與規則；View：產生 HTML；Controller：處理請求、呼叫 Model、選擇 View。[MS02]
- 依賴方向：View 與 Controller 依賴 Model，Model 不依賴兩者。[MS18]
- MVC 是職責分工的設計模式，不等於資料庫、三層式架構或 OOP。
- 框架負責路由、建立 Controller、尋找與執行 View；開發者負責 Action 內容與範本。
- Guestbook 第 5 步：`GuestbooksController.Index` 呼叫 `GuestbookService` 並回傳 View。

## 延伸與來源

- [MS02] MVC 5 官方教學中 Model / View / Controller 的定義。
- [MS03] View 的職責限制。
- [MS18] MVC 模式的依賴方向與各元件職責（ASP.NET Core 文件；本頁只取與框架無關的概念，不使用其 API）。
- [MS01] 建立 MVC 5 專案的起點（以 VS2017 撰寫；本專案驗證環境為 VS2022）。
- [S04 §第二幕：痛改前非] 留言板重構成 MVC 的故事。
- [MS50] ASP.NET MVC 5.2.9 原始碼：Controller 的建立方式。
- 驗證：最終版 Index 在 examples/mvc5 實際執行，`GET /` 回應 200 並顯示種子資料與回覆（HT-01）；Phase 3 的流程紀錄（reports/evidence/mvc5-flow-get-edit.log）可看到框架選擇 Action、Model Binding、EF6 查詢、執行 ViewResult 的順序。
- [MS22] 分層架構中 UI 層的位置。
- 指定來源 S03（MVC 教學影片）目前 blocked，沒有引用其內容。

## 相關知識頁面

- [關注點分離](../web/K-separation-of-concerns.md)
- [Model、Entity、ViewModel、Service 的差異](K-model-entity-viewmodel.md)
- [MVC 與三層式架構](../comparisons/K-mvc-vs-three-tier.md)
- 下一單元：[M02 請求生命週期](M02-request-lifecycle.md)
- [C01 架構比較](../comparisons/C01-architecture-comparison.md)
