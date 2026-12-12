---
id: K-partialview-ajax
kind: concept
title: PartialView 與 AJAX
summary: Partial View 是伺服器端產生 HTML 片段的範本；AJAX 是瀏覽器端 JavaScript 發出請求的方式。PartialView 不會自行發送 AJAX。
tags: [mvc, partial-view, ajax]
prerequisites: [K-razor]
related: [M05, M06, K-http-request-response]
sources: [MS20, MS24, MS32, MS50, S04, SELF]
version_scope: ASP.NET MVC 5.2
status: published
updated: 2026-12-08
---

## 白話解釋

- Partial View 像「印章」：可以在很多頁面蓋出同樣的一小塊內容。
- AJAX 像「傳紙條」：網頁不換頁，偷偷跟伺服器要一點東西回來。

兩者常一起出現（紙條要回來的剛好是印章蓋出的一小塊），但它們是兩件事。

## 正式定義

| | Partial View | AJAX |
|---|---|---|
| 在哪裡執行 | 伺服器 | 瀏覽器（JavaScript） |
| 本質 | 產生 HTML 片段的 Razor 範本 | 非同步發出 HTTP 請求的方式 [S04 §第三幕：毛很多的使用者] |
| MVC 5 API | `PartialView()` 回傳 `PartialViewResult` [MS20]；由框架呼叫 `ExecuteResult` 渲染 [MS24] | 不是 MVC 的 API；由瀏覽器提供（例如 `fetch`） |
| 可以單獨使用嗎 | 可以：在 View 中嵌入，完全沒有 AJAX | 可以：AJAX 也可以要 JSON，不一定要 Partial View |

```text
情境 A（沒有 AJAX）：Index.cshtml 迴圈中嵌入 _GuestbookItem → 整頁一次產生
情境 B（有 AJAX）：  JS fetch → Reply Action → PartialView("_ReplyItem") → JS 插入頁面
```

兩個情境都在 examples/mvc5 實測：情境 A 是列表頁（HT-01）；情境 B 的伺服器端以帶 `X-Requested-With` 標頭的 HTTP 請求驗證，回應是沒有 `<html>` 的片段（HT-16）。`GET /Guestbooks/Replies/5` 不論有沒有 AJAX 標頭都回傳同一段片段（HT-20），可見「是不是 AJAX」由發出請求的一方決定，Partial View 本身不知道也不在乎。

## 常見誤解

1. **PartialView 會自動用 AJAX 更新畫面**：不會；發請求、插入結果都要寫 JavaScript（AGENTS §2）。
2. **伺服器能自動知道請求是不是 AJAX**：`Request.IsAjaxRequest()` 只是檢查 `X-Requested-With: XMLHttpRequest` 標頭 [MS32] [MS50]；`fetch` 不會自動送出它，要自己加。
3. **用 AJAX 就一定要回傳 PartialView**：也可以回傳 JSON，由前端組畫面（要注意前端編碼）。
4. **AJAX 請求不需要 CSRF 防護**：會改資料的 AJAX POST 仍需 token（[CSRF 與 AntiForgeryToken](K-csrf-antiforgery.md)）。

## 延伸與來源

- [MS20] `Controller.PartialView`。
- [MS24] `PartialViewResult`。
- [S04] Ajax 的概念與使用情境。
- [MS32] `IsAjaxRequest`；[MS50] 判斷依據（`X-Requested-With`）。行為證據：HT-01、HT-16、HT-18、HT-20。

## 相關知識頁面

- [M05 View 深入](M05-view-deep-dive.md)
- [M06 非同步更新](M06-async-update.md)
- [HTTP 請求與回應](../web/K-http-request-response.md)
- [CSRF 與 AntiForgeryToken](K-csrf-antiforgery.md)
