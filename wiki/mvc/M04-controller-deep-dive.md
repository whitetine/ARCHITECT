---
id: M04
kind: lesson
title: Controller 深入
summary: GET 與 POST 兩個 Edit 方法如何分工；Action 參數從哪裡來；Model Binding、ModelState、Bind、CSRF 防護與 PRG（RedirectToAction）如何組成一個安全的表單流程。
tags: [mvc, controller, get, post, model-binding, modelstate, bind, prg, csrf, guestbook]
prerequisites: [M03]
related: [K-model-binding, K-modelstate-validation, K-bind-overposting, K-prg-redirecttoaction, K-csrf-antiforgery, M05, P01]
sources: [MS02, MS05, MS06, MS07, MS11, MS16, MS19, MS21, MS23, MS25, MS29, MS36, MS46, MS47, MS50, MS51, S07, SELF]
version_scope: ASP.NET MVC 5.2 / EF6 / C# 7.3
status: published
updated: 2026-12-09
code_verified: true
---

## 學習目標

1. 說明為什麼 Edit 要分成 GET 與 POST 兩個方法，各自做什麼。
2. 回答：**Action 的參數從哪裡來？Model Binding 為什麼能在 Action 執行前就建立好物件？**
3. 使用 `ModelState.IsValid` 決定「重新顯示表單」或「儲存後重新導向」。
4. 說明 `[Bind(Include = "Name,Content")]` 的作用與限制，並改用 ViewModel 作為輸入邊界。
5. 說明 `[ValidateAntiForgeryToken]` 防的是什麼，以及模擬授權檢查的寫法與限制。
6. 回答：**為什麼修改後常 `RedirectToAction("Index")`？Data、UpdateData、ReplyData 是 MVC 內建名稱嗎？**

## 先修知識

- [M02 請求生命週期](M02-request-lifecycle.md)：Routing、Action、ActionResult。
- [M03 Model 深入](M03-model-deep-dive.md)：Entity、ViewModel、`GuestbookService`。
- [W01 Web 基礎](../web/W01-web-basics.md)：表單以 `name=value` 送出、GET 不應修改資料。
- 本單元會用到 `GuestbookContext`（EF6 的 DbContext），細節在 [D01](../data-access/D01-data-access-ef6.md)；這裡只需要知道 `Find` 會依主鍵查一筆資料、`SaveChanges` 會寫入資料庫。

## 白話解釋

修改一則留言，其實是**兩次**對話：

1. **第一次（GET）**：「我要改第 5 則留言，請給我表單。」伺服器查出第 5 則，把目前內容填進表單回傳。這一步什麼都不改。
2. **第二次（POST）**：「這是我改好的內容。」伺服器檢查內容（驗證）、檢查你有沒有權限（授權）、確認表單真的是從自己的網站送出的（CSRF 防護），都通過才寫入資料庫。最後回覆：「好了，請你去看列表頁。」（重新導向）

框架幫你做了一件很方便的事：把表單的 `Name=...&Content=...` 自動變成 C# 物件交給你（Model Binding）。

## 正式定義

- **HttpGet / HttpPost**：沒有標示的 Action 預設為 HttpGet；`[HttpPost]` 表示只處理 POST。在 GET 方法中修改資料是安全風險，也違反 HTTP 最佳實務。[MS05]
- **Model Binding**：把請求中的值對應到 Action 參數。查詢字串與路由片段會依名稱對應到參數 [MS02]；表單欄位的 `name` 與 Model 屬性同名，model binder 用這些值建立物件 [MS05]。預設的 `DefaultModelBinder` 把瀏覽器請求對應到資料物件，包含建立模型（CreateModel）、繫結屬性（BindProperty）與驗證相關的步驟。[MS23] 詳見 [Model Binding](K-model-binding.md)。
- **ModelState.IsValid**：表示繫結與驗證是否成功；無效時應重新顯示表單與錯誤訊息，有效時才儲存。[MS06] 驗證是在 Model Binding 過程中完成的，`IsValid` 只是讀取結果。[MS50] 詳見 [ModelState 與驗證](K-modelstate-validation.md)。
- **BindAttribute**：`Include` 為允許繫結的屬性名稱（逗號分隔），`Exclude` 為不允許繫結的屬性，`Prefix` 為繫結時使用的前綴；可用於類別或參數。[MS21] 官方教學用它防止 overposting。[MS05]
- **ValidateAntiForgeryToken**：與 View 中的 `@Html.AntiForgeryToken()` 配對，比對 cookie 與表單隱藏欄位中的兩個 token，防止跨站請求偽造（CSRF）；驗證失敗會丟出 `HttpAntiForgeryException`。[MS07] [MS05]
- **RedirectToAction**：回傳 `RedirectToRouteResult`，讓瀏覽器重新導向到指定的 Action。[MS19] 實際回應為 HTTP 302 與 `Location` 標頭。[MS36] [MS50]
- **EntityState.Modified**：把實體標成「已修改」；`SaveChanges` 時**所有**屬性都會送出更新。[MS11]
- **身分驗證與授權**：身分驗證（Authentication）是確認使用者身分的過程；授權（Authorization）是決定使用者是否被允許執行某個動作的過程。[MS46] MVC 5 內建的 `[Authorize]` 屬性只能依「是否登入、使用者名稱、角色」限制整個 Action [MS47]，無法判斷「這一則留言是不是你的」，所以這種**以資料為準的授權**要在 Action 或 Service 中自己檢查。本課程不引入 ASP.NET Identity，以「模擬目前使用者」示範授權檢查（決策 D9）。**模擬方案不可用於正式環境，正式環境應使用 ASP.NET Identity / OWIN 等機制。**

## 為何需要

表單是 Web 應用程式最主要的攻擊面。只寫「能動」的 POST Edit，會留下這些問題：

| 問題 | 後果 | 本單元的對策 |
|---|---|---|
| 不檢查輸入 | 空白或超長內容寫進資料庫 | DataAnnotations + `ModelState.IsValid` |
| 繫結所有欄位 | 惡意使用者多送 `OwnerId` 等欄位（overposting） | ViewModel（或 `Bind(Include=...)`） |
| 不檢查擁有者 | 任何人都能改別人的留言 | 授權檢查（模擬） |
| 不驗證來源 | 其他網站誘導使用者送出表單（CSRF） | `[ValidateAntiForgeryToken]` |
| POST 後直接回傳頁面 | 重新整理時瀏覽器重送 POST | PRG：`RedirectToAction` |

## 範例：Guestbook 演進第 8 步：表單、Model Binding 與 Edit

```csharp src=examples/mvc5/Guestbook.Mvc5/Infrastructure/SimulatedCurrentUser.cs#SimulatedCurrentUser
// 自製範例：Infrastructure/SimulatedCurrentUser.cs
// 【模擬方案，不可用於正式環境】這裡沒有任何登入機制，只是假裝目前使用者是固定的 ID，
// 用來示範「授權檢查」該寫在哪裡。正式環境應使用 ASP.NET Identity / OWIN。
// 這個值只存在伺服器端程式中：表單欄位、Query String、Cookie 都無法改變它。
public static class SimulatedCurrentUser
{
    public const string UserId = "demo-user-1";
}
```

`GuestbooksController` 的建構方式、Create 與 Edit（完整檔案：examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs；`Dispose` 在 D01 說明）：

```csharp src=examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-ctor
private readonly GuestbookContext _db = new GuestbookContext();  // 每個請求建立一個 Controller，也就一個 context
private readonly GuestbookService _service;

public GuestbooksController()
{
    _service = new GuestbookService(_db);   // 組合：Controller 有一個 Service，Service 有一個 context
}
```

```csharp src=examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Create
// GET /Guestbooks/Create：顯示空白表單
public ActionResult Create()
{
    return View(new GuestbookFormViewModel());
}

// POST /Guestbooks/Create：接收表單
[HttpPost]
[ValidateAntiForgeryToken]
public ActionResult Create(GuestbookFormViewModel input)
{
    if (!ModelState.IsValid)
    {
        return View(input);                       // 帶著使用者輸入與錯誤訊息，重新顯示表單
    }
    _service.Create(input, SimulatedCurrentUser.UserId);
    return RedirectToAction("Index");             // PRG
}
```

```csharp src=examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Edit
// GET /Guestbooks/Edit/5：讀取既有資料，填入表單（不修改任何資料）
public ActionResult Edit(int? id)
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
    var input = new GuestbookFormViewModel { Name = entry.Name, Content = entry.Content };
    return View(input);
}

// POST /Guestbooks/Edit/5：接收表單、授權、驗證、更新、重新導向
[HttpPost]
[ValidateAntiForgeryToken]
public ActionResult Edit(int id, GuestbookFormViewModel input)
{
    Guestbooks entry = _service.Find(id);
    if (entry == null)
    {
        return HttpNotFound();
    }
    if (!_service.CanModify(entry, SimulatedCurrentUser.UserId))
    {
        return new HttpStatusCodeResult(HttpStatusCode.Forbidden);
    }
    if (!ModelState.IsValid)
    {
        return View(input);
    }
    _service.Update(entry, input);                 // 只改 Name、Content、UpdatedAt，再 SaveChanges
    return RedirectToAction("Index");
}
```

```csharp src=examples/mvc5/Guestbook.Mvc5/Services/GuestbookService.cs#Service-Find-CanModify-Update
public Guestbooks Find(int id)
{
    return _db.Guestbooks.Find(id);     // 依主鍵查詢；找不到回傳 null [MS16]
}

public bool CanModify(Guestbooks entry, string currentUserId)
{
    return entry.OwnerId == currentUserId;   // 授權規則：只有留言者本人可以修改（模擬使用者）
}

public void Update(Guestbooks entry, GuestbookFormViewModel input)
{
    entry.Name = input.Name;            // entry 由同一個 context 查出，已被追蹤
    entry.Content = input.Content;      // 修改屬性 → SaveChanges 時 EF6 偵測到變更
    entry.UpdatedAt = DateTime.Now;
    _db.SaveChanges();                  // UPDATE 只包含有變更的欄位（UT-EF-07、HT-13 的 SQL 紀錄）
}
```

Edit 的 View（Razor 語法見 M05）：

```cshtml src=examples/mvc5/Guestbook.Mvc5/Views/Guestbooks/Edit.cshtml#View-Edit
@model GuestbookFormViewModel
@{
    ViewBag.Title = "編輯留言";
}
<h1>編輯留言</h1>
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
    <button type="submit">儲存</button>
}
<p>@Html.ActionLink("回列表", "Index")</p>
```

## 逐步解說

### 第一次請求：`GET /Guestbooks/Edit/5`

1. **框架**：路由取出 `id = "5"`；這是 GET，選中沒有 `[HttpPost]` 的 `Edit(int? id)`。[MS05]
2. **框架**：model binder 把 `"5"` 轉成 `int?` 的 5，作為參數傳入。
3. **開發者**：`_service.Find(5)` 透過 EF6 查詢資料庫，得到 `Guestbooks` 實體（或 null）。
4. **開發者**：檢查是否存在、是否為本人的留言（模擬授權）。
5. **開發者**：把 Entity 的 `Name`、`Content` 複製到 ViewModel，`return View(input)`。
6. **框架 + View**：`Html.BeginForm()` 產生 `method="post"`、`action` 為目前網址 `/Guestbooks/Edit/5` 的表單 [MS05]；`TextBoxFor(m => m.Name)` 產生 `name="Name"` 的欄位並填入目前值；`AntiForgeryToken()` 產生名為 `__RequestVerificationToken` 的隱藏欄位，並設定對應的 cookie。[MS05] [MS07]

### 第二次請求：`POST /Guestbooks/Edit/5`

body：`__RequestVerificationToken=...&Name=小明&Content=改過的內容`

1. **框架**：這是 POST，選中 `[HttpPost] Edit(int id, GuestbookFormViewModel input)`。同名的兩個方法靠參數不同（C# 多載）與 `[HttpPost]` 區分：標有選擇器屬性且符合本次請求的方法優先。[MS50]
2. **框架**：`[ValidateAntiForgeryToken]` 比對 cookie 中的 token 與表單隱藏欄位的 token，不符就丟出例外，**Action 根本不會執行**。[MS07] 它是授權篩選器，在 Model Binding **之前**執行。[MS50] 實測：沒有 token 的 POST 回應 500，資料沒有改變（HT-06、HT-22）。
3. **框架（Model Binding）**：
   - `id`：從路由片段取得 5（若表單也有名為 `Id` 的欄位，表單的值優先，見下方「常見疑問」）。
   - `input`：建立一個 `GuestbookFormViewModel` 物件（CreateModel），再依屬性名稱從表單找 `Name`、`Content` 的值設定進去（BindProperty）。[MS23] 表單中的 `__RequestVerificationToken` 沒有對應的屬性，會被忽略。
   - 依 `[Required]`、`[StringLength]` 檢查，把錯誤記錄在 `ModelState`。這一步在繫結過程中完成（`DefaultModelBinder.OnModelUpdated`）[MS50]；直接呼叫 DefaultModelBinder 的測試證實，Action 執行前 ModelState 已含錯誤（UT-MB-02）。
4. **開發者**：查出實體、做授權檢查。（先查再驗證，是為了讓「不存在」「無權限」的請求不會看到表單。）
5. **開發者**：`ModelState.IsValid` 為 false → `return View(input)`：表單帶著使用者剛輸入的內容與錯誤訊息重新顯示，**沒有寫入資料庫**。[MS06]
6. **開發者**：為 true → `_service.Update(...)` 修改被追蹤的實體並 `SaveChanges`。**EF6**：偵測到 `Name`、`Content`、`UpdatedAt` 有變更，在一個交易中送出只含這三個欄位的 UPDATE。[MS25]
7. **開發者**：`return RedirectToAction("Index")` 回傳 `RedirectToRouteResult`。[MS19]
8. **框架**：執行 `RedirectToRouteResult`，回應 HTTP 302，`Location: /`（examples/mvc5 的預設路由就是 Guestbooks / Index，所以網址是 `/`）。
9. **瀏覽器**：收到重新導向回應後，**自己**對 `/` 送出新的 GET 請求，看到更新後的列表。

### 實際執行紀錄（Phase 3）

以下節錄自 examples/mvc5 在 IIS Express 上的實際紀錄（reports/evidence/mvc5-flow-get-edit.log、mvc5-flow-post-edit.log）。紀錄由教學用的 `FlowLog`（`Global.asax` 與全域篩選器 `FlowLogFilter`）以及 EF6 的 `DatabaseLogFormatter` [MS29] 產生，預設關閉，只在 HTTP 測試時開啟。時間戳記與冗長的 SQL 欄位清單已省略。

```text
[瀏覽器 → 伺服器] GET /Guestbooks/Edit/2
[MVC 框架] 已選擇 Action Guestbooks.Edit（GET），Model Binding 完成：id=2；ModelState.IsValid=True
[EF6] SELECT TOP (2) ... FROM [dbo].[Guestbooks] AS [Extent1] WHERE [Extent1].[Id] = @p0   （-- p0: '2'）
[MVC 框架] Action 回傳 ViewResult
[MVC 框架] 開始執行結果 ViewResult（View 名稱：依 Action 名稱）
[MVC 框架] 結果執行完畢（Razor 已產生 HTML，或已設定重新導向）
[伺服器 → 瀏覽器] HTTP 200
```

```text
[瀏覽器 → 伺服器] POST /Guestbooks/Edit/2
[MVC 框架] 已選擇 Action Guestbooks.Edit（POST），Model Binding 完成：id=2, input=GuestbookFormViewModel{Name=改過的名字, Content=改過的內容}；ModelState.IsValid=True
[EF6] SELECT TOP (2) ... WHERE [Extent1].[Id] = @p0        ← _service.Find(id)
[EF6] Started transaction
[EF6] UPDATE [dbo].[Guestbooks] SET [Name] = @0, [Content] = @1, [UpdatedAt] = @2 WHERE ([Id] = @3)
[EF6] Committed transaction
[MVC 框架] Action 回傳 RedirectToRouteResult
[伺服器 → 瀏覽器] HTTP 302，Location: /
```

對照上面的步驟，分清楚誰做了什麼：

| 角色 | 在紀錄中的行為 |
|---|---|
| 瀏覽器 | 送出 GET / POST；收到 302 後自己再送 `GET /`（下一個請求，不在這段紀錄中；HTTP 測試 HT-05 驗證） |
| MVC 框架 | 路由、選擇 Action、AntiForgery 檢查、Model Binding 與驗證、執行 ViewResult（Razor）或 RedirectToRouteResult |
| 開發者的程式 | `Edit` 方法本體：`Find`、`CanModify`、`ModelState.IsValid` 判斷、`Update`、`RedirectToAction` |
| EF6 | 把 `Find` 翻譯成 SELECT；`SaveChanges` 時偵測變更、開交易、送出 UPDATE、提交 |

**紀錄與真實流程的差異**：

- 「Model Binding 完成」那一行是在 Action 執行**前一刻**（action filter 的 `OnActionExecuting`）寫的，路由比對、AntiForgery 檢查與繫結本身沒有各自的紀錄行。
- Razor 產生 HTML 發生在「開始執行結果」與「結果執行完畢」之間，沒有更細的紀錄。
- `SELECT TOP (2)` 是 EF6 對 `Find` 產生的 SQL（取兩筆是為了確認主鍵只對應一筆），不是開發者寫的。
- 上面兩張圖是單一請求；PRG 的第二個請求（瀏覽器自動送出的 GET）是另一筆紀錄。

## 常見疑問

### Action 的參數從哪裡來？

由框架的 model binder 依**參數名稱**從請求中找值：路由片段（`{id}`）、查詢字串（`?keyword=...`）[MS02]、表單欄位（POST body 的 `name=value`）[MS05]。參數是複雜型別（例如 `GuestbookFormViewModel`）時，model binder 會用它的屬性名稱去找值。[MS23] 名稱比對不分大小寫。[MS02]

### Model Binding 為什麼能在 Action 執行前建立物件？

因為呼叫 Action 的不是你，而是框架。框架在呼叫 Action 之前，必須先準備好每一個參數的值；對複雜型別，DefaultModelBinder 會先建立物件（CreateModel，以 `Activator.CreateInstance` 呼叫無參數建構式），再逐一繫結請求中**有出現**的屬性（BindProperty），最後在 `OnModelUpdated` 驗證整個模型並把錯誤寫入 ModelState。[MS23] [MS50] 執行順序依 MVC 5.2.9 原始碼確認；繫結與驗證的結果另以直接呼叫 DefaultModelBinder 的測試驗證（UT-MB-01、UT-MB-02）。

### 表單裡的 `Id` 欄位會蓋過網址中的 id 嗎？

會。MVC 5 預設依序向「表單 → 路由值 → 查詢字串」找值，先找到的優先。[MS51] Phase 3 的 HTTP 測試送出 `POST /Guestbooks/Edit/2`，表單另外夾帶 `Id=1`：流程紀錄顯示 Action 收到的是 `id=1`（HT-25）。

本範例不會因此出事，因為授權檢查是用**實際繫結到的 id** 查出資料再判斷擁有者：別人的留言一律 403，資料沒有改變。這也說明了為什麼**授權一定要依伺服器查出的資料判斷**，不能假設 id 一定來自網址。表單（ViewModel）本身沒有 `Id` 欄位，正常使用時不會發生這種情況。

### 為什麼 GET Edit 與 POST Edit 是不同方法？

它們處理的是兩個不同的 HTTP 請求，職責也不同：GET 只讀取並顯示表單（不可修改資料）[MS05]；POST 接收、驗證、授權、儲存。C# 允許同名方法以不同參數多載（O02），MVC 再以 `[HttpPost]` 決定哪個方法處理 POST。

### 為什麼修改後常 `RedirectToAction("Index")`？

這是 Post/Redirect/Get（PRG）模式：POST 成功後不直接回傳頁面，而是回應 302，叫瀏覽器重新 GET 一次列表頁（HT-03、HT-12 實測）。這樣使用者按重新整理時，重送的是無害的 GET，而不是再送一次 POST（BT-06 以真實瀏覽器實測：重新整理只送出 `GET /`，資料筆數不變）。`RedirectToAction` 不會在伺服器內直接執行 `Index`，它回傳的是「重新導向」的結果。[MS19] 詳見 [RedirectToAction 與 PRG](K-prg-redirecttoaction.md)。

### Data、UpdateData、ReplyData 是 MVC 內建名稱嗎？

不是。本專案核對過的 MVC 5 官方文件（路由、Controller、BindAttribute、DefaultModelBinder 等）中沒有這些型別或方法；在 MVC 5 中，Action 只是 Controller 的公開方法 [MS02]，ViewModel 只是普通類別，名稱都由開發者決定。如果在課堂或其他專案看到 `UpdateData(...)` 這類 Action、或 `ReplyData` 這類類別，它們是**該專案的命名**。框架真正在意的是：

- URL 中的 Action 名稱要對應到方法名稱（例如 `/Guestbooks/UpdateData`）。
- 表單欄位的 `name` 要對應到參數或屬性名稱。

（說明：課堂教材 S05 目前無法取得，本頁沒有斷言課堂使用了哪些名稱。）

## 課堂常見寫法與改良寫法

官方入門教學（Movie 範例）的 POST Create / Edit 直接繫結 Entity，並用 `[Bind(Include = ...)]` 限制欄位；Edit 再以 `EntityState.Modified` 更新。[MS05] [MS11] 這種寫法在 Movie 範例中可行，套用到有 `OwnerId`、`CreatedAt`、`ParentId` 的 Guestbook 卻會出問題。Phase 3 用 MVC 5.2.9 的 DefaultModelBinder 與 EF6 實際測試，結果比原本預期的更值得注意：

1. `Bind(Include = ...)` **確實**擋下表單多送的 `OwnerId`（UT-MB-03）。
2. 但 `Guestbooks.OwnerId` 有 `[Required]`，而 MVC 5 繫結後會驗證**整個模型**（包括被 Bind 排除的屬性），所以在本案例中 `ModelState.IsValid` 一定是 false（UT-MB-04、UT-MB-05）。套用到 Guestbook 時，`if (ModelState.IsValid)` 永遠不成立，表單只會一直重新顯示。
3. `EntityState.Modified` 會把**所有**欄位放進 UPDATE [MS11]：UT-EF-08 把表單繫結出的實體（含 `OwnerId=attacker`）直接設為 Modified，資料庫的 `OwnerId` 真的被改成 attacker。就算用 Bind 擋下 `OwnerId`，沒繫結的欄位也會帶著 null、`0001-01-01` 被送進 UPDATE（這個組合本專案沒有實測）。
4. 沒有授權檢查：任何人都能改任何一則留言。

> **結論的適用範圍**：上面的結果來自本案例的特定條件，以 MVC 5.2.9 的 `DefaultModelBinder` 與 EF6 6.5.1 實測：（1）`Guestbooks.OwnerId` 標有 `[Required]`；（2）`OwnerId` 不在 `Bind(Include)` 清單中；（3）專案沒有自訂 Model Binder 或驗證提供者。它**不代表**所有使用 `Bind(Include)` 的 MVC 專案都無法運作：被排除的屬性若沒有 `[Required]` 等驗證屬性（例如官方 Movie 範例），`ModelState.IsValid` 可以是 true，Bind 加上 `EntityState.Modified` 也能把資料存進去，只是未繫結的欄位會以 null 或預設值放進 UPDATE [MS11]（這個組合本專案沒有實測）。要判斷其他專案是否會遇到同樣的問題，需要檢查該專案的模型驗證屬性與更新方式。

完整的對照程式碼、測試結果與 ViewModel 寫法的比較，見 [Bind 與 overposting](K-bind-overposting.md)。本課程主線改用 ViewModel 作為輸入邊界：它**只有** `Name`、`Content` 兩個屬性，沒有可以被 overposting 的欄位；Edit 時先查出實體、只改允許的欄位，EF6 只更新有變動的欄位。

## 常見誤解

1. **「Model Binding 會去資料庫查資料。」** 不會。它只把請求中的值轉成物件；查資料庫的是開發者呼叫的 `Find`。（流程紀錄中，第一筆 SQL 出現在 Model Binding 完成**之後**。）
2. **「`RedirectToAction("Index")` 就是呼叫 `Index()` 方法。」** 不是。它回傳重新導向結果，由瀏覽器送出新請求。[MS19]
3. **「ModelState 無效時，資料已經存進去了。」** 只要在 `IsValid` 為 false 時不呼叫 `SaveChanges`，資料庫就不會改變。
4. **「有用戶端驗證（jQuery Validation）就夠了。」** 驗證在用戶端與伺服端都會執行 [MS06]，但攻擊者可以略過瀏覽器直接送請求，伺服端驗證一定要有。[S07] examples/mvc5 刻意沒有啟用用戶端驗證（Web.config 的 `ClientValidationEnabled=false`），HTTP 測試直接送出空白與超長內容，由伺服端擋下（HT-07）。
5. **「加了 `[ValidateAntiForgeryToken]` 就安全了。」** CSRF 防護不防 XSS；官方文件指出成功的 XSS 攻擊會破壞 CSRF 防禦。[MS07] 輸出編碼（M05）、授權檢查同樣必要。
6. **「Bind 是防 overposting 的唯一方法。」** ViewModel 是另一種（本課程採用的）做法，兩者可以並用。
7. **「用了 Bind 排除某個屬性，那個屬性就不會被驗證。」** 不對。MVC 5 會驗證整個模型，被排除的 `[Required]` 屬性仍然會產生錯誤（UT-MB-04）。[MS50]
8. **「`[Authorize]` 可以檢查『只有作者能修改』。」** 不行。`[Authorize]` 只能依登入狀態、使用者與角色限制 Action [MS47]；「這筆資料是不是你的」要在程式中比對擁有者。

## 練習與解析

**練習 1**：使用者在 POST Edit 表單把內容清空後送出，請依序說明會發生什麼，最後使用者看到什麼？

> **解析**：通過 CSRF 檢查 → 繫結時 `Content` 為空，`[Required]` 在 ModelState 記錄錯誤 → 查出實體、授權通過 → `ModelState.IsValid` 為 false → `return View(input)`：顯示原本的表單，名稱欄保留使用者輸入的值，內容欄下方出現「請輸入留言內容」。資料庫沒有改變。（HT-14 以名稱空白實測：回應 200、顯示「請輸入名稱」、資料未更新。）

**練習 2**：攻擊者用工具送出 `POST /Guestbooks/Edit/5`，body 為 `Name=x&Content=y&OwnerId=attacker`（並帶有有效的 token）。主範例會把 `OwnerId` 改掉嗎？

> **解析**：不會。`GuestbookFormViewModel` 沒有 `OwnerId` 屬性，這個值沒有地方可以繫結；`Update` 也只設定 `Name`、`Content`、`UpdatedAt`。另外，若第 5 則不屬於模擬使用者，授權檢查會先回傳 403。（HT-12 實測：表單夾帶 `OwnerId=demo-user-2`、`CreatedAt=2000-01-01`，資料庫中兩者都沒變，SQL 的 UPDATE 也只有三個欄位，HT-13。）

**練習 3**：把 POST Edit 最後一行改成 `return View("Index", _service.ListForUser(SimulatedCurrentUser.UserId));` 有什麼問題？

> **解析**：畫面看起來一樣，但瀏覽器的網址仍是 `/Guestbooks/Edit/5`，而且最後一個請求是 POST。使用者按重新整理，瀏覽器會再送出 POST（一般瀏覽器會先詢問是否重送），重送就再執行一次更新（BT-07 以 Create 的驗證失敗頁實測重新整理送出 POST）。改用 `RedirectToAction` 可避免這個問題（PRG）。

**練習 4**：`[HttpPost] public ActionResult Delete(int id)` 需要加上哪些檢查？

> **解析**：`[ValidateAntiForgeryToken]`（CSRF）、確認資料存在（`HttpNotFound`）、授權檢查（只有本人能刪）；完成後 `RedirectToAction("Index")`。刪除必須用 POST，不能用 GET 連結。[MS05]

## 重點整理

- Edit 分成 GET（讀取並顯示表單，不改資料）與 POST（驗證、授權、儲存、重新導向）。
- Action 參數由 model binder 依名稱從路由、查詢字串、表單取得；複雜型別會先建立物件再繫結屬性。[MS23]
- `ModelState.IsValid` 為 false 時重新顯示表單，不寫入資料庫。[MS06]
- 防 overposting：`Bind(Include=...)` 或（本課程主線）ViewModel；`EntityState.Modified` 會更新所有欄位，要小心使用。[MS11]
- `@Html.AntiForgeryToken()` + `[ValidateAntiForgeryToken]` 防 CSRF。[MS07]
- 成功後 `RedirectToAction`（PRG）；它回傳重新導向結果，不是直接呼叫另一個 Action。[MS19]
- 授權檢查使用模擬使用者，**不可用於正式環境**。

## 延伸與來源

- [MS05] GET / POST Edit、Bind、AntiForgeryToken、BeginForm、GET 不應修改資料。
- [MS06] DataAnnotations 與 `ModelState.IsValid`。
- [MS07] CSRF 攻擊與 MVC 的 token 機制。
- [MS11] `EntityState.Modified` 會標記所有屬性。
- [MS16] `Find` 的行為。
- [MS19] `RedirectToAction`；[MS21] `BindAttribute`；[MS23] `DefaultModelBinder`。
- [MS02] 參數依名稱繫結、不分大小寫。
- [MS25] SaveChanges 的交易；[MS29] EF6 的 SQL 紀錄（DatabaseLogFormatter）；[MS36] Redirect 的 302。
- [MS46] 身分驗證與授權的定義（取自 ASP.NET Web API 2 文件，概念與 MVC 5 共通）；[MS47] MVC 5 的 `AuthorizeAttribute`。
- [MS50] ASP.NET MVC 5.2.9 原始碼：Action 選擇、篩選器與繫結的順序、DefaultModelBinder 的建立物件、繫結與驗證。
- [MS51] value provider 的優先順序。
- 本頁程式碼與 examples/mvc5 同步；行為證據：Guestbook.Tests（UT-MB-01～05、UT-EF-07、UT-EF-08）與 HTTP 整合測試（HT-03～HT-15、HT-25、HT-27），見 reports/evidence/mvc5-latest.log。
- [S07] 永遠不要信任使用者輸入。
- 授權示範依決策 D9：不引入 ASP.NET Identity；正式環境應使用 ASP.NET Identity / OWIN。

## 相關知識頁面

- [Model Binding](K-model-binding.md)
- [ModelState 與驗證](K-modelstate-validation.md)
- [Bind 與 overposting](K-bind-overposting.md)
- [RedirectToAction 與 PRG](K-prg-redirecttoaction.md)
- [CSRF 與 AntiForgeryToken](K-csrf-antiforgery.md)
- 下一單元：[M05 View 深入](M05-view-deep-dive.md)
- 完整 CRUD 與回覆：[P01 留言板實作](../practice/P01-guestbook.md)
