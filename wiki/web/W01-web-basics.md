---
id: W01
kind: lesson
title: Web 基礎
summary: 瀏覽器與伺服器如何對話：Client/Server、HTTP 請求與回應、URL、GET 與 POST，以及表單資料如何以 name=value 送出。
tags: [web, http, url, get, post, form]
prerequisites: []
related: [K-http-request-response, W02, M02, K-model-binding]
sources: [S06, S07, MS05, MS36, SELF]
version_scope: HTTP/1.1 概念與 HTML 表單（與伺服器框架無關）
status: published
updated: 2026-12-08
---

## 學習目標

1. 說出 Client（客戶端）與 Server（伺服器）的角色，以及「請求一律由客戶端發起」的意思。
2. 讀懂一個 HTTP Request 與 Response 的組成：方法、路徑、標頭、本文、狀態碼。
3. 把一個 URL 拆成協定、主機、路徑、查詢字串。
4. 說明 GET 與 POST 的差異，以及表單如何把欄位變成 `name=value` 送出。
5. 知道 HTTP 是無狀態的，以及 cookie 的用途。

## 先修知識

- 會寫簡單的 HTML（`<form>`、`<input>`、`<a>`）。
- 不需要任何後端經驗。本單元與 C# 無關，可以和 O01–O05 同時學習。

## 白話解釋

Web 像寄信與回信：

- 瀏覽器（Client）寫一封信（**Request**）寄給網站伺服器（Server），信封上寫著要什麼（方法與路徑），信裡可以附資料（本文）。
- 伺服器讀信、做事，回一封信（**Response**），信封上寫著結果（狀態碼，例如 200 成功、404 找不到），信裡通常是一份 HTML。
- 伺服器**不會主動寫信給你**，一定是你先寄信。
- 伺服器記性很差：每封信都當成第一次見面（**無狀態**）。要讓它認得你，瀏覽器每次寄信都附上一張識別證（**cookie**）。

> 比喻的限制：真實的 HTTP 訊息是透過網路連線傳送的文字（或二進位格式），一來一回通常只需要幾毫秒；而且瀏覽器載入一個頁面時，會為圖片、CSS、JavaScript 再送出許多請求。

## 正式定義

- **HTTP**：用來取得資源（例如 HTML 文件）的協定，屬於 client-server 協定：請求由接收方，也就是客戶端（通常是瀏覽器）發起。[S06]
- **訊息（message）**：客戶端與伺服器以個別的訊息交換資料；客戶端送出的是 request，伺服器的回答是 response。[S06 §HTTP Messages]
- **Request 的組成**：HTTP 方法（GET、POST…）、資源路徑、協定版本、選用的 headers，以及（POST 等方法的）body。[S06 §Requests]
- **Response 的組成**：協定版本、狀態碼與說明文字、headers，以及選用的 body。[S06 §Responses]
- **無狀態（stateless）**：同一條連線上的兩個請求之間沒有關聯；需要「記住使用者」時，用 cookies 建立 session。[S06 §HTTP is stateless, but not sessionless]
- **表單送出**：`<form>` 的 `action` 屬性決定資料送往哪個 URL，`method` 屬性決定用 GET 或 POST。[S07 §The action attribute] [S07 §The method attribute]
- **GET**：表單資料附加在 URL 的查詢字串（query string），以 `name=value` 配對、用 `&` 串接。[S07 §The GET method]
- **POST**：資料放在 request body，`Content-Type` 為 `application/x-www-form-urlencoded`。[S07 §The POST method]
- **安全原則**：伺服端永遠不要信任使用者送來的資料。[S07 §Be paranoid: Never trust your users] GET 應該是安全、沒有副作用的操作；在 GET 中修改資料是安全風險，也違反 HTTP 最佳實務。[MS05]

## 為何需要

MVC 的每一個概念都建立在 HTTP 上：

- Routing（M02）是「看 URL 的路徑決定交給哪個 Action」。
- Model Binding（M04）是「把 query string 或 POST body 裡的 `name=value` 轉成 C# 物件」。
- GET Edit 與 POST Edit 分成兩個方法（M04），因為它們是兩種不同的 HTTP 請求。
- `RedirectToAction`（M04）是要求瀏覽器「再送一次新的請求」。

不懂 HTTP，就會把這些框架行為當成魔法。

## 範例：留言表單的兩種送法

```html
<!-- 自製範例：同一個表單，method 分別為 get 與 post -->
<form action="/Guestbooks/Create" method="post">
  <label for="Name">名稱</label>
  <input id="Name" name="Name" value="小明">
  <label for="Content">內容</label>
  <textarea id="Content" name="Content">你好 &amp; 歡迎</textarea>
  <button type="submit">送出</button>
</form>
```

送出後，瀏覽器發出的請求（簡化示意，省略部分 headers）：

```http
POST /Guestbooks/Create HTTP/1.1
Host: localhost:51480
Content-Type: application/x-www-form-urlencoded
Cookie: （若網站設定過 cookie，瀏覽器會自動附上）

Name=%E5%B0%8F%E6%98%8E&Content=%E4%BD%A0%E5%A5%BD+%26+%E6%AD%A1%E8%BF%8E
```

若改成 `method="get"`，資料改附在 URL 上，沒有 body：

```http
GET /Guestbooks/Create?Name=%E5%B0%8F%E6%98%8E&Content=%E4%BD%A0%E5%A5%BD+%26+%E6%AD%A1%E8%BF%8E HTTP/1.1
Host: localhost:51480
```

伺服器的回應取決於伺服器程式怎麼寫。本課程的 Guestbook（examples/mvc5）在 POST 新增成功後**不直接回傳 HTML**，而是回傳重新導向（M04 的 PRG）；瀏覽器收到後自動再送出一個 GET，第二個回應才是 HTML。Phase 3 以真實 HTTP 請求測得（HT-03、HT-05）：

```http
HTTP/1.1 302 Found
Location: /

（瀏覽器自動送出：GET / HTTP/1.1）

HTTP/1.1 200 OK
Content-Type: text/html; charset=utf-8

<!DOCTYPE html><html>...留言列表...</html>
```

（只列出重要的行；真實回應還有其他 headers。）

## 逐步解說

1. **使用者按下送出**：瀏覽器找出表單內所有有 `name` 屬性的欄位，組成 `Name=小明`、`Content=你好 & 歡迎`。
2. **編碼**：中文與 `&` 等特殊字元必須編碼，否則 `&` 會被誤認成分隔符號。上例中，「小明」變成 `%E5%B0%8F%E6%98%8E`（UTF-8 位元組的百分比編碼），`&` 變成 `%26`，空白變成 `+`。這一步由瀏覽器自動完成。
3. **組成請求**：依 `method` 決定資料放在 URL（GET）或 body（POST）；依 `action` 決定路徑 `/Guestbooks/Create`。
4. **送出**：瀏覽器把請求送到伺服器，並自動附上該網站的 cookie。
5. **伺服器處理**：伺服器解碼出 `Name` 與 `Content`，執行程式（在 MVC 5 中，就是 Routing 找到 Controller 的 Action，再由 Model Binding 把值交給 Action 參數，見 M02、M04）。
6. **回應**：伺服器回傳狀態碼與內容。可能直接是 HTML（200），也可能是要求瀏覽器改去另一個網址的重新導向（302 與 `Location` 標頭）[MS36]；後者由瀏覽器自動跟隨。

注意 `name` 屬性的關鍵地位：**沒有 `name` 的欄位不會被送出**。M04 會看到，MVC 5 正是依 `name` 對應到 C# 屬性名稱。[MS05]

## 常見誤解

1. **「POST 比 GET 安全，因為資料看不到。」** POST 的資料只是不在網址列，仍然以明文出現在請求中（除非使用 HTTPS 加密），也可以被攔截或偽造。選擇 GET 或 POST 的依據是**語意**：讀取用 GET，會改變資料的操作用 POST。密碼等敏感資料不要用 GET 送，因為會出現在網址、瀏覽紀錄與伺服器日誌中。[S07]
2. **「伺服器會記得我上一頁做了什麼。」** HTTP 本身無狀態，伺服器「記得你」靠的是 cookie 與 session 等機制。[S06]
3. **「前端驗證過了，伺服器就不用驗證。」** 任何人都可以不經過你的網頁，直接送出請求。伺服端一定要驗證。[S07]
4. **「網址就是檔案路徑。」** 在 MVC 中，`/Guestbooks/Create` 不對應任何實體檔案，而是由 Routing 對應到程式中的方法（M02）。

## 練習與解析

**練習 1**：把 `https://example.com:8080/Guestbooks/Edit/5?from=home` 拆開。

> **解析**：協定 `https`、主機 `example.com`、連接埠 `8080`、路徑 `/Guestbooks/Edit/5`、查詢字串 `from=home`。M02 會看到，MVC 5 預設路由會把路徑解讀成 Controller=`Guestbooks`、Action=`Edit`、id=`5`。

**練習 2**：刪除留言的按鈕應該用 `<a href="/Guestbooks/Delete/5">` 還是 `<form method="post">`？

> **解析**：用 POST 表單。刪除會改變資料，不應該用 GET。[MS05] 搜尋引擎爬蟲、瀏覽器預先載入都可能觸發 GET 連結，造成資料被誤刪。

**練習 3**：表單中有 `<input value="abc">`（沒有 name），送出後伺服器收得到嗎？

> **解析**：收不到。只有具 `name` 屬性的控制項會被組成 `name=value` 送出。[S07]

## 重點整理

- HTTP 是 client-server 協定，請求一律由客戶端發起；request 與 response 是獨立的訊息。
- Request：方法、路徑、版本、headers、body；Response：版本、狀態碼、headers、body。
- HTTP 無狀態，cookie 讓伺服器能辨識同一個使用者。
- 表單以 `name=value&...` 送出；GET 放在 URL，POST 放在 body。
- 讀取用 GET，改變資料用 POST；伺服端永遠要驗證輸入。

## 延伸與來源

- [S06] MDN〈An overview of HTTP〉（CC-BY-SA 2.5）：HTTP 的定位、訊息組成、無狀態與 cookie。
- [S07] MDN〈Sending form data〉（CC-BY-SA 2.5）：action、method、GET / POST 的資料位置與安全原則。
- [MS05] GET 應安全、不應修改資料。
- [MS36] `HttpResponse.Redirect` 送出 302 與 Location。
- 範例中的請求訊息為本專案示意（SELF），實際 headers 會依瀏覽器與伺服器而不同。POST 新增後的 302 與後續 GET 的 200，已在 Phase 3 以 IIS Express 上的 examples/mvc5 與真實 HTTP 請求驗證（reports/evidence/mvc5-latest.log 的 HT-03～HT-05）；本頁未使用瀏覽器開發者工具擷取。

## 相關知識頁面

- [HTTP 請求與回應](K-http-request-response.md)
- 下一單元：[W02 為何需要架構](W02-why-architecture.md)
- 後續應用：[M02 請求生命週期](../mvc/M02-request-lifecycle.md)、[Model Binding](../mvc/K-model-binding.md)
