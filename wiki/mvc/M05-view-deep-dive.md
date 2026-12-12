---
id: M05
kind: lesson
title: View 深入
summary: Razor 語法、@model 強型別 View、ViewBag 與 ViewData、Layout 與 _ViewStart、HTML Helper、Partial View，以及「View 能不能直接操作資料庫」。
tags: [mvc, view, razor, layout, partial-view, viewbag, html-helper, guestbook]
prerequisites: [M04]
related: [K-razor, K-partialview-ajax, K-csrf-antiforgery, K-modelstate-validation, M06]
sources: [MS03, MS05, MS02, MS06, MS20, MS30, MS50, SELF]
version_scope: ASP.NET MVC 5.2（Razor 檢視引擎）/ C# 7.3
status: published
updated: 2026-12-08
code_verified: true
---

## 學習目標

1. 讀懂 Razor 中 `@` 的用法，並區分 HTML 與 C# 程式碼。
2. 用 `@model` 宣告強型別 View，說明它和 ViewBag 的差別與取捨。
3. 說明 Layout、`_ViewStart.cshtml`、`@RenderBody()`、`@RenderSection()` 如何組成共用版面。
4. 使用 `Html.LabelFor`、`TextBoxFor`、`ValidationMessageFor` 等 helper 建立表單，並說出它們產生的 `name` 為什麼重要。
5. 用 Partial View 拆出可重複使用的片段。
6. 回答常見疑問：**View 能否直接操作資料庫？**

## 先修知識

- [M04 Controller 深入](M04-controller-deep-dive.md)：表單的 GET / POST 流程、ModelState。
- [M03 Model 深入](M03-model-deep-dive.md)：ViewModel。
- 基本 HTML 與 lambda 語法（`m => m.Name`，O05 介紹過 `e => e.CreatedAt`）。

## 白話解釋

View 是「填空模板」：大部分是固定的 HTML，中間挖幾個洞，用 `@` 把資料填進去。

- **Layout** 是所有頁面共用的外框（頁首、導覽列、頁尾），各頁只負責中間那塊。
- **Partial View** 是可以重複使用的小模板，例如「一則留言的卡片」，列表頁和詳細頁都能用。
- **`@model`** 是這個模板宣告「我需要什麼形狀的資料」，填錯形狀時編譯器（與 IntelliSense）會提醒你。
- **ViewBag** 是一個「什麼都能放」的袋子，方便但沒有型別檢查。

## 正式定義

- **Razor View**：副檔名 `.cshtml` 的範本，以 `@` 在 HTML 中嵌入 C#。`return View()` 預設尋找 `Views/{Controller}/{Action}.cshtml`。[MS03]
- **`@model`**：宣告 View 預期的 Model 型別，例如 `@model MvcMovie.Models.Movie` 表示這個 View 預期接收 `Movie`。[MS05]
- **ViewBag**：一個 dynamic 物件，可以放入任何資料，Controller 放入、View 讀出。[MS03] 官方教學指出，之後會改用 view model 傳資料，view model 的做法通常比 ViewBag 更好。[MS03 §Passing Data from the Controller to the View]
- **ViewData**：以字串為鍵的字典（`ViewDataDictionary`）。ViewBag 是包在 ViewData 外面的 dynamic 物件，兩者存取同一份資料，只是寫法不同（`ViewData["Title"]` 與 `ViewBag.Title`）。[MS50] 測試 UT-VD-01 證實：在 Controller 以 `ViewBag.Title` 寫入，可以從 `ViewData["Title"]` 讀出，反之亦然。
- **Layout**：`Views/Shared/_Layout.cshtml` 定義網站共用外框；`@RenderBody()` 是各頁內容顯示的位置；`Views/_ViewStart.cshtml` 設定所有 View 預設使用的 Layout。[MS03 §Changing Views and Layout Pages] 範本中的 `@RenderSection("scripts", required: false)` 讓各頁選擇性地提供腳本區段。[MS03]
- **HTML Helper**：`Html.LabelFor` 顯示欄位名稱，`Html.EditorFor` / `Html.TextBoxFor` / `Html.TextAreaFor` 產生輸入欄位，`Html.ValidationMessageFor` 顯示該欄位的驗證錯誤，`Html.ValidationSummary` 顯示錯誤摘要，`Html.ActionLink` 產生連到某個 Action 的連結。[MS05] 這些 helper 產生的 `name` 與 Model 屬性名稱相同，Model Binding 依此對應。[MS05]
- **Partial View**：只產生 HTML 片段、不套用 Layout 的 View。Controller 可以用 `PartialView()` 回傳 `PartialViewResult` [MS20]；View 之間也可以用 `@Html.Partial("名稱", model)` 嵌入。examples/mvc5 的列表頁以 `Html.Partial` 嵌入每則留言的卡片，實際執行正常（HT-01）；`Html.Partial` 尚無已核對的官方 API 頁，以實測為依據。
- **輸出編碼**：Razor 的 `@運算式` 輸出時呼叫 `HttpUtility.HtmlEncode`，所以留言中的 `<`、`&`、`"` 會被編碼成 `&lt;`、`&amp;`、`&quot;`，顯示成文字而不是被當成標籤。[MS50] `@Html.Raw(...)` 傳回不經 HTML 編碼的標記 [MS30]，除非內容完全可信，否則不要使用。官方教學在不使用 View 的範例中，也示範以 `HttpUtility.HtmlEncode` 防止惡意輸入。[MS02] 實測：內容 `1 < 2 & "3" > 0` 在列表頁的原始碼是 `1 &lt; 2 &amp; &quot;3&quot; &gt; 0`（HT-26）。
- **請求驗證**（ASP.NET 的另一道防線，不屬於 Razor）：含 `<script>` 這類「像 HTML 標籤」的表單值，在 Model Binding 讀取時就被 ASP.NET 拒絕（HttpRequestValidationException），根本不會存進資料庫（HT-09，見 [M04](M04-controller-deep-dive.md) 與 [W02](../web/W02-why-architecture.md)）。請求驗證只擋特定樣式，不能取代輸出編碼。

## 為何需要

W02 的反例用字串串接 HTML，有兩個問題：版面與程式糾纏、忘記編碼造成 XSS。Razor View 把呈現獨立出來：

- 設計者只要懂 HTML 加少量 `@`，就能修改版面。
- 共用版面只寫一次（Layout），不必每頁複製頁首頁尾。
- 強型別 `@model` 讓欄位名稱打錯時能及早發現。
- 預設輸出編碼降低 XSS 風險。

同時，View 也有明確的界線：它不應執行商業邏輯，也不應直接與資料庫互動，只處理 Controller 提供的資料。[MS03]

## 範例：Guestbook 演進第 7 步：Razor View

以下程式碼與 examples/mvc5 同步（Razor 由 MvcBuildViews 在建置時編譯，並在 IIS Express 實際執行）。`_ViewStart.cshtml` 只有一行：`Layout = "~/Views/Shared/_Layout.cshtml";`。

```cshtml src=examples/mvc5/Guestbook.Mvc5/Views/Shared/_Layout.cshtml#View-Layout
<!DOCTYPE html>
<html lang="zh-Hant">
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>@ViewBag.Title - Guestbook（MVC 5 教學範例）</title>
    <link rel="stylesheet" href="@Url.Content("~/Content/site.css")" />
</head>
<body>
    <header>
        <a href="@Url.Action("Index", "Guestbooks")">Guestbook</a>
        <p class="simulated-user">
            目前使用者（模擬）：demo-user-1。這只是教學用的固定值，不是正式的身分驗證；
            正式環境應使用 ASP.NET Identity / OWIN。
        </p>
    </header>
    <main>
        @RenderBody()
    </main>
    <script src="@Url.Content("~/Scripts/guestbook.js")"></script>
</body>
</html>
```

```cshtml src=examples/mvc5/Guestbook.Mvc5/Views/Guestbooks/Index.cshtml#View-Index
@model List<GuestbookListItemViewModel>
@{
    ViewBag.Title = "留言板";
}
<h1>留言板</h1>
<p>@Html.ActionLink("新增留言", "Create")</p>

@if (Model.Count == 0)
{
    <p>目前沒有留言。</p>
}
@foreach (var item in Model)
{
    @Html.Partial("_GuestbookItem", item)
}
```

```cshtml src=examples/mvc5/Guestbook.Mvc5/Views/Guestbooks/_GuestbookItem.cshtml#View-GuestbookItem
@model GuestbookListItemViewModel
<article class="entry" id="entry-@Model.Id">
    <h2>@Model.Name</h2>
    @* @ 輸出的內容會先經過 HTML 編碼：留言中的 <script> 會變成 &lt;script&gt;，不會被瀏覽器執行 *@
    <p>@Model.Preview</p>
    <p class="meta">@Model.CreatedAtText</p>
    @if (Model.CanEdit)
    {
        <p>
            @Html.ActionLink("編輯", "Edit", new { id = Model.Id })
            @Html.ActionLink("刪除", "Delete", new { id = Model.Id })
        </p>
    }
    <section class="replies">
        <h3>回覆</h3>
        <div id="replies-@Model.Id">
            @Html.Partial("_ReplyList", Model.Replies)
        </div>
        <button type="button" class="load-replies" data-url="@Url.Action("Replies", new { id = Model.Id })"
                data-target="replies-@Model.Id">重新載入回覆（AJAX）</button>
        @Html.Partial("_ReplyForm", new GuestbookFormViewModel(), new ViewDataDictionary { { "ParentId", Model.Id } })
    </section>
</article>
```

```cshtml src=examples/mvc5/Guestbook.Mvc5/Views/Guestbooks/Create.cshtml#View-Create
@model GuestbookFormViewModel
@{
    ViewBag.Title = "新增留言";
}
<h1>新增留言</h1>
@using (Html.BeginForm())
{
    @Html.AntiForgeryToken()
    @Html.ValidationSummary(true)
    <div>
        @Html.LabelFor(m => m.Name)
        @Html.TextBoxFor(m => m.Name)
        @Html.ValidationMessageFor(m => m.Name)
    </div>
    <div>
        @Html.LabelFor(m => m.Content)
        @Html.TextAreaFor(m => m.Content)
        @Html.ValidationMessageFor(m => m.Content)
    </div>
    <button type="submit">送出</button>
}
<p>@Html.ActionLink("回列表", "Index")</p>
```

`@model List<GuestbookListItemViewModel>` 沒有寫命名空間，是因為 examples/mvc5 在 `Views/Web.config` 的 `<namespaces>` 加入了 `Guestbook.Mvc5.ViewModels`（以及 `Guestbook.Mvc5.Models`）；沒有這個設定時，要寫完整名稱 `@model List<Guestbook.Mvc5.ViewModels.GuestbookListItemViewModel>`。

編輯頁 `Edit.cshtml` 和 `Create.cshtml` 幾乎相同（標題與按鈕文字不同），見 [M04](M04-controller-deep-dive.md)。

## 逐步解說

**列表頁**（`GuestbooksController.Index` 回傳 `View(list)` 之後）：

1. 框架找到 `Views/Guestbooks/Index.cshtml`。[MS03]
2. `_ViewStart.cshtml` 先執行，指定 Layout 為 `_Layout.cshtml`。[MS03]
3. 執行 `Index.cshtml`：`@{ ViewBag.Title = "留言板"; }` 是一段 C# 程式碼區塊，設定標題給 Layout 的 `<title>` 使用。
4. `@if`、`@foreach` 是 C#；`<p>目前沒有留言。</p>` 是 HTML。Razor 依 `@` 與標籤自動切換兩種模式。
5. `@Html.Partial("_GuestbookItem", item)` 對每一則留言執行 Partial View，把 `item` 當作它的 Model。
6. Partial View 中的 `@Model.Preview` 編碼後輸出；`CanEdit` 為 true 才產生「編輯」「刪除」連結。`Html.ActionLink("編輯", "Edit", new { id = Model.Id })` 產生 `/Guestbooks/Edit/5` 這樣的連結。[MS05] 卡片中又以 `Html.Partial` 嵌入回覆清單 `_ReplyList` 與回覆表單 `_ReplyForm`（M06）；`new ViewDataDictionary { { "ParentId", Model.Id } }` 把父留言 id 以 ViewData 傳給回覆表單。
7. `Index.cshtml` 的結果放到 Layout 的 `@RenderBody()` 位置，組成完整頁面。Layout 讀取 `ViewBag.Title`，所以瀏覽器分頁標題是「留言板 - Guestbook（MVC 5 教學範例）」。

**表單頁**（`Create.cshtml`）：

1. `Html.BeginForm()` 產生 `<form action="/Guestbooks/Create" method="post">`（指向目前的 Action）。[MS05]
2. `Html.AntiForgeryToken()` 產生隱藏欄位 `__RequestVerificationToken`（[CSRF](K-csrf-antiforgery.md)）。
3. `Html.LabelFor(m => m.Name)` 依 `[Display(Name = "名稱")]` 產生 `<label for="Name">名稱</label>`。
4. `Html.TextBoxFor(m => m.Name)` 產生 `<input id="Name" name="Name" type="text" ...>`，`TextAreaFor` 產生 `<textarea name="Content" ...>`；若是 POST 失敗後重新顯示，會填入使用者剛才的輸入。這個 `name` 正是 M04 中 Model Binding 對應 `GuestbookFormViewModel.Name` 的依據。[MS05]
5. `ValidationMessageFor` 在 ModelState 有錯誤時顯示訊息（例如「請輸入名稱」）。[MS05]
6. 實際產生的 HTML 已由 HTTP 測試核對（HT-28）：Layout 標題、`form` 的 action 與 method、label、input / textarea 的 `name`、`__RequestVerificationToken` 隱藏欄位都如上所述。

**與官方範本的差異**：Visual Studio 的 MVC 5 範本在表單頁加上 `@section Scripts { @Scripts.Render("~/bundles/jqueryval") }`，由 jQuery Validation 做用戶端驗證，Layout 以 `@RenderSection("scripts", required: false)` 放置這一段。[MS03] [MS06] examples/mvc5 為了讓伺服端驗證清楚可見，**刻意不使用** jQuery 與用戶端驗證（`ClientValidationEnabled=false`），所以 Layout 沒有 `RenderSection`，產生的欄位也沒有 `data-val` 屬性（HT-28）。

### 常見疑問：View 能否直接操作資料庫？

技術上，Razor 可以執行任意 C# 程式碼，所以在 View 裡 `new GuestbookContext()` 查資料是**寫得出來**的；但**不應該**這樣做。官方教學明確指出，View 不應執行商業邏輯或直接與資料庫互動，只處理 Controller 提供的資料。[MS03] 這麼做會讓呈現與資料存取糾纏（回到 W02 的問題）、無法在 Controller 統一做授權與錯誤處理，也讓 View 無法單獨測試或替換。

## 常見誤解

1. **「`.cshtml` 在瀏覽器執行。」** Razor 在伺服器執行，瀏覽器收到的只有產生後的 HTML。
2. **「ViewBag 比較方便，全部用 ViewBag 就好。」** ViewBag 是 dynamic，打錯屬性名稱不會在編譯時發現；傳遞主要資料應使用強型別 Model / ViewModel。[MS03]
3. **「Partial View 會自己發送 AJAX。」** 不會。Partial View 只是產生 HTML 片段的範本；AJAX 必須由瀏覽器端 JavaScript 發起（M06、[PartialView 與 AJAX](K-partialview-ajax.md)）。
4. **「用 `@Html.Raw` 顯示留言比較漂亮。」** 會讓使用者輸入的 HTML 與腳本原樣輸出，造成 XSS。
5. **「欄位的 `id` 決定 Model Binding。」** 決定的是 `name`；helper 會同時產生 `id` 與 `name`，但繫結看 `name`。

## 練習與解析

**練習 1**：在 `Index.cshtml` 把 `@Html.Partial("_GuestbookItem", item)` 改成直接寫 `<h2>@item.Name</h2>...`，有什麼缺點？

> **解析**：功能相同，但詳細頁、搜尋結果頁若也要顯示同樣的卡片，就得複製同一段 HTML，修改時容易遺漏。Partial View 讓這段呈現只寫一次。

**練習 2**：留言內容是 `a < b & "c"`，`@Model.Preview` 在瀏覽器上顯示什麼？HTML 原始碼是什麼？如果內容是 `<b>hi</b>` 呢？

> **解析**：畫面原樣顯示 `a < b & "c"`；原始碼是 `a &lt; b &amp; &quot;c&quot;`，這是 Razor 預設 HTML 編碼的效果（HT-26 以類似內容實測）。若內容是 `<b>hi</b>`，在預設設定下根本存不進去：ASP.NET 請求驗證在繫結時就以 HttpRequestValidationException 拒絕（HT-09）；就算關閉請求驗證存進去了，Razor 仍會輸出 `&lt;b&gt;hi&lt;/b&gt;`，畫面顯示文字而不是粗體。

**練習 3**：把 Create 表單的 `@Html.TextBoxFor(m => m.Name)` 改成手寫 `<input name="UserName">`，送出後會怎樣？

> **解析**：表單送出 `UserName=...`，`GuestbookFormViewModel` 沒有 `UserName` 屬性，`Name` 繫結不到值而為 null，`[Required]` 驗證失敗，表單重新顯示並出現「請輸入名稱」。（同樣的結果可由 UT-MB-02 推得：缺少 `Name` 時 ModelState 含「請輸入名稱」。）

**練習 4**：列表頁需要顯示「共 N 則留言」。應該在 View 裡寫 `@Model.Count`，還是在 View 裡查資料庫？

> **解析**：用 `@Model.Count`（或在 ViewModel 加一個 `TotalCount` 屬性）。資料由 Controller / Service 準備好再交給 View，View 不查資料庫。[MS03]

## 重點整理

- Razor 以 `@` 在 HTML 中嵌入 C#，在伺服器執行；`return View()` 依慣例尋找 `Views/{Controller}/{Action}.cshtml`。[MS03]
- `@model` 宣告強型別；ViewBag 是 dynamic，傳主要資料優先用 ViewModel。[MS03] [MS05]
- Layout + `_ViewStart` + `@RenderBody()` 組成共用版面。[MS03]
- HTML helper 產生的 `name` 對應 Model 屬性，是 Model Binding 的基礎。[MS05]
- `@` 輸出預設 HTML 編碼 [MS50]；`Html.Raw` 不編碼 [MS30]。ViewBag 與 ViewData 是同一份資料。[MS50]
- Partial View 是可重用的片段；它本身不會發 AJAX。
- View 技術上可以執行任何 C#，但不應存取資料庫或執行商業邏輯。[MS03]
- Guestbook 第 7 步：Layout、強型別列表、Partial View 卡片、含驗證訊息與 CSRF token 的表單。

## 延伸與來源

- [MS03] Razor View、Layout、`_ViewStart`、ViewBag、View 的職責限制。
- [MS05] `@model`、HTML helper、`BeginForm`、`ActionLink`。
- [MS06] 用戶端驗證腳本。
- [MS20] `PartialView()` 回傳 `PartialViewResult`。
- [MS02] 以 `HttpUtility.HtmlEncode` 防止惡意輸入。
- [MS30] `Html.Raw` 不經編碼。[MS50] Razor / Web Pages 3.2.9 原始碼：`@` 輸出經 `HttpUtility.HtmlEncode`；`HtmlHelper.ViewBag` 以 ViewData 為底。
- 本頁程式碼與 examples/mvc5 同步；行為證據：HT-01、HT-09、HT-26、HT-28、UT-VD-01（reports/evidence/mvc5-latest.log）。
- 限制：`Html.Partial` 只有實測、沒有已核對的官方 API 頁；MS14 為 Web Pages 文件，版本不符未 ingest。Controller 的 ViewBag 實作（`ControllerBase`）不在 MS50 節錄範圍內，以 UT-VD-01 實測為依據。

## 相關知識頁面

- [Razor 語法](K-razor.md)
- [PartialView 與 AJAX](K-partialview-ajax.md)
- [CSRF 與 AntiForgeryToken](K-csrf-antiforgery.md)
- [ModelState 與驗證](K-modelstate-validation.md)
- 下一單元：[M06 非同步更新](M06-async-update.md)
