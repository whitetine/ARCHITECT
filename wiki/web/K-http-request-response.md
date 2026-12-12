---
id: K-http-request-response
kind: concept
title: HTTP 請求與回應
summary: 瀏覽器送出 request、伺服器回傳 response；兩者都是獨立的訊息，HTTP 本身無狀態。
tags: [web, http]
prerequisites: []
related: [W01, K-routing, K-prg-redirecttoaction]
sources: [S06, S07, MS36, MS50, SELF]
version_scope: HTTP/1.1 概念
status: published
updated: 2026-12-08
---

## 白話解釋

一次 HTTP 對話就是「一問一答」：瀏覽器問、伺服器答。伺服器不會主動開口，也不會記得上一次對話，除非瀏覽器每次都附上 cookie。

## 正式定義

| 部分 | Request | Response |
|---|---|---|
| 第一行 | 方法、路徑、協定版本，例如 `GET /Guestbooks HTTP/1.1` | 協定版本、狀態碼、說明，例如 `HTTP/1.1 200 OK` |
| Headers | 主機、可接受格式、cookie… | 內容型別、設定 cookie… |
| Body | POST 表單資料等（GET 通常沒有） | HTML、JSON 等 |

- HTTP 是 client-server 協定；請求由客戶端發起。[S06]
- 無狀態：同一連線上的請求彼此沒有關聯；以 cookies 建立 session。[S06 §HTTP is stateless, but not sessionless]
- 表單資料：GET 附在 URL query string；POST 放在 body。[S07 §The GET method] [S07 §The POST method]

常見狀態碼（與 MVC 有關者；以下對應都已在 examples/mvc5 以真實 HTTP 請求觀察，見 reports/evidence/mvc5-latest.log）：

| 狀態碼 | 意思 | 本課程何時出現 |
|---|---|---|
| 200 | 成功 | 一般頁面；驗證失敗時重新顯示表單（HT-07） |
| 302 | 重新導向（Found），`Location` 標頭指出新網址 | `RedirectToAction`（HT-03、HT-12）[MS36] [MS50] |
| 400 | 請求錯誤 | 缺少 id（HT-10）；回覆的回覆（HT-19） |
| 403 | 禁止 | 模擬授權失敗：修改或刪除別人的留言（HT-10、HT-22） |
| 404 | 找不到 | `HttpNotFound()`：留言不存在（HT-10）；不存在的 Action（HT-24） |
| 500 | 伺服器錯誤 | 缺少 AntiForgery token、請求驗證擋下 `<script>`（HT-06、HT-09）：例外未處理，在本機顯示錯誤頁 |

## 常見誤解

1. **一個網頁 = 一個請求**：HTML 載入後，瀏覽器還會為 CSS、JS、圖片發出更多請求。
2. **POST 資料是加密的**：只有 HTTPS 才加密；POST 只是不放在網址上。
3. **伺服器可以主動把新留言推給瀏覽器**：傳統 HTTP 請求由瀏覽器發起；M06 的 AJAX 也是瀏覽器主動發出請求。

## 延伸與來源

- [S06] HTTP 概觀。
- [S07] 表單資料的傳送。
- [MS36] `HttpResponse.Redirect` 回應 302；[MS50] `RedirectToRouteResult` 呼叫 `Response.Redirect`。

## 相關知識頁面

- [W01 Web 基礎](W01-web-basics.md)
- [Routing](../mvc/K-routing.md)
- [RedirectToAction 與 PRG](../mvc/K-prg-redirecttoaction.md)
