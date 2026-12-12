---
id: P02
kind: lesson
title: 綜合評量
summary: 以 Guestbook 為情境的綜合練習：追蹤一次請求的資料流、找出程式碼中的錯誤、把混雜的 Action 重構成分層寫法，以及判斷架構情境題。每題附參考解答與對應單元。
tags: [practice, assessment, guestbook, data-flow, debugging, refactoring]
prerequisites: [P01, M06, C01]
related: [M02, M04, D01, K-mvc-vs-three-tier, K-partialview-ajax, K-prg-redirecttoaction]
sources: [MS05, MS07, MS11, MS16, MS18, MS19, MS20, MS22, MS35, MS36, MS50, MS51, SELF]
version_scope: ASP.NET MVC 5.2 / .NET Framework 4.8 / Entity Framework 6；C# 7.3
status: published
updated: 2026-12-09
---

## 學習目標

1. 能從「瀏覽器送出請求」一路追蹤到「回應送回瀏覽器」，說出每一步由框架或開發者完成。
2. 能在程式碼中找出常見錯誤：GET 修改資料、缺少授權、overposting、忘記 `SaveChanges`、版本混用。
3. 能把混雜的 Action 重構成 Controller → Service → Context 的分層寫法。
4. 能用 OOP 與架構概念判斷情境題，並說明理由。

## 先修知識

- [P01 留言板實作](P01-guestbook.md)：完整的 CRUD 與安全清單。
- [M06 非同步更新](../mvc/M06-async-update.md)：AJAX 與 Partial View。
- [C01 架構比較](../comparisons/C01-architecture-comparison.md)：MVC 與三層式架構、版本差異。

## 白話解釋

前面的單元是「學會每一種工具」；這一課是「拿到一台故障的機器，自己找出哪裡壞了、怎麼修」。題目不考背誦，而是考你能不能把觀念用在沒看過的程式碼上。

建議作答方式：先遮住解析，自己寫下答案（包含理由），再對照。答錯的題目，回到「對應單元」重讀。

> 比喻的限制：真實的除錯還需要執行程式、看錯誤訊息與記錄；本頁的題目都是「讀程式碼」。題目用的錯誤程式碼是示意片段，沒有實際執行；參考解答中的行為判斷則盡量對應到 examples/mvc5 的測試（標示 UT-、HT- 編號）。

## 正式定義

本頁使用四種題型（自撰分類）：

| 題型 | 考什麼 | 作答重點 |
|---|---|---|
| 追蹤資料流 | 請求如何在各元件間流動 | 物件在哪裡建立、資料從哪裡來、誰呼叫誰、何時寫入資料庫 |
| 找錯 | 辨識錯誤與風險 | 指出錯在哪、會造成什麼後果、怎麼改 |
| 重構 | 職責分配 | 改寫後每個類別只做一件事，行為不變 |
| 情境題 | 概念判斷 | 先下結論，再說理由與適用範圍 |

## 為何需要

1. **檢查理解，而不是記憶**：能背出「PRG」不代表看得懂沒有 PRG 的程式會發生什麼。
2. **串起各單元**：一題通常同時用到 OOP、HTTP、MVC、EF6 的觀念。
3. **為實作做準備**：examples/mvc5 的測試中，這些錯誤的後果都實際觀察過（例如漏刪回覆、繞過確認頁直接 POST）。

## 範例：本頁題目使用的程式碼

以下程式碼**故意含有錯誤**，用於找錯與重構題（示意片段，沒有收錄在 examples 中，未單獨編譯）：

```csharp sketch antipattern
// 自製範例：有問題的 Controller（題目用，不要照抄）
public class GuestbooksController : Controller
{
    private GuestbookContext db = new GuestbookContext();

    // (A)
    public ActionResult Delete(int id)
    {
        var g = db.Guestbooks.Find(id);
        db.Guestbooks.Remove(g);
        db.SaveChanges();
        return RedirectToAction("Index");
    }

    // (B)
    [HttpPost]
    public ActionResult Create(Guestbooks guestbook)
    {
        if (guestbook.Content.Length > 500)
        {
            ViewBag.Error = "內容太長";
            return View(guestbook);
        }
        guestbook.CreatedAt = DateTime.Now;
        db.Guestbooks.Add(guestbook);
        db.SaveChanges();
        return View("Index", db.Guestbooks.ToList());
    }

    // (C)
    [HttpPost]
    [ValidateAntiForgeryToken]
    public ActionResult Edit(int id, GuestbookFormViewModel input)
    {
        var entry = db.Guestbooks.Find(id);
        entry.Name = input.Name;
        entry.Content = input.Content;
        return RedirectToAction("Index");
    }
}
```

## 逐步解說

### 第一部分：追蹤資料流

**題 1-1**：使用者在編輯頁按下「儲存」，送出 `POST /Guestbooks/Edit/5`（表單欄位 `Name`、`Content`、`__RequestVerificationToken`）。請用 P01 的改良寫法，依序寫出從請求到瀏覽器看到列表頁的每一步，並標示「框架」或「開發者」。

> **參考解答**：
> 1. 路由比對 `{controller}/{action}/{id}`，選出 `GuestbooksController.Edit`；`[HttpPost]` 讓 POST 版被選中（框架，M02）。
> 2. 框架建立新的 `GuestbooksController`（MVC 5 預設以無參數建構式建立 [MS50]）；欄位初始設定式 `new GuestbookContext()` 與建構式中的 `new GuestbookService(_db)` 由開發者的程式碼建立物件。
> 3. `[ValidateAntiForgeryToken]` 比對 cookie 與表單中的 token，不符就丟出例外 [MS07]（框架）。它是授權篩選器，在 Model Binding 之前執行 [MS50]。
> 4. Model Binding：路由值 `5` → `id`（表單沒有 `Id` 欄位；若有，表單的值優先 [MS51]）；表單 `Name`、`Content` → 新建立的 `GuestbookFormViewModel`；同時依驗證屬性更新 ModelState（框架，M04）。
> 5. Action 執行：`_service.Find(5)` → EF6 先查 context、再查資料庫 [MS16]；檢查 null、授權、`ModelState.IsValid`（開發者）。
> 6. `_service.Update(entry, input)`：修改被追蹤實體的屬性 → `SaveChanges` 偵測變更並送出 UPDATE [MS11]（開發者呼叫；EF6 執行）。
> 7. `RedirectToAction("Index")` 回傳 `RedirectToRouteResult` [MS19]；框架執行它，回應 HTTP 302、`Location: /` [MS36]（開發者選擇；框架執行）。
> 8. 請求結束，框架呼叫 Controller 的 `Dispose`，釋放 context。
> 9. 瀏覽器自動送出 `GET /`，`Index` 查詢列表、回傳 View，Razor 產生 HTML（新的請求、新的 Controller）。
>
> 對照：examples/mvc5 的流程紀錄（reports/evidence/mvc5-flow-post-edit.log，節錄見 M04）記錄了第 4～7 步實際發生的順序與 SQL。

**題 1-2**：在題 1-1 中，`entry.Name = input.Name;` 執行完的那一刻，資料庫裡的 Name 改變了嗎？什麼時候才改變？

> **參考解答**：還沒有。這時只有記憶體中的物件改變，context 會在 `SaveChanges` 時偵測到變更並送出 UPDATE [MS11]。追蹤不等於寫入（D01；UT-EF-16 實測：沒有 `SaveChanges` 時資料庫不變）。

**題 1-3**：M06 的 AJAX 回覆成功後，瀏覽器收到的回應內容是什麼？是誰把它放進頁面？

> **參考解答**：收到的是 `_ReplyItem` Partial View 產生的 HTML 片段（沒有 Layout）[MS20]（HT-16 實測：回應中沒有 `<html>`）。把它插入頁面的是開發者寫的 JavaScript（`insertAdjacentHTML`）；Partial View 本身不會發請求，也不會更新畫面（K-partialview-ajax）。

### 第二部分：找錯

**題 2-1**：找出範例中 (A) `Delete` 的所有問題。

> **參考解答**：
> 1. **GET 會刪除資料**：沒有 `[HttpPost]` 等選擇器屬性，這個 Action 接受任何 HTTP 方法，包括 GET [MS50]。只要點一個連結、或爬蟲預先載入網址，資料就被刪除。GET 應該安全、沒有副作用 [MS05]。
> 2. **沒有 CSRF 防護**：沒有 `[ValidateAntiForgeryToken]`；別的網站放一張 `<img src="/Guestbooks/Delete/5">` 就能觸發（因為是 GET）。[MS07]
> 3. **沒有授權檢查**：任何人都能刪任何留言。
> 4. **沒有處理找不到**：`Find` 找不到時回傳 null [MS16]，`Remove(null)` 丟出 ArgumentNullException（UT-EF-17），使用者看到錯誤頁；應回傳 `HttpNotFound()`。
> 5. **沒有處理回覆**：要刪的是有回覆的主留言時，回覆沒有被載入，EF6 只送出主留言的 DELETE，被資料庫外鍵（NO ACTION）擋下，`SaveChanges` 丟出例外（UT-EF-10）。如果回覆剛好已被載入，結果更糟：回覆的 `ParentId` 被改成 null，變成主留言（UT-EF-15）。P01 的設計是明確刪除回覆。

**題 2-2**：找出 (B) `Create` 的問題。

> **參考解答**：
> 1. **直接繫結 Entity，可能 overposting**：表單多送 `OwnerId`、`ParentId` 就會被繫結並寫入（K-bind-overposting；UT-EF-08 示範了 `OwnerId=attacker` 被寫進資料庫）。
> 2. **手寫驗證取代驗證屬性與 ModelState**：只檢查長度；`Content` 為 null 時 `.Length` 會丟出例外；Name 沒有檢查。應該用驗證屬性 + `ModelState.IsValid`（M04）。
> 3. **成功後直接 `return View("Index", ...)`，沒有 PRG**：網址停在 POST 的網址，使用者重新整理時瀏覽器會再送出 POST，就新增重複留言（K-prg-redirecttoaction；BT-07 實測重新整理送出的是 POST，一般瀏覽器會先詢問是否重送，headless 測試無法觀察這個提示）。另外，`db.Guestbooks.ToList()` 把整張表（包括回覆）都載入記憶體交給 View（D01 練習 3）。
> 4. **沒有 CSRF 防護**：缺少 `[ValidateAntiForgeryToken]`。
> 5. **沒有設定 `OwnerId`**：`Guestbooks.OwnerId` 有 `[Required]`。這個 Action 沒有檢查 `ModelState`，但 EF6 在 `SaveChanges` 時會再驗證一次，丟出 DbEntityValidationException [MS35]（與 UT-EF-12 同一機制），使用者看到錯誤頁。反過來，若攻擊者自己在表單送了 `OwnerId`，就能冒充作者（第 1 點）。
> 6. **Controller 直接存取 DbContext**：小專案可以接受，但違反本課程 Controller → Service → Context 的設計（C01）。

**題 2-3**：(C) `Edit` 送出後，回到列表頁，留言內容有沒有改變？還有什麼問題？

> **參考解答**：沒有改變，因為沒有呼叫 `SaveChanges`，修改只留在這次請求的 context 中，請求結束就消失了 [MS11]（UT-EF-16 以同樣的寫法實測）。其他問題：沒有檢查 `entry` 是否為 null、沒有授權檢查、沒有檢查 `ModelState.IsValid`。

**題 2-4**：同學把網路上找到的程式碼貼進 MVC 5 專案：

```csharp core
public class GuestbooksController : Controller
{
    private readonly GuestbookService _service;

    public GuestbooksController(GuestbookService service)   // 由 DI 容器提供
    {
        _service = service;
    }

    public IActionResult Index()
    {
        return View(_service.ListForUser("demo-user-1"));
    }
}
```

> **參考解答**：這是 ASP.NET Core MVC 的寫法。`IActionResult` 是 Core 範例常見的回傳型別 [MS18]；建構式參數由 ASP.NET Core 內建的 DI 容器提供 [MS18 §Dependency injection]。MVC 5 沒有內建 DI 容器：沒有設定 `DependencyResolver` 時，以無參數建構式建立 Controller [MS50]，這個 Controller 沒有無參數建構式，執行時就無法建立（依 MVC 5.2.9 原始碼判斷，本專案未實際執行這段程式）。MVC 5 主線寫法見 [M01](../mvc/M01-mvc-concept.md) 的 `Index`：回傳 `ActionResult`，Service 在 Controller 自己的建構式中建立（C01）。

### 第三部分：重構

**題 3-1**：把 (B) 改寫成分層的寫法。要求：使用 ViewModel、`ModelState`、CSRF 防護、PRG，並把建立實體的邏輯移到 Service。

> **參考解答**（與 M04 相同，與 examples/mvc5 同步）：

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

> `_service.Create` 只從 ViewModel 複製 `Name`、`Content`，`CreatedAt`、`OwnerId` 由伺服器設定（M03，UT-SVC-01）。重構前後的差異：驗證規則從 Action 移到 ViewModel 的屬性；建立實體與寫入資料庫移到 Service；Controller 只負責「接收輸入、判斷結果、選擇回應」。行為上的改變：重新整理不會重複新增（PRG，HT-03 實測 302），表單無法寫入 `OwnerId`（HT-04）。

**題 3-2**：下列 View 片段有什麼職責問題？要怎麼改？

```cshtml sketch
@* 題目用：Index.cshtml 的一部分（示意） *@
@{
    var db = new GuestbookContext();
    var list = db.Guestbooks.Where(g => g.ParentId == null).ToList();
}
@foreach (var g in list)
{
    <p>@g.Name：@g.Content</p>
}
```

> **參考解答**：View 直接建立 DbContext 並查詢資料庫，違反「View 只負責呈現」。另外沒有釋放 context。應由 Controller 呼叫 `_service.ListForUser(...)`，把 `List<GuestbookListItemViewModel>` 傳給 View，View 以 `@model` 宣告型別後只負責迴圈輸出（M05、常見疑問 #15：View 是否可以直接操作資料庫？語法上可以，設計上不應該）。

### 第四部分：情境題

**題 4-1**：組長說：「我們用了 MVC，所以已經是三層式架構，不需要 Service。」你同意嗎？

> **參考解答**：不同意。MVC 是職責分離模式，不規定資料存取放在哪裡；三層式架構要求 UI 不直接呼叫資料存取層 [MS22]。是否需要 Service 是設計選擇：小程式可以讓 Controller 直接用 DbContext，但規則變多時（授權、只回覆一層），放進 Service 可以避免規則散落在多個 Action（K-mvc-vs-three-tier）。

**題 4-2**：同學問：「MVC 一定要用 OOP 嗎？OOP 跟 MVC 有什麼關係？」請回答。

> **參考解答**：MVC 不要求 OOP，它是職責分工模式（S04 的 PHP 範例就不是以類別為主）。在 ASP.NET MVC 5 中，Controller、Model、ViewModel 都是 C# 類別，所以 OOP 的封裝、組合、低耦合會直接影響 MVC 程式寫得好不好（M01、O05）。

**題 4-3**：專案名稱中有 `GuestbookFormViewModel`、`UpdateData`、`ReplyData` 這些類別。新同學以為它們是 MVC 內建的型別，到處找官方文件。你怎麼解釋？

> **參考解答**：它們是開發者自己取的名字，不是 MVC 內建名稱。Model Binding 只看「Action 參數的型別」與「表單欄位的 name 是否對得上屬性名稱」[MS05]，類別取什麼名字都可以。MVC 5 的命名慣例只有少數，例如 Controller 類別以 `Controller` 結尾、View 放在 `Views/<Controller 名稱>/`（M02）。

**題 4-4**：老師要求「刪除前要先顯示確認頁」。同學說：「那 POST Delete 就不用再檢查授權了，因為確認頁已經檢查過。」請評論。

> **參考解答**：錯誤。確認頁（GET）與刪除（POST）是兩個獨立的請求，攻擊者可以不經過確認頁直接送出 POST。每個會修改資料的請求都要自己做授權檢查（P01）。

## 常見誤解

1. **找到一個錯誤就停**：本頁的範例每個 Action 都有多個問題；實務上也常是多個問題疊在一起。
2. **「程式能跑」= 正確**：題 2-1 的 Delete 能正常刪除，但有安全問題；題 2-3 的 Edit 不會出錯，但資料沒有存。
3. **重構要改變功能**：重構是改善結構、不改變外部行為；本頁題 3-1 順便修正了安全問題，這部分是「修正」，不是重構本身。
4. **情境題只要寫結論**：情境題的重點是理由與適用範圍（例如「小程式可以接受」）。

## 練習與解析

本頁的第一到第四部分即為練習，每題附參考解答。以下是自我檢核清單：

| 能力 | 對應題目 | 答錯時回到 |
|---|---|---|
| 說出請求的每一步由誰完成 | 1-1、1-3 | [M02](../mvc/M02-request-lifecycle.md)、[M06](../mvc/M06-async-update.md) |
| 區分追蹤與寫入 | 1-2、2-3 | [D01](../data-access/D01-data-access-ef6.md) |
| 安全檢查 | 2-1、2-2、4-4 | [P01](P01-guestbook.md)、[M04](../mvc/M04-controller-deep-dive.md) |
| 版本辨識 | 2-4 | [C01](../comparisons/C01-architecture-comparison.md) |
| 職責分配 | 3-1、3-2、4-1 | [M03](../mvc/M03-model-deep-dive.md)、[M05](../mvc/M05-view-deep-dive.md) |
| 概念判斷 | 4-2、4-3 | [M01](../mvc/M01-mvc-concept.md)、[O05](../oop/O05-object-collaboration.md) |

## 重點整理

- 追蹤資料流的固定問題：物件在哪裡建立？資料從哪裡來？誰呼叫誰？何時寫入資料庫？回傳值交給誰？哪些是框架做的？
- 找錯時逐項檢查：HTTP 方法、CSRF、授權、驗證、overposting、null、`SaveChanges`、PRG、版本。
- 重構的目標是職責清楚：Controller 接收與回應、Service 執行規則、Context 存取資料、View 只呈現。
- 情境題先下結論，再說理由與適用範圍；區分「框架規定」與「開發者設計」。

## 延伸與來源

- [MS05] GET 不應修改資料、Model Binding 依表單 name 對應屬性。
- [MS07] CSRF 與 anti-forgery token。
- [MS11] 實體狀態與 `SaveChanges`。
- [MS16] `Find` 找不到時回傳 null。
- [MS19] `RedirectToAction` 回傳 `RedirectToRouteResult`。
- [MS20] `PartialView` 回傳 `PartialViewResult`。
- [MS22] 傳統 N-Layer 中 UI 不應直接呼叫資料存取層。
- [MS18] ASP.NET Core 的 DI 與 `IActionResult`（題 2-4，僅供辨識）；[MS35] SaveChanges 時的驗證；[MS36] 302；[MS50] MVC 5.2.9 原始碼（Controller 的建立、沒有選擇器屬性的 Action、篩選器順序）；[MS51] value provider 順序。
- 行為證據：UT-EF-08、10、12、15～17，UT-SVC-01，HT-03、HT-04、HT-16（reports/evidence/mvc5-latest.log）。題目的錯誤程式碼本身是示意片段，沒有實際執行。

## 相關知識頁面

- [M02 請求生命週期](../mvc/M02-request-lifecycle.md)
- [M04 Controller 深入](../mvc/M04-controller-deep-dive.md)
- [D01 資料存取](../data-access/D01-data-access-ef6.md)
- [MVC 與三層式架構](../comparisons/K-mvc-vs-three-tier.md)
- [PartialView 與 AJAX](../mvc/K-partialview-ajax.md)
- [PRG 與 RedirectToAction](../mvc/K-prg-redirecttoaction.md)
