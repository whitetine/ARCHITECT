---
id: K-razor
kind: concept
title: Razor 語法
summary: Razor 是在 HTML 中以 @ 嵌入 C# 的伺服端範本語法；它在伺服器執行，瀏覽器只收到產生的 HTML。
tags: [mvc, view, razor, html]
prerequisites: [K-http-request-response]
related: [M05, M01, K-partialview-ajax]
sources: [MS03, MS05, MS18, MS30, MS50, SELF]
version_scope: ASP.NET MVC 5.2 的 Razor 檢視引擎
status: published
updated: 2026-12-08
---

## 白話解釋

Razor 是「HTML 為主、偶爾插入 C#」的寫法。看到 `@` 就是 C#，其他就是要送給瀏覽器的 HTML。

## 正式定義

- `.cshtml` 檔以 `@` 嵌入 C#；由 Razor 檢視引擎在伺服器上產生 HTML。[MS03]
- Razor 也是 ASP.NET Core MVC 的檢視引擎，但 Core 另有 Tag Helper 等專屬語法。[MS18] 本課程只使用 MVC 5 的寫法（HTML helper），不使用 `asp-for` 等 Tag Helper。

| 寫法 | 意義 | 例子 |
|---|---|---|
| `@運算式` | 輸出值，預設 HTML 編碼 [MS50]（HT-26 實測） | `@Model.Name` |
| `@{ ... }` | C# 程式碼區塊，不輸出 | `@{ ViewBag.Title = "留言"; }` [MS03] |
| `@if`、`@foreach` | 控制流程，區塊內可寫 HTML | `@foreach (var e in Model) { <p>@e.Name</p> }` |
| `@model 型別` | 宣告強型別 Model [MS05] | `@model GuestbookFormViewModel` |
| `@Html.XxxFor(m => m.屬性)` | HTML helper [MS05] | `@Html.EditorFor(m => m.Content)` |
| `@Html.Raw(值)` | 輸出**不經編碼**的標記 [MS30]，只用於完全可信的內容 | （範例中不使用） |
| `@* ... *@` | Razor 註解，不會出現在 HTML 中 | `@* 說明 *@` |

```cshtml sketch
@* 自製範例（示意；完整的列表頁見 M05，與 examples/mvc5 同步） *@
@model List<GuestbookListItemViewModel>
<ul>
@foreach (var e in Model)
{
    <li>@e.Name：@e.Preview</li>
}
</ul>
```

## 常見誤解

1. **Razor 在瀏覽器執行**：在伺服器執行；檢視原始碼看不到任何 `@`。
2. **Razor = Tag Helper**：Tag Helper（`asp-for` 等）是 ASP.NET Core 的功能，MVC 5 不支援。[MS18]
3. **`@{ }` 裡什麼都可以寫**：語法上可以，但 View 不應放商業邏輯或資料存取。[MS03]
4. **Razor 會自動擋掉 XSS，什麼都不用管**：`@` 輸出會編碼 [MS50]，但 `Html.Raw` 不會 [MS30]；把資料放進 `<script>` 內容或事件屬性等情境，HTML 編碼也不一定足夠。保持「只用 `@` 輸出使用者內容」最單純。

## 延伸與來源

- [MS03] Razor View 與 Layout。
- [MS05] `@model` 與 HTML helper。
- [MS18] Razor 與 Tag Helper（ASP.NET Core，僅供區分）。
- [MS30] `Html.Raw`；[MS50] Razor / Web Pages 3.2.9 原始碼：`@` 輸出經 `HttpUtility.HtmlEncode`。行為證據：HT-26。
- Razor 完整語法參考 MS14 屬於 ASP.NET Web Pages 文件（版本不符，未 ingest）。

## 相關知識頁面

- [M05 View 深入](M05-view-deep-dive.md)
- [M01 MVC 概念](M01-mvc-concept.md)
- [PartialView 與 AJAX](K-partialview-ajax.md)
