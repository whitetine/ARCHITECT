---
id: P01
kind: lesson
title: 留言板實作
summary: 把前面各單元的 Guestbook 片段組成完整的 CRUD 與回覆功能，逐項檢查伺服端驗證、授權、overposting、CSRF、輸出編碼與 SQL injection，並對照 Phase 3 實際建置與測試的結果。
tags: [practice, guestbook, crud, security, mvc5, ef6]
prerequisites: [M05, D01]
related: [M04, M06, K-csrf-antiforgery, K-bind-overposting, K-prg-redirecttoaction, K-modelstate-validation, K-dbcontext-change-tracking, K-code-first-vs-database-first, P02]
sources: [MS05, MS06, MS07, MS11, MS16, MS19, MS21, MS25, MS27, MS36, MS46, MS47, MS50, MS52, SELF]
version_scope: ASP.NET MVC 5.2 / .NET Framework 4.8 / Entity Framework 6；C# 7.3
status: published
updated: 2026-12-09
code_verified: true
---

## 學習目標

1. 說出 Guestbook 從純 C# 類別演進到 MVC + EF6 的 10 個步驟，以及每一步在哪個單元學到。
2. 對照「Action、HTTP 方法、網址、回傳結果」，看懂完整的 CRUD 與回覆流程。
3. 寫出 Delete（確認頁 + POST 刪除）與 CreateReply（只能回覆一層）的伺服端邏輯。
4. 逐項檢查六種安全措施：伺服端驗證、授權、防 overposting、CSRF、輸出編碼、避免 SQL injection。
5. 區分課堂常見舊寫法（直接繫結 Entity + `Bind`）與本課程的改良寫法（ViewModel）。

## 先修知識

- [M05 View 深入](../mvc/M05-view-deep-dive.md)：Razor、Layout、Partial View、表單 helper。
- [D01 資料存取](../data-access/D01-data-access-ef6.md)：DbContext、LINQ、`SaveChanges`。
- [M04 Controller 深入](../mvc/M04-controller-deep-dive.md)：Create / Edit、Model Binding、ModelState、PRG。
- 建議已讀 [M06 非同步更新](../mvc/M06-async-update.md)：AJAX 回覆。

## 白話解釋

前面的單元像是分別學會「切菜、炒菜、擺盤、收銀」。這一課把它們串成一整套：客人點一道菜（送出請求），從進門到上菜、到收拾桌子（刪除）都走一遍，而且每一步都要檢查安全：是不是本人點的？餐點有沒有被調包？

這一課**不是新知識**，而是整合與檢查。大部分程式碼已在前面單元出現，這裡只補上缺的部分（Delete、CreateReply），並把整個流程放在一起看。

> 比喻的限制：餐廳流程是一條線；網站是很多個獨立的 HTTP 請求，每個請求都會建立新的 Controller 與 DbContext，彼此不共享記憶體中的狀態（見 M02、D01）。

## 正式定義

**CRUD**：Create（新增）、Read（讀取）、Update（更新）、Delete（刪除）四種基本資料操作。

本課程 Guestbook 的完整功能對照（自撰設計；網址依 MVC 5 預設路由 `{controller}/{action}/{id}`，見 M02）：

| 功能 | Action | HTTP | 網址範例 | 成功時回傳 | 首次出現 |
|---|---|---|---|---|---|
| 列表 | `Index()` | GET | `/`（預設路由）或 `/Guestbooks` | `View(List<GuestbookListItemViewModel>)` | M01、M05 |
| 新增表單 | `Create()` | GET | `/Guestbooks/Create` | `View(new GuestbookFormViewModel())` | M04 |
| 新增 | `Create(GuestbookFormViewModel input)` | POST | `/Guestbooks/Create` | `RedirectToAction("Index")` | M04 |
| 編輯表單 | `Edit(int? id)` | GET | `/Guestbooks/Edit/5` | `View(input)` | M04 |
| 編輯 | `Edit(int id, GuestbookFormViewModel input)` | POST | `/Guestbooks/Edit/5` | `RedirectToAction("Index")` | M04 |
| 刪除確認 | `Delete(int? id)` | GET | `/Guestbooks/Delete/5` | `View(entry)` | **本課** |
| 刪除 | `Delete(int id)` | POST | `/Guestbooks/Delete/5` | `RedirectToAction("Index")` | **本課** |
| 回覆 | `Reply(int id, GuestbookFormViewModel input)` | POST（AJAX 或一般表單） | `/Guestbooks/Reply/5` | AJAX：`PartialView("_ReplyItem", ...)`；一般表單：`RedirectToAction("Index")` | M06 |
| 重新載入回覆 | `Replies(int id)` | GET | `/Guestbooks/Replies/5` | `PartialView("_ReplyList", ...)` | M06 |

上表的每一列都在 examples/mvc5 實作，並以 HTTP 測試驗證（HT-01～HT-28，見 reports/evidence/mvc5-latest.log）。

規則：
- GET 只讀取、不修改資料；修改資料一律用 POST。[MS05]
- 會修改資料的 POST 都要 `[ValidateAntiForgeryToken]`。[MS07]
- 修改或刪除前都要做授權檢查（模擬使用者，見下方警告）。
- 只能回覆一層：回覆的回覆由伺服器拒絕（D10）。

## 為何需要

1. **看見全貌**：單元課只示範一個 Action；實際專案中，同一個 Controller 的多個 Action 共用 Service、共用安全規則。只有放在一起看，才看得出規則有沒有漏掉。
2. **安全問題出在「漏掉一個」**：Edit 做了授權檢查、Delete 忘了，攻擊者就從 Delete 下手。用清單逐項檢查比憑感覺可靠。
3. **對照真實專案**：本頁的程式碼與 `examples/mvc5/` 同步；每一項安全措施都有對應的 HTTP 測試，可以實際看到「沒做會怎樣、做了擋下什麼」。

## 範例：Guestbook 演進第 10 步：CRUD 與回覆

### 10 步演進對照

| 步驟 | 內容 | 主要單元 | 新增或改變的類別 |
|---|---|---|---|
| 1 | 純 C# 類別 | [O02](../oop/O02-class-object.md) | `Guestbooks`（屬性、建構式、方法） |
| 2 | 封裝與資料驗證 | [O03](../oop/O03-encapsulation-abstraction.md) | `Guestbooks` 改為 private set + `Edit` 方法 |
| 3 | Service 與物件組合 | [O05](../oop/O05-object-collaboration.md) | `IGuestbookStore`、`MemoryGuestbookStore`、`EntryFormatter` |
| 4 | 拆分混雜的職責 | [O05](../oop/O05-object-collaboration.md)、[W02](../web/W02-why-architecture.md) | 把混雜程式碼拆成資料、規則、輸出 |
| 5 | 第一個 Controller | [M01](../mvc/M01-mvc-concept.md)、[M02](../mvc/M02-request-lifecycle.md) | `GuestbooksController.Index` |
| 6 | Model 與 ViewModel | [M03](../mvc/M03-model-deep-dive.md) | `Guestbooks`（Entity）、`GuestbookFormViewModel`、`GuestbookListItemViewModel`、`GuestbookService` |
| 7 | Razor View | M01 初次出現，[M05](../mvc/M05-view-deep-dive.md) 深入 | `Index.cshtml`、`_GuestbookItem.cshtml`、`_Layout.cshtml` |
| 8 | 表單與 Model Binding | [M04](../mvc/M04-controller-deep-dive.md) | `Create`、`Edit`（GET / POST）、`SimulatedCurrentUser` |
| 9 | 接上 EF6 | [D01](../data-access/D01-data-access-ef6.md) | `GuestbookContext`、連線字串 |
| 10 | CRUD 與回覆 | **本課**、[M06](../mvc/M06-async-update.md) | `Delete`、`Reply`、`CreateReply` |

注意第 2 步與第 6 步的 `Guestbooks` 寫法不同：第 2 步示範封裝（private set），第 6 步起為了讓 EF6 與 Model Binding 使用，改成公開的 get / set，並把規則移到驗證屬性與 Service。這是教學上的取捨，M03 有說明。

### 模擬使用者（再次提醒）

> **【模擬方案，不可用於正式環境】** `SimulatedCurrentUser.UserId` 是固定字串 `"demo-user-1"`，沒有任何登入。它只用來示範「授權檢查要寫在哪裡」。
> - 身分驗證（Authentication）：你是誰？本課程**沒有**實作。
> - 授權（Authorization）：你能做什麼？本課程以「只有留言作者能編輯或刪除」示範。
> 正式環境應使用 ASP.NET Identity / OWIN 等機制取得目前使用者。

### Service 新增的方法

以下程式碼與 examples/mvc5 同步，經 VS2022 / MSBuild 17 建置（含 Razor 編譯）並執行測試。

```csharp src=examples/mvc5/Guestbook.Mvc5/Services/GuestbookService.cs#Service-CreateReply-Delete
public Guestbooks CreateReply(Guestbooks parent, GuestbookFormViewModel input, string currentUserId)
{
    if (parent.ParentId != null)
    {
        // 規則（D10）：只能回覆一層。Controller 已經檢查過，Service 再守一次，
        // 這樣其他呼叫者也無法繞過規則。
        throw new ReplyNotAllowedException("只能回覆主留言。");
    }
    var reply = new Guestbooks
    {
        Name = input.Name,              // 只從 ViewModel 複製允許的欄位（防 overposting）
        Content = input.Content,
        CreatedAt = DateTime.Now,       // 伺服器決定
        OwnerId = currentUserId,        // 伺服器決定，不從表單來
        ParentId = parent.Id            // 由網址中的 id 決定，不從表單來
    };
    _db.Guestbooks.Add(reply);          // 狀態：Added
    _db.SaveChanges();                  // INSERT；完成後 reply.Id 有值
    return reply;
}

public void Delete(Guestbooks entry)
{
    // 先找出這則留言的回覆，與留言本身在「同一次」SaveChanges 中刪除：
    // EF6 把一次 SaveChanges 包在一個交易中 [MS25]，任一筆失敗就全部復原。
    List<Guestbooks> replies = _db.Guestbooks.Where(g => g.ParentId == entry.Id).ToList();
    _db.Guestbooks.RemoveRange(replies);
    _db.Guestbooks.Remove(entry);       // 狀態：Deleted（還沒刪除）
    _db.SaveChanges();                  // 送出 DELETE：先刪回覆，再刪主留言
}
```

### Controller 新增的 Action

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

`Delete.cshtml` 直接以 Entity 作為 Model，只用來顯示、不接收表單，因此沒有 overposting 問題；若要更嚴格，也可以改用 ViewModel。

### 課堂舊寫法與改良寫法

課堂常見的舊寫法（依 MS05 的 Movie 範例，直接以 Entity 接收、`Bind(Include = ...)` 限制欄位、`EntityState.Modified` 更新）放在 [Bind 與 overposting](../mvc/K-bind-overposting.md)。Phase 3 以 MVC 5.2.9 與 EF6 6.5.1 實測後，結論比原先預期更明確：

1. 用在 Guestbook 上，舊寫法**根本無法運作**：`OwnerId` 有 `[Required]`，被 `Bind` 排除後仍會被驗證，`ModelState.IsValid` 永遠是 false（UT-MB-04、UT-MB-05）。
2. 就算讓它通過，`EntityState.Modified` 會把所有欄位放進 UPDATE [MS11]；沒有 Bind 時，表單多送的 `OwnerId` 會直接寫進資料庫（UT-EF-08）。
3. 沒有授權檢查：任何人都能改任何 `Id` 的留言。
4. `Bind` 清單要記得跟著改，漏寫或多寫都會出錯。[MS21]

> **結論的適用範圍**：上面的結果來自本案例的特定條件，以 MVC 5.2.9 的 `DefaultModelBinder` 與 EF6 6.5.1 實測：（1）`Guestbooks.OwnerId` 標有 `[Required]`；（2）`OwnerId` 不在 `Bind(Include)` 清單中；（3）專案沒有自訂 Model Binder 或驗證提供者。它**不代表**所有使用 `Bind(Include)` 的 MVC 專案都無法運作：被排除的屬性若沒有 `[Required]` 等驗證屬性（例如官方 Movie 範例），`ModelState.IsValid` 可以是 true，Bind 加上 `EntityState.Modified` 也能把資料存進去，只是未繫結的欄位會以 null 或預設值放進 UPDATE [MS11]（這個組合本專案沒有實測）。要判斷其他專案是否會遇到同樣的問題，需要檢查該專案的模型驗證屬性與更新方式。

改良寫法（M04）：以 `GuestbookFormViewModel` 接收，先 `Find` 查出被追蹤的實體、做授權檢查，再只複製允許的欄位（UT-SVC-05、HT-12、HT-13）。

## 逐步解說

### 刪除一則留言（兩個請求）

| # | 請求 | 發生什麼 | 誰負責 |
|---|---|---|---|
| 1 | GET `/Guestbooks/Delete/5` | 路由把 `5` 交給 `id` 參數 | 框架（Routing + Model Binding） |
| 2 | 〃 | `_service.Find(5)`：先查 context，找不到才查資料庫 [MS16] | 開發者呼叫；EF6 執行 |
| 3 | 〃 | 檢查 null（404）、授權（403） | 開發者 |
| 4 | 〃 | `View(entry)` → `Delete.cshtml` 產生確認頁，含 CSRF token 隱藏欄位 | 開發者選擇；框架渲染 |
| — | — | **請求結束**：Controller 與 DbContext 被釋放；伺服器不記得 `entry` | 框架呼叫 `Dispose` |
| 5 | POST `/Guestbooks/Delete/5` | `[ValidateAntiForgeryToken]` 比對 cookie 與表單 token [MS07] | 框架 |
| 6 | 〃 | 新的 Controller、新的 context；再 `Find(5)` 一次 | 開發者 |
| 7 | 〃 | **再做一次**授權檢查：攻擊者可以不經過確認頁直接送 POST | 開發者 |
| 8 | 〃 | `Delete(entry)`：查出回覆 → `RemoveRange` + `Remove` → 狀態 Deleted → `SaveChanges` 在**一個交易**中送出 DELETE：先刪回覆、再刪主留言 [MS11] [MS25]（UT-EF-09） | 開發者呼叫；EF6 執行 |
| 9 | 〃 | `RedirectToAction("Index")` → HTTP 302，`Location: /` [MS36] | 開發者選擇；框架產生回應 |
| 10 | GET `/` | 瀏覽器自動發出新請求，顯示列表 | 瀏覽器 |

為什麼步驟 7 要重複步驟 3？因為兩個請求互相獨立。確認頁只是「畫面」，不是安全機制。HTTP 測試直接送 POST 刪除別人的留言：回應 403，資料沒有刪除（HT-22）。

**刪除的實測結果**：

| 情況 | 結果 | 證據 |
|---|---|---|
| 刪除自己的主留言 | 302；主留言與它的回覆一起刪除，其他資料不變 | HT-23、UT-SVC-08 |
| SQL 順序 | 同一個交易中，回覆的 DELETE 在主留言之前 | UT-EF-09 |
| 刪除途中失敗 | 已送出的 DELETE 全部復原，資料完全不變 | UT-EF-11 [MS25] |
| 只刪主留言、回覆沒被載入 | 資料庫外鍵（NO ACTION）擋下，SqlException 547 | UT-EF-10 |
| 只刪主留言、回覆已被載入 | EF6 把回覆的 `ParentId` 設為 null，回覆變成主留言 | UT-EF-15 [MS27] |

最後兩列說明為什麼 `Delete` 一定要明確刪除回覆：漏掉時，結果取決於回覆有沒有被載入，一種會失敗，另一種會**悄悄改變資料**。

### 回覆一則留言

完整流程見 [M06](../mvc/M06-async-update.md) 的逐步表。本課補上的是第 8 步 `CreateReply`：

1. Controller 已檢查 `parent.ParentId != null` 時回傳 400（HT-19）。
2. Service 再檢查一次並丟出 `ReplyNotAllowedException`，資料沒有新增（UT-SVC-07；防禦性程式設計：規則屬於 Service，不只靠 Controller）。
3. `ParentId`、`OwnerId`、`CreatedAt` 都由伺服器決定；表單只提供 `Name`、`Content`。表單多送的 `ParentId`、`OwnerId` 被忽略（HT-17、UT-SVC-06）。
4. `Add` 只是把狀態設為 Added；`SaveChanges` 時才 INSERT。[MS11]

### 安全檢查清單

| 措施 | 防什麼 | 在本專案哪裡 | 由誰完成 | 實測 |
|---|---|---|---|---|
| 伺服端驗證 | 繞過前端驗證的輸入 | ViewModel 的 `[Required]`、`[StringLength]` + `ModelState.IsValid` [MS06]；本範例刻意沒有用戶端驗證 | 框架驗證；開發者檢查結果 | HT-07、HT-14、HT-19 |
| 授權檢查 | 修改或刪除別人的留言 | `CanModify`，Edit / Delete 的 GET 與 POST 都檢查；依伺服器查出的資料判斷，不依網址或表單的 id | 開發者（模擬使用者） | HT-10、HT-14、HT-22、HT-25 |
| 防 overposting | 表單多送欄位，例如 `OwnerId` | ViewModel 只有 `Name`、`Content`；Service 只複製這兩個欄位 | 開發者設計 | HT-04、HT-12、HT-13、HT-17 |
| CSRF 防護 | 別的網站偷偷送出 POST | `@Html.AntiForgeryToken()` + `[ValidateAntiForgeryToken]`，AJAX 也要帶 token [MS07] | 框架提供；開發者記得加上 | HT-06、HT-19、HT-22 |
| 輸出編碼 | XSS：留言內容含 HTML 特殊字元 | Razor `@` 輸出預設 HTML 編碼 [MS50]；不使用 `Html.Raw` 輸出使用者內容 | 框架；開發者不要關掉它 | HT-26 |
| 請求驗證 | 含 `<script>` 等標籤樣式的輸入 | ASP.NET 預設開啟，繫結時丟出 HttpRequestValidationException [MS52]；只擋特定樣式，不能取代輸出編碼 | 框架（ASP.NET） | HT-09 |
| 避免 SQL injection | 輸入被當成 SQL 執行 | 透過 EF6 的 LINQ 查詢，不自己串接 SQL 字串；EF6 產生的 SQL 以參數（`@0`、`@p0`）傳值 | EF6；開發者不手寫字串 SQL | HT-13、UT-EF-13 的 SQL 紀錄 |

## 常見誤解

1. **確認頁有檢查授權，POST 就不用再查**：兩個請求互相獨立，攻擊者可以直接送 POST。
2. **用 GET 連結刪除比較方便**：GET 應該安全、沒有副作用；網頁爬蟲或預先載入都可能觸發 GET。[MS05]
3. **前端隱藏「回覆」按鈕就能限制只回覆一層**：使用者可以自己送 HTTP 請求；規則必須在伺服端。
4. **`ParentId` 放在表單隱藏欄位就好**：隱藏欄位可以被修改；本課程由網址中的 `id` 決定父留言，再由伺服器檢查。
5. **`Remove` 之後資料就刪掉了**：只是把狀態設為 Deleted；`SaveChanges` 才送出 DELETE。[MS11]
6. **刪除主留言時，只要 `Remove` 主留言，回覆的處理交給資料庫就好**：結果取決於回覆有沒有被載入：沒載入時資料庫外鍵擋下（UT-EF-10），已載入時回覆被改成主留言（UT-EF-15）。要明確刪除回覆。
7. **有了模擬使用者就是有身分驗證**：身分驗證是確認使用者身分，授權是決定能做什麼 [MS46]；本範例只示範授權，`[Authorize]` 這類 MVC 5 機制也只能依登入狀態與角色限制 Action [MS47]，「只有作者能改」仍要自己比對資料。
8. **`Guestbooks`、`GuestbookFormViewModel`、`CreateReply` 是 MVC 規定的名稱**：都是本課程的命名（AGENTS §7 指定 Guestbooks、GuestbooksController、GuestbookService、GuestbookContext）；只有 `Controller` 結尾、`Views/<Controller 名稱>/` 資料夾等屬於 MVC 5 的慣例（M02）。

## 練習與解析

**練習 1**：如果 POST `Delete` 忘了寫 `CanModify` 檢查，攻擊者需要做什麼才能刪除別人的留言？

> **解析**：只要知道留言的 `Id`（列表頁通常看得到），在自己的瀏覽器中送出 `POST /Guestbooks/Delete/{id}`。CSRF token 他也拿得到（打開任何一個自己的表單頁就有），所以 CSRF 防護擋不住；必須靠授權檢查。CSRF 防的是「別的網站借用你的身分」，授權防的是「你做了不該做的事」。

**練習 2**：`Delete` 的 GET 版與 POST 版參數分別是 `int?` 與 `int`。為什麼 GET 版要用 `int?`？

> **解析**：GET 網址可能沒有 id（`/Guestbooks/Delete`），用 `int?` 可以判斷是 null 並回傳 400，而不是讓繫結失敗。這是 MS05 範例的寫法 [MS05]。此外兩個方法參數型別不同，C# 才允許同名多載。

**練習 3**：使用者對「回覆」再按回覆，送出 `POST /Guestbooks/Reply/12`，而 12 號留言本身的 `ParentId` 是 5。伺服器會怎麼處理？

> **解析**：`Reply` Action 查出 12 號留言，發現 `ParentId != null`，回傳 400（HT-19 實測，資料沒有新增）。就算 Controller 漏了這個檢查，`CreateReply` 也會丟出 `ReplyNotAllowedException`，資料不會寫入（UT-SVC-07）。

**練習 4**：舊寫法的 `Edit([Bind(Include = "Id,Name,Content")] Guestbooks guestbook)` 搭配 `EntityState.Modified`，`OwnerId` 會發生什麼事？

> **解析**：`OwnerId` 不在 Include 清單中，不會從表單繫結，所以是 null（UT-MB-03）。Phase 3 實測發現，事情在更早的地方就停住了：`Guestbooks.OwnerId` 有 `[Required]`，MVC 5 驗證整個模型，`ModelState.IsValid` 是 false（UT-MB-04），所以根本走不到 `EntityState.Modified`，使用者只會一直看到表單重新顯示。若硬是讓它通過，`Modified` 會把所有欄位（包括 null 的 `OwnerId`）放進 UPDATE [MS11]。UT-EF-08 實測的是「Modified 會寫入所有欄位」（以表單送來的 `OwnerId=attacker` 觀察）；「null 的 `OwnerId` 被送進 UPDATE」這個組合本專案沒有實測。改良寫法先 `Find` 再複製欄位，就不會有這些問題。

**練習 5**：把安全檢查清單的六項，各對應到一個「如果沒做會怎樣」的情境。

> **解析（參考）**：沒有伺服端驗證：關掉 JavaScript 送出 1000 字留言。沒有授權：改網址的 id 編輯別人的留言。沒有防 overposting：表單多送 `OwnerId=demo-user-1` 冒充作者。沒有 CSRF 防護：惡意網站用隱藏表單替你刪留言。沒有輸出編碼：留言 `<script>` 在別人瀏覽器執行。字串串接 SQL：名稱欄輸入 `'); DELETE ...`（W02 練習 2）。

## 重點整理

- Guestbook 的 10 步演進：類別 → 封裝 → 組合 → 拆分 → Controller → Model / ViewModel → View → 表單 → EF6 → CRUD 與回覆。
- 每個會修改資料的 Action：POST + CSRF token + 授權檢查 + ModelState（有輸入時）+ PRG。
- 「確認頁」「隱藏按鈕」都是畫面，不是安全機制；規則一律在伺服端檢查。
- `ParentId`、`OwnerId`、`CreatedAt` 由伺服器決定，不從表單來。
- 模擬使用者只用於教學，正式環境使用 ASP.NET Identity / OWIN。

## Phase 3 實作結果

原本列在這裡的實作計畫已完成（詳細紀錄見 reports/phase3-report.md）：

1. `examples/mvc5/Guestbook.Mvc5`：ASP.NET MVC 5.2.9、EntityFramework 6.5.1、.NET Framework 4.8、C# 7.3（`LangVersion` 明確設定）。
2. Code First 為主要實作（P3-D5）；Database First 只做比較說明（[Code First 與 Database First](../data-access/K-code-first-vs-database-first.md)），不宣稱課堂採用哪一種（P3-D7）。
3. 本頁對照表的 9 個 Action 與對應 View 都已實作；連線字串使用 LocalDB + Integrated Security，不放密碼。
4. 以 VS2022（MSBuild 17.14）建置，Razor 由 MvcBuildViews 在建置時編譯；VS2019 未測。
5. 原本標為「SELF，Phase 3 驗證」的行為都已實測：Razor 預設編碼（HT-26）、`Modified` 的 UPDATE 欄位（UT-EF-07、UT-EF-08）、刪除回覆（UT-EF-09～11、UT-EF-15、HT-23）、`TrySkipIisCustomErrors`（HT-19，只在 IIS Express 觀察）、RedirectToAction 的狀態碼 302（HT-03、HT-12、HT-23）。
6. 本頁所有 C# 與 Razor 區塊都與範例檔同步並有建置證據，所以 `code_verified` 為 true。這**不代表**範例可以直接用於正式環境：模擬使用者必須換成真正的身分驗證。

## 延伸與來源

- [MS05] Edit 的 GET / POST、Bind、AntiForgeryToken、GET 不應修改資料。
- [MS06] 驗證屬性與 `ModelState.IsValid`。
- [MS07] CSRF 與 anti-forgery token。
- [MS11] 實體狀態、Add / Remove / Modified 與 `SaveChanges`。
- [MS16] `Find` 的行為。
- [MS19] `RedirectToAction`。
- [MS21] `BindAttribute` 的 Include / Exclude。
- [MS25] SaveChanges 的交易；[MS27] 可為 null 的外鍵與刪除行為；[MS36] 302 重新導向。
- [MS46] 身分驗證與授權的定義；[MS47] MVC 5 的 `AuthorizeAttribute`。
- [MS50] MVC 5.2.9 原始碼（Razor 編碼、篩選器順序）；[MS52] 請求驗證。
- 行為證據：Guestbook.Tests（UT-SVC、UT-EF、UT-MB）與 HTTP 整合測試（HT-01～HT-28），見 reports/evidence/mvc5-latest.log。

## 相關知識頁面

- [M04 Controller 深入](../mvc/M04-controller-deep-dive.md)
- [M06 非同步更新](../mvc/M06-async-update.md)
- [CSRF 與 AntiForgeryToken](../mvc/K-csrf-antiforgery.md)
- [Bind 與 overposting](../mvc/K-bind-overposting.md)
- [PRG 與 RedirectToAction](../mvc/K-prg-redirecttoaction.md)
- [ModelState 與驗證](../mvc/K-modelstate-validation.md)
- [DbContext 與變更追蹤](../data-access/K-dbcontext-change-tracking.md)
- [P02 綜合評量](P02-assessment.md)
