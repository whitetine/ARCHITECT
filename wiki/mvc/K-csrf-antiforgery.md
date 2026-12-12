---
id: K-csrf-antiforgery
kind: concept
title: CSRF 與 AntiForgeryToken
summary: CSRF 利用瀏覽器自動附上 cookie 的特性偽造請求；MVC 5 以 @Html.AntiForgeryToken() 與 [ValidateAntiForgeryToken] 比對兩個 token 來防禦。
tags: [mvc, security, csrf, antiforgery]
prerequisites: [K-http-request-response]
related: [M04, M05, P01]
sources: [MS07, MS05, MS50, SELF]
version_scope: ASP.NET MVC 5
status: published
updated: 2026-12-08
code_verified: true
---

## 白話解釋

你登入了留言板（瀏覽器存著登入 cookie），接著逛到一個惡意網站。那個網站藏了一個表單，自動送出「刪除第 5 則留言」到留言板。瀏覽器會**自動附上**留言板的 cookie，留言板以為是你本人操作。這就是跨站請求偽造（CSRF）。

防禦方法：留言板在自己的表單裡藏一個隨機的「暗號」，同時在 cookie 放另一半；送出時兩者要對得上。惡意網站讀不到你的暗號，偽造的表單就對不上。

## 正式定義

- CSRF（XSRF）：惡意網站利用「瀏覽器會自動對目標網站附上驗證 cookie」的特性，影響使用者與信任網站之間的互動；受害者往往不需要任何操作。[MS07]
- 只用 HTTPS 或檢查 Referer header 都不足以防禦。[MS07 §Ineffective mitigations]
- ASP.NET 使用 synchronizer token pattern 的變形：每次 POST 送出兩個 token，一個在 cookie、一個在表單欄位；兩者通過比對才放行。[MS07 §Web Stack Runtime XSRF mitigations]
- 產生：View 中呼叫 `@Html.AntiForgeryToken()`，輸出隱藏欄位 `__RequestVerificationToken`。[MS07 §Generating the tokens] [MS05]
- 驗證：在 Action 或 Controller 加上 `[ValidateAntiForgeryToken]`；失敗時丟出 `HttpAntiForgeryException`。[MS07 §Validating the tokens]

Guestbook 的刪除確認頁與 POST Delete（與 examples/mvc5 同步）：

```cshtml src=examples/mvc5/Guestbook.Mvc5/Views/Guestbooks/Delete.cshtml#View-Delete
@model Guestbook.Mvc5.Models.Guestbooks
@{
    ViewBag.Title = "刪除留言";
}
<h1>刪除留言</h1>
<p>確定要刪除「@Model.Name」的留言嗎？若是主留言，它的回覆也會一起刪除。</p>
<blockquote>@Model.Content</blockquote>
@using (Html.BeginForm())
{
    @Html.AntiForgeryToken()
    <button type="submit">確定刪除</button>
    @Html.ActionLink("取消", "Index")
}
```

```csharp src=examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Delete
// GET /Guestbooks/Delete/5：顯示確認頁，不刪除任何資料
public ActionResult Delete(int? id)
{
    if (id == null)
    {
        return new HttpStatusCodeResult(HttpStatusCode.BadRequest);
    }
    Guestbooks entry = _service.Find(id.Value);
    if (entry == null)
    {
        return HttpNotFound();
    }
    if (!_service.CanModify(entry, SimulatedCurrentUser.UserId))
    {
        return new HttpStatusCodeResult(HttpStatusCode.Forbidden);   // 授權失敗（模擬）
    }
    return View(entry);
}

// POST /Guestbooks/Delete/5：真正刪除
[HttpPost]
[ValidateAntiForgeryToken]
public ActionResult Delete(int id)
{
    Guestbooks entry = _service.Find(id);
    if (entry == null)
    {
        return HttpNotFound();
    }
    if (!_service.CanModify(entry, SimulatedCurrentUser.UserId))   // POST 也要再檢查一次
    {
        return new HttpStatusCodeResult(HttpStatusCode.Forbidden);
    }
    _service.Delete(entry);
    return RedirectToAction("Index");                               // PRG
}
```

**實測**（HTTP 測試直接送請求，不經過瀏覽器）：

- 沒有 token 的 POST Create、POST Delete、POST Reply 都被拒絕，回應 500，資料沒有改變（HT-06、HT-19、HT-22）。500 是因為 `HttpAntiForgeryException` 沒有被處理；官方文件只說會丟出例外 [MS07]，沒有規定狀態碼。
- `[ValidateAntiForgeryToken]` 是授權篩選器，在 Model Binding 與 Action **之前**執行 [MS50]，所以 token 不符時 Action 根本不會執行。
- AJAX 的 POST 一樣要帶 token：M06 的 JavaScript 以 `FormData` 送出表單中的隱藏欄位（HT-16 以相同欄位實測成功）。

## 常見誤解

1. **用 POST 就不會被 CSRF**：惡意網站可以送出 POST 表單。[MS07]
2. **有 token 就不怕 XSS**：官方文件指出，成功的 XSS 攻擊也會破壞 ASP.NET 對 CSRF 的防禦，網站仍須確保沒有 XSS 漏洞。[MS07 §Design decisions and security considerations] 輸出編碼（M05）仍然必要。
3. **token 防 clickjacking**：不防；clickjacking 需要另外送出 X-Frame-Options 等標頭。[MS07]
4. **只在 View 加 `AntiForgeryToken()` 就夠了**：沒有在 Action 加 `[ValidateAntiForgeryToken]`，伺服器根本不會檢查。

## 延伸與來源

- [MS07] XSRF/CSRF Prevention in ASP.NET MVC and Web Pages（本專案只採 MVC 部分，不使用 Web Pages 的 API）。
- [MS05] Edit 表單中的 AntiForgeryToken 與 ValidateAntiForgeryToken。
- [MS50] MVC 5.2.9 原始碼：`ValidateAntiForgeryTokenAttribute` 實作 IAuthorizationFilter，在繫結前執行。

## 相關知識頁面

- [M04 Controller 深入](M04-controller-deep-dive.md)
- [M05 View 深入](M05-view-deep-dive.md)
- [P01 留言板實作](../practice/P01-guestbook.md)
