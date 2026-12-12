---
id: K-prg-redirecttoaction
kind: concept
title: RedirectToAction 與 PRG
summary: RedirectToAction 回傳「重新導向」結果，讓瀏覽器自己再送一次 GET；POST 成功後重新導向（Post/Redirect/Get）可避免重新整理時重送表單。
tags: [mvc, redirect, prg, http]
prerequisites: [K-http-request-response]
related: [M04, M02, P01]
sources: [MS19, MS05, MS34, MS36, MS50, SELF]
version_scope: ASP.NET MVC 5.2
status: published
updated: 2026-12-09
---

## 白話解釋

你到櫃台交了申請表（POST），櫃員不是直接把結果念給你聽，而是說：「辦好了，請到 3 號窗口看結果。」你自己走過去（瀏覽器發出新的 GET）。之後你在 3 號窗口按「重新整理」，只是再看一次結果，不會再交一次申請表。

## 正式定義

- `RedirectToAction` 是 Controller 的方法，回傳 `RedirectToRouteResult`；多載可指定 action 名稱、controller 名稱與路由值（例如 `new { id = 5 }`）。[MS19]
- 官方 POST Edit 範例在 `SaveChanges` 之後 `return RedirectToAction("Index")`；驗證失敗時則 `return View(movie)`，不重新導向。[MS05]
- `RedirectToRouteResult` 執行時以路由產生網址，再呼叫 `Response.Redirect` [MS34] [MS50]；`Response.Redirect` 回應 HTTP 302 與 `Location` 標頭。[MS36]
- **PRG（Post/Redirect/Get）**（SELF 整理）：POST 處理成功 → 回應重新導向 → 瀏覽器 GET 結果頁。

```text
瀏覽器                         伺服器
  │ POST /Guestbooks/Edit/5     │
  │ ──────────────────────────▶ │ 驗證、授權、SaveChanges
  │ ◀────────────────────────── │ HTTP 302，Location: /
  │ GET /                       │
  │ ──────────────────────────▶ │ Index() 查詢並回傳列表
  │ ◀────────────────────────── │ 200 + HTML
  │（使用者按重新整理 → 重送的是 GET /，無副作用）
```

**狀態碼（知識衝突 #5 已解決）**：`RedirectToAction` 產生的是 HTTP **302**（`RedirectToActionPermanent` 才是 301）。[MS36] [MS50] HTTP 測試實測 POST Create、POST Edit、POST Delete 成功後都回應 302（HT-03、HT-12、HT-23）。examples/mvc5 的預設路由是 Guestbooks / Index，所以 `RedirectToAction("Index")` 產生的網址是 `/`，不是 `/Guestbooks`。

## 常見誤解

1. **RedirectToAction 會在伺服器內直接執行另一個 Action**：不會；它只產生重新導向結果，下一個 Action 由瀏覽器的新請求觸發。[MS19]
2. **重新導向後 ModelState、區域變數還在**：新請求是全新的 Controller 物件（MVC 5 的 Controller factory 每個請求建立一個 Controller [MS50]），前一個請求的區域變數與 ModelState 都不存在（需要跨請求傳訊息時，MVC 5 常用 TempData，本課程暫不展開）。
3. **驗證失敗也應該重新導向**：驗證失敗要 `return View(input)`，保留使用者輸入與錯誤訊息。[MS05]
4. **`return View("Index")` 與 `RedirectToAction("Index")` 效果相同**：前者在同一個 POST 回應中直接產生 Index 的 HTML（狀態碼 200），網址仍是 POST 的網址；使用者按重新整理時，瀏覽器會再送出一次 POST。Phase 4 以真實瀏覽器實測：POST 後直接回傳 200 的頁面，重新整理送出的文件請求是 `POST /Guestbooks/Create`（BT-07）；經過 PRG 的頁面，重新整理只送出 `GET /`，資料筆數不變（BT-06）。（Chromium，Playwright headless；一般瀏覽器在重送前會顯示「確認重新提交表單」之類的提示，headless 測試無法觀察這個提示）

## 延伸與來源

- [MS19] RedirectToAction 的多載與回傳型別。
- [MS05] POST Edit 成功後重新導向、失敗時重新顯示表單。
- [MS34] `RedirectToRouteResult`；[MS36] `Response.Redirect` 回應 302。[MS50] MVC 5.2.9 原始碼：`RedirectToRouteResult.ExecuteResult`。
- 行為證據：HT-03、HT-05、HT-12、HT-18、HT-23（reports/evidence/mvc5-latest.log）。

## 相關知識頁面

- [M04 Controller 深入](M04-controller-deep-dive.md)
- [M02 請求生命週期](M02-request-lifecycle.md)
- [P01 留言板實作](../practice/P01-guestbook.md)
