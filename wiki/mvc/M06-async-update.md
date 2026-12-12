---
id: M06
kind: lesson
title: 非同步更新
summary: AJAX 讓頁面不重新載入就和伺服器交換資料；MVC 5 可以回傳 PartialViewResult（HTML 片段）或 JSON。本單元也釐清傳統 MVC、SPA 與 SSR 的差別。
tags: [mvc, ajax, partial-view, json, spa, ssr, guestbook]
prerequisites: [M05]
related: [K-partialview-ajax, K-csrf-antiforgery, M05, C01]
sources: [S04, MS20, MS24, MS07, MS05, MS31, MS32, MS33, MS50, SELF]
version_scope: ASP.NET MVC 5.2 / 瀏覽器端 JavaScript（fetch API）
status: published
updated: 2026-12-09
code_verified: true
---

## 學習目標

1. 說出 AJAX 解決什麼問題，以及「誰發出請求、誰更新畫面」。
2. 讓 Action 回傳 `PartialViewResult`（HTML 片段），由 JavaScript 放進頁面。
3. 說明在 AJAX POST 中如何保留 CSRF 防護。
4. 比較「回傳 HTML 片段」與「回傳 JSON」的取捨。
5. 回答常見疑問：**PartialView 是否等於 AJAX？** 並區分傳統 MVC、SPA 與 SSR。

## 先修知識

- [M05 View 深入](M05-view-deep-dive.md)：Partial View、`Html.BeginForm`、`AntiForgeryToken`。
- [M04 Controller 深入](M04-controller-deep-dive.md)：POST 流程與 `[ValidateAntiForgeryToken]`。
- 基本 JavaScript：變數、函式、事件（`addEventListener`）。本單元使用瀏覽器內建的 `fetch`，不需要額外函式庫。

## 白話解釋

傳統表單像「寄一封信，對方寄回一整本新雜誌」：每次送出，整個頁面重新載入，畫面會閃一下、捲動位置也會跑掉。

AJAX 像「傳一張小紙條，對方只回你一張小貼紙」：JavaScript 在背景送出請求，伺服器只回傳需要更新的那一小塊（HTML 片段或資料），JavaScript 再把它貼到頁面上。來源 S04 中，小明的使用者抱怨每次留言都要整頁重新載入，小明就是用 Ajax 改善這個體驗。[S04 §第三幕：毛很多的使用者]

> 比喻的限制：紙條仍然是一個完整的 HTTP 請求與回應（W01），只是由 JavaScript 發出、由 JavaScript 處理結果，不是瀏覽器直接換頁。

## 正式定義

- **AJAX**：在 JavaScript 中非同步呼叫伺服器，不需要換頁就能交換資料；頁面由 JavaScript 依回應更新。[S04 §第三幕：毛很多的使用者]
- **`Controller.PartialView(...)`**：建立並回傳 `PartialViewResult`，用來渲染部分檢視；多載可指定 View 名稱與 Model。[MS20]
- **`PartialViewResult`**：把部分檢視送到回應的結果類別，繼承 `ViewResultBase`；由 action invoker 呼叫 `ExecuteResult` 渲染。[MS24]
- **JSON 回應**：MVC 5 的 Controller 也可以用 `Json(...)` 建立 `JsonResult`，把物件序列化成 JSON。[MS31] `Json(data)` 預設為 `JsonRequestBehavior.DenyGet`：以 GET 請求執行時丟出 InvalidOperationException，要允許 GET 必須明確寫 `Json(data, JsonRequestBehavior.AllowGet)`。[MS50] 測試 UT-JS-01 直接執行 `JsonResult` 證實這個預設值與例外（examples/mvc5 本身沒有 JSON 端點）。
- **`Request.IsAjaxRequest()`**：判斷請求是否為 AJAX 請求 [MS32]；實際判斷的是請求中 `X-Requested-With` 是否為 `XMLHttpRequest` [MS50]。瀏覽器的 `fetch` **不會**自動送出這個標頭，所以範例的 JavaScript 自己加上。
- **SPA（單頁應用）**：把原本由後端處理的部分職責（例如狀態管理與路由）搬到前端，頁面由 JavaScript 產生，伺服器主要提供資料。[S04 §第三幕：毛很多的使用者]
- **SSR（Server-Side Rendering）**：在 SPA 的脈絡中，第一次載入時由伺服器輸出完整內容，之後由前端 JavaScript 接手，用來解決 SPA 對 SEO 不友善的問題。[S04 §第四幕：行銷團隊的暴怒]

### 知識衝突 #2：「SSR」指的是什麼？

S04 的 SSR 是指「**SPA 架構下的首次伺服器渲染**」。傳統 ASP.NET MVC 5 本來就是每個請求都由伺服器產生完整 HTML（M02、M05），某種意義上「一直都是伺服器渲染」，但通常不會稱為 SSR。閱讀資料時，要看作者是在 SPA 的脈絡還是傳統伺服器頁面的脈絡下使用這個詞（SELF 整理）。

| | 傳統 MVC 5 | MVC 5 + AJAX 片段 | SPA | SPA + SSR |
|---|---|---|---|---|
| 誰產生 HTML | 伺服器（每頁） | 伺服器（整頁 + 片段） | 瀏覽器 JavaScript | 首次伺服器，之後瀏覽器 |
| 換頁 | 每次都整頁 | 部分不換頁 | 不換頁 | 不換頁 |
| 路由在哪裡 | 伺服器 | 伺服器 | 前端 | 兩邊 |
| 本課程 | 主線 | 本單元 | 只做概念比較 | 只做概念比較 |

## 為何需要

Guestbook 的「回覆」功能：每則留言下方有一個小表單。用傳統表單，送出回覆會整頁重新載入，使用者回到頁首，得重新捲到原本那則留言。用 AJAX，只把新回覆加到那則留言下方即可。

同時要注意：AJAX 只是改變「誰發請求、誰更新畫面」，伺服端的驗證、授權、CSRF 防護一項都不能少。

## 範例：以 AJAX 送出回覆

以下三段與 examples/mvc5 同步。C# 與 Razor 已建置並以 HTTP 測試執行；JavaScript 在 Phase 4 以 Playwright 驅動真實 Chromium 操作測試：送出回覆不換頁、插入片段、移除「尚無回覆。」並清空表單（BT-02）；驗證失敗以含錯誤訊息的表單取代原表單（BT-03）；「重新載入回覆」以 fetch 取得 Partial View 片段並取代容器內容（BT-04）。伺服器端對 AJAX 請求的行為另以帶 `X-Requested-With` 標頭的 HTTP 請求驗證（HT-16、HT-19、HT-20）。瀏覽器測試發現原版本在第一則回覆出現後仍顯示「尚無回覆。」，已修正 `guestbook.js`。

```csharp src=examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Reply
// POST /Guestbooks/Reply/5：新增回覆（由 Scripts/guestbook.js 以 AJAX 送出）
[HttpPost]
[ValidateAntiForgeryToken]
public ActionResult Reply(int id, GuestbookFormViewModel input)
{
    Guestbooks parent = _service.Find(id);
    if (parent == null)
    {
        return HttpNotFound();
    }
    if (parent.ParentId != null)
    {
        // 規則（D10）：只能回覆一層，回覆的回覆由伺服器拒絕
        return new HttpStatusCodeResult(HttpStatusCode.BadRequest, "Only top-level entries can be replied to");
    }
    if (!ModelState.IsValid)
    {
        ViewBag.ParentId = id;                                  // _ReplyForm 用它組出表單網址
        Response.StatusCode = 400;                              // 讓前端知道失敗
        Response.TrySkipIisCustomErrors = true;                 // 避免 IIS 以預設錯誤頁取代片段 [MS33]
        return PartialView("_ReplyForm", input);               // 回傳含錯誤訊息的表單片段
    }
    Guestbooks reply = _service.CreateReply(parent, input, SimulatedCurrentUser.UserId);
    if (Request.IsAjaxRequest())                                // 看 X-Requested-With 標頭 [MS32]
    {
        return PartialView("_ReplyItem", _service.ToReplyItem(reply, SimulatedCurrentUser.UserId));
    }
    return RedirectToAction("Index");                           // 沒有 JavaScript 時的一般表單送出：PRG
}
```

```cshtml src=examples/mvc5/Guestbook.Mvc5/Views/Guestbooks/_ReplyForm.cshtml#View-ReplyForm
@model GuestbookFormViewModel
<form class="reply-form" method="post" action="@Url.Action("Reply", new { id = ViewBag.ParentId })">
    @Html.AntiForgeryToken()
    @Html.LabelFor(m => m.Name)
    @Html.TextBoxFor(m => m.Name)
    @Html.ValidationMessageFor(m => m.Name)
    @Html.LabelFor(m => m.Content)
    @Html.TextAreaFor(m => m.Content)
    @Html.ValidationMessageFor(m => m.Content)
    <button type="submit">回覆</button>
</form>
```

```js src=examples/mvc5/Guestbook.Mvc5/Scripts/guestbook.js#Script-guestbook
// 自製範例：Scripts/guestbook.js（瀏覽器端）。
// 這裡才是「AJAX」：JavaScript 用 fetch 送出請求，再把伺服器回傳的 HTML 片段放進頁面。
// 伺服器端的 PartialView 只負責產生 HTML 片段，它不會自己發出請求。

// 1. 送出回覆表單（POST，AJAX）
document.addEventListener("submit", async function (event) {
  const form = event.target;
  if (!form.classList.contains("reply-form")) return;
  event.preventDefault();                       // 阻止瀏覽器整頁送出

  const response = await fetch(form.action, {
    method: "POST",
    body: new FormData(form),                   // 包含 Name、Content 與 __RequestVerificationToken
    headers: { "X-Requested-With": "XMLHttpRequest" }   // 讓伺服器的 Request.IsAjaxRequest() 為 true
  });
  const html = await response.text();          // 伺服器回傳的是 HTML 片段

  if (response.ok) {
    const replies = form.closest(".replies");
    replies.querySelector(".reply-list").insertAdjacentHTML("beforeend", html); // 把新回覆加到清單最後
    const empty = replies.querySelector(".empty");    // 第一則回覆：移除「尚無回覆。」提示
    if (empty) empty.remove();
    form.reset();
  } else if (response.status === 400 && html.indexOf("reply-form") >= 0) {
    form.outerHTML = html;                      // 用含錯誤訊息的表單取代原表單
  } else {
    alert("回覆失敗（HTTP " + response.status + "）");
  }
});

// 2. 重新載入回覆（GET，AJAX）
document.addEventListener("click", async function (event) {
  const button = event.target;
  if (!button.classList.contains("load-replies")) return;

  const response = await fetch(button.dataset.url, {
    headers: { "X-Requested-With": "XMLHttpRequest" }
  });
  if (response.ok) {
    document.getElementById(button.dataset.target).innerHTML = await response.text();
  }
});
```

## 逐步解說

| # | 發生什麼 | 在哪裡執行 | 由誰撰寫 |
|---|---|---|---|
| 1 | 使用者按「回覆」，觸發 `submit` 事件 | 瀏覽器 | — |
| 2 | `event.preventDefault()` 阻止整頁送出 | 瀏覽器 JS | 開發者 |
| 3 | `new FormData(form)` 收集所有有 `name` 的欄位，**包含** `__RequestVerificationToken` 隱藏欄位 | 瀏覽器 JS | 開發者（使用瀏覽器 API） |
| 4 | `fetch` 送出 POST，瀏覽器自動附上同站 cookie（含 anti-forgery cookie） | 瀏覽器 | — |
| 5 | Routing → `Reply(int id, GuestbookFormViewModel input)`；`[ValidateAntiForgeryToken]` 比對 cookie 與表單 token [MS07] | 伺服器 | 框架 |
| 6 | Model Binding 建立 `input`、驗證 | 伺服器 | 框架 |
| 7 | 檢查父留言存在、是否為一層回覆、ModelState | 伺服器 | 開發者 |
| 8 | 建立回覆、`SaveChanges` | 伺服器 | 開發者（Service + EF6） |
| 9 | `IsAjaxRequest()` 為 true（第 4 步帶了 `X-Requested-With`）→ `PartialView("_ReplyItem", ...)` 回傳 `PartialViewResult`；框架執行它，只產生那一小段 HTML，不套用 Layout [MS20] [MS24]（HT-16：回應中沒有 `<html>`） | 伺服器 | 開發者選擇結果；框架渲染 |
| 10 | `response.text()` 取得 HTML 片段，`insertAdjacentHTML` 插入頁面 | 瀏覽器 JS | 開發者 |

關鍵觀察：**第 3、4、10 步（AJAX 的部分）全部在瀏覽器**；伺服器端的 `Reply` 和一般表單 POST 幾乎一樣，差別只在回傳 `PartialView` 而不是 `RedirectToAction`。同一個 Action 也支援沒有 JavaScript 的一般表單送出：沒有 `X-Requested-With` 時回應 302（PRG，HT-18）。

**驗證失敗時**：Action 把狀態碼設成 400，回傳含錯誤訊息的 `_ReplyForm` 片段，JavaScript 用它取代原表單（HT-19：400 且回應含表單片段）。`TrySkipIisCustomErrors = true` 讓 IIS 在整合式管線下不要用預設錯誤頁取代這個片段；整合式模式的預設值是 false。[MS33] 不同 IIS 設定的效果可能不同，本專案只在 IIS Express 觀察。

**重新載入回覆**（GET `/Guestbooks/Replies/5`）：

```csharp src=examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Replies
// GET /Guestbooks/Replies/5：回傳某則主留言的回覆清單（Partial View）。
// 瀏覽器直接開這個網址也會得到同一段 HTML 片段：PartialView 本身不是 AJAX。
public ActionResult Replies(int id)
{
    Guestbooks parent = _service.Find(id);
    if (parent == null || parent.ParentId != null)
    {
        return HttpNotFound();
    }
    return PartialView("_ReplyList", _service.ListReplies(id, SimulatedCurrentUser.UserId));
}
```

`Replies` 沒有檢查 `IsAjaxRequest()`：不論有沒有 AJAX 標頭，都回傳同一段沒有 Layout 的 HTML（HT-20）。是否為 AJAX 只影響「誰收到這段 HTML、怎麼使用」，不影響伺服器產生什麼。

AJAX 不使用 PRG：PRG 是為了避免「整頁重新整理時重送 POST」（M04）；AJAX 請求不會被瀏覽器的重新整理重送，而且前端需要直接拿到結果片段，所以回傳 `PartialView`。

### 常見疑問：PartialView 是否等於 AJAX？

不等於。兩者是不同層次的東西：

- **Partial View** 是伺服器端的範本，產生 HTML 片段。它可以被 View 嵌入（M05 的 `_GuestbookItem`，完全沒有 AJAX），也可以由 Action 以 `PartialView()` 回傳。[MS20]
- **AJAX** 是瀏覽器端 JavaScript 發出請求的方式。AJAX 可以要 HTML 片段，也可以要 JSON，或任何資料。
- `PartialView()` **本身不會發送 AJAX**；是瀏覽器的 JavaScript 發出請求，伺服器剛好回傳了部分檢視。（AGENTS §2）

## 常見誤解

1. **「用了 AJAX 就不需要 `[ValidateAntiForgeryToken]`。」** AJAX POST 一樣會被 CSRF 利用；範例以 `FormData` 帶上 token。[MS07]
2. **「回傳 PartialView 就是 SPA。」** 頁面仍由伺服器產生，路由仍在伺服器，只是部分內容以 AJAX 更新。SPA 是把路由與狀態搬到前端。[S04]
3. **「MVC 與 SPA 二選一。」** 它們是不同層次的概念；SPA 的前端也可以參考 MVC 一類的架構來分工。[S04 §第三幕：毛很多的使用者]
4. **「伺服器可以主動把別人的新回覆推給我。」** 本單元的 AJAX 仍是瀏覽器主動發出請求（W01）；即時推播需要其他技術，不在課程範圍。
5. **「`insertAdjacentHTML` 插入伺服器的 HTML 很安全，因為來自自己的網站。」** 片段中的使用者內容必須已經在伺服器端編碼（Razor `@` 輸出）；不要在 JavaScript 中把使用者輸入直接拼成 HTML。

## 練習與解析

**練習 1**：把 AJAX 版 `Reply` 的成功回傳改成 `RedirectToAction("Index")`，前端會收到什麼？

> **解析**：伺服器回應 302（HT-18 是同樣的回應）。`fetch` 預設會跟隨重新導向（Fetch 規格的 `redirect: "follow"`），最後拿到的是**整個列表頁**的 HTML（含 Layout），被插進留言下方，畫面變成「頁中頁」。AJAX 端點應回傳前端需要的片段或資料。Phase 4 以真實瀏覽器實測（BT-05）：不帶 `X-Requested-With` 的 `fetch` POST 收到 302 後自動跟隨，最後 `response.status` 是 200、`response.redirected` 是 true、`response.url` 是列表頁，內容是含 Layout 的整頁 HTML；改用 `redirect: "manual"` 時得到 `type` 為 `opaqueredirect`、`status` 為 0 的回應，JavaScript 讀不到 Location。兩次 POST 都已在伺服器寫入資料。

**練習 2**：如果改成回傳 JSON（例如 `{ "name": "小華", "content": "..." }`），前端要多做什麼？有什麼風險？

> **解析**：前端要自己組 HTML。若用字串串接把 `content` 放進 `innerHTML`，會造成 XSS；應使用 `textContent` 設定文字。回傳 HTML 片段時，編碼由 Razor 在伺服器完成（HT-26）；回傳 JSON 時，編碼責任移到前端。另外，若用 GET 取得這份 JSON，Action 必須寫 `Json(data, JsonRequestBehavior.AllowGet)`，否則會丟出例外（UT-JS-01）。[MS50]

**練習 3**：攻擊者直接送 `POST /Guestbooks/Reply/12`，其中第 12 則本身是回覆。伺服器會怎麼處理？

> **解析**：`parent.ParentId != null`，回傳 `HttpStatusCodeResult(400, "Only top-level entries can be replied to")`，資料沒有新增（HT-19 實測）。一層回覆的限制必須在伺服器端檢查，不能只靠前端隱藏按鈕（D10）。

## 重點整理

- AJAX：瀏覽器 JavaScript 在背景發出請求，依回應更新部分頁面。[S04]
- MVC 5 可以回傳 `PartialViewResult`（HTML 片段）[MS20] [MS24] 或 JSON [MS31]；`Json(data)` 預設拒絕 GET。[MS50]
- `IsAjaxRequest()` 看的是 `X-Requested-With` 標頭，`fetch` 不會自動加上。[MS32] [MS50]
- PartialView ≠ AJAX：Partial View 是伺服器範本，AJAX 是瀏覽器發請求的方式。
- AJAX POST 仍需驗證、授權與 CSRF token。
- 傳統 MVC、AJAX 片段、SPA、SSR 的差別在「誰產生 HTML、路由在哪裡」；S04 的 SSR 指 SPA 首次的伺服器渲染。

## 延伸與來源

- [S04 §第三幕：毛很多的使用者] Ajax 與 SPA；[S04 §第四幕：行銷團隊的暴怒] SEO 與 SSR（原文範例為 PHP / 前端概念）。
- [MS20] `PartialView()`；[MS24] `PartialViewResult`。
- [MS07] CSRF token 機制。
- [MS05] 表單 helper 與 token。
- [MS31] `Controller.Json`；[MS32] `IsAjaxRequest`；[MS33] `TrySkipIisCustomErrors`；[MS50] MVC 5.2.9 原始碼（JsonResult 的 DenyGet 檢查、IsAjaxRequest 的判斷依據）。
- 本頁 C# / Razor 與 examples/mvc5 同步；行為證據：HT-16～HT-20、UT-JS-01。`guestbook.js` 的瀏覽器行為證據：BT-01～BT-08（Chromium，Playwright）。

## 相關知識頁面

- [PartialView 與 AJAX](K-partialview-ajax.md)
- [CSRF 與 AntiForgeryToken](K-csrf-antiforgery.md)
- [M05 View 深入](M05-view-deep-dive.md)
- [C01 架構比較](../comparisons/C01-architecture-comparison.md)
