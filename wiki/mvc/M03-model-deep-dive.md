---
id: M03
kind: lesson
title: Model 深入
summary: 「Model」在不同語境指不同東西：Domain Model、Entity、ViewModel、Service、資料存取。本單元逐一區分，並把 Guestbook 拆成 Entity、ViewModel 與 Service。
tags: [mvc, model, entity, viewmodel, service, repository, guestbook]
prerequisites: [M02]
related: [K-model-entity-viewmodel, D01, M04, K-dbcontext-change-tracking, K-mvc-vs-three-tier]
sources: [MS02, MS03, MS04, MS05, MS06, MS15, MS18, MS22, MS26, MS27, MS35, MS44, SELF]
version_scope: ASP.NET MVC 5.2 / Entity Framework 6 / C# 7.3
status: published
updated: 2026-12-08
code_verified: true
---

## 學習目標

1. 回答常見疑問：**Model 是否等於資料庫？**
2. 區分 Domain Model、Entity、ViewModel、Service、Repository，說出各自的職責。
3. 說明為什麼表單輸入與畫面顯示要用 ViewModel，而不是直接用 Entity。
4. 看懂 Guestbook 演進第 6 步的檔案分工：`Guestbooks`（Entity）、`GuestbookFormViewModel`、`GuestbookService`、`GuestbookContext`。

## 先修知識

- [M02 請求生命週期](M02-request-lifecycle.md)：Controller 把 Model 交給 View。
- [O03 封裝與抽象](../oop/O03-encapsulation-abstraction.md)、[O05 物件協作](../oop/O05-object-collaboration.md)：規則放在類別內、職責拆分。
- 「屬性（attribute）」語法：寫在類別或屬性上方的 `[Required]` 這類標記，用來附加資訊給框架讀取。它和 O02 的屬性（property）是不同的東西，中文都譯作「屬性」，本課程以英文區分。

## 白話解釋

「Model」這個字太常用，就像「資料」一樣，不同的人說的可能是不同的東西：

- **Entity**：資料庫一列資料在程式裡的樣子，例如一則留言的 Id、名稱、內容、建立時間。
- **ViewModel**：為某一個畫面量身打造的資料袋。新增留言的表單只需要「名稱、內容」；列表頁可能需要「預覽文字、能不能編輯」。
- **Service**：處理一件業務的步驟，例如「新增留言：檢查、設定建立時間、存檔」。
- **資料存取**：真正跟資料庫說話的部分，在本課程是 EF6 的 `DbContext`（D01）。
- **Domain Model**：上面這些合起來描述的「業務世界」：什麼是留言、有哪些規則。

MVC 的「M」指的是這整個區域，而不是其中某一個類別。

## 正式定義

- **Model（MVC 5 官方教學）**：代表應用程式資料、並以驗證邏輯執行該資料商業規則的類別。[MS02]
- **Model（MVC 模式一般說明）**：代表應用程式的狀態，以及應由它執行的商業邏輯或操作；商業邏輯應封裝在 Model 中。[MS18]
- **Entity（EF 實體）**：以 EF6 存取資料庫時，一個實體物件代表資料表的一列；實體類別是普通的 C# 類別（POCO）。[MS04]
- **DbContext**：負責查詢、追蹤變更與儲存資料（D01）。[MS15]
- **ViewModel**：專為 View 準備的類別。官方教學指出，以 view model 傳資料給 View，通常比 ViewBag 更好。[MS03]
- **Service**（SELF 定義）：封裝一個使用情境（新增、編輯、回覆）步驟的類別；Controller 呼叫 Service，Service 使用資料存取元件。MVC 5 框架沒有名為 Service 的內建型別，這是開發者的設計慣例。
- **Repository**（SELF 定義）：把「如何存取資料」包在介面後面的設計模式，O05 的 `IGuestbookStore` 就是簡化版。它是可選的，不是 MVC 的一部分。

### 知識衝突 #4：Model 的範圍

官方的 MVC 5 入門教學在「Adding a Model」一章直接把 EF 實體類別 `Movie` 與 `MovieDBContext` 放在 Models 資料夾，當作 Model 使用。[MS04] 這和同一系列對 Model 的定義（資料＋商業規則）[MS02] 並不矛盾，但屬於**教學簡化**：把 Entity 直接當 Model、直接拿到 View 顯示、直接用來接收表單。小型範例可以這樣做；本課程從 M04 起會說明這種寫法在 overposting 與欄位覆寫上的風險，並改用 ViewModel。

### 常見疑問：Model 是否等於資料庫？

不等於。

1. Model 可以完全不碰資料庫：M01 的資料存在記憶體中，`Guestbooks` 與 `GuestbookService` 仍然是 Model。
2. 資料庫是外部的儲存系統；Entity 只是「一列資料在程式中的物件」，修改 Entity 物件不會立刻改資料庫，必須呼叫 `SaveChanges`（D01）。
3. DbContext 是資料存取元件，屬於 Model 一側，但也不是「Model」的全部。

## 為何需要

M01 的 `Index` 直接把 `IList<Guestbooks>` 交給 View；如果新增表單也直接用 `Guestbooks` 接收輸入：

1. **Overposting 風險**：`Guestbooks` 有 `OwnerId`、`CreatedAt`、`ParentId`。惡意使用者可以在表單外多送 `OwnerId=別人`，若繫結到 Entity，就可能被寫進資料庫（M04 詳述，[MS05] 以 `Bind` 處理同樣的問題）。
2. **畫面需求和資料表不同**：列表頁需要「是否可編輯」，這不是資料表的欄位；為了畫面去改 Entity，會讓資料結構被畫面綁架。
3. **驗證訊息屬於畫面**：「請輸入名稱」是表單的提示文字，不一定適合寫在 Entity 上。

把職責分開：Entity 對應資料表，ViewModel 對應畫面，Service 處理流程。這是 O05 的職責拆分在 MVC 中的應用。

## 範例：Guestbook 演進第 6 步：Entity、ViewModel、Service

```csharp src=examples/mvc5/Guestbook.Mvc5/Models/Guestbooks.cs#Guestbooks-entity
// 自製範例：Entity——對應資料表的一列。類別名稱 Guestbooks 是本課程的命名，不是 MVC 或 EF6 的規定。
using System;
using System.Collections.Generic;
using System.ComponentModel.DataAnnotations;

public class Guestbooks
{
    public int Id { get; set; }                        // Code First 慣例：名為 Id 的屬性是主鍵（識別欄位）[MS27]

    [Required, StringLength(20)]
    public string Name { get; set; }

    [Required, StringLength(500)]
    public string Content { get; set; }

    public DateTime CreatedAt { get; set; }
    public DateTime? UpdatedAt { get; set; }

    [Required, StringLength(50)]
    public string OwnerId { get; set; }                // 留言者（由伺服器設定，不從表單來）

    public int? ParentId { get; set; }                 // null = 主留言；有值 = 回覆（只允許一層）
    public Guestbooks Parent { get; set; }             // 導覽屬性：回覆 → 主留言
    public List<Guestbooks> Replies { get; set; }      // 導覽屬性：主留言 → 回覆
}
```

```csharp src=examples/mvc5/Guestbook.Mvc5/ViewModels/GuestbookFormViewModel.cs#GuestbookFormViewModel
// 自製範例：表單的輸入邊界——只有使用者可以填的欄位，沒有 Id、OwnerId、ParentId、CreatedAt
using System.ComponentModel.DataAnnotations;

public class GuestbookFormViewModel
{
    [Display(Name = "名稱")]
    [Required(ErrorMessage = "請輸入名稱")]
    [StringLength(20, ErrorMessage = "名稱最多 20 字")]
    public string Name { get; set; }

    [Display(Name = "留言內容")]
    [Required(ErrorMessage = "請輸入留言內容")]
    [StringLength(500, ErrorMessage = "留言最多 500 字")]
    public string Content { get; set; }
}
```

列表頁與回覆使用的 ViewModel：

```csharp src=examples/mvc5/Guestbook.Mvc5/ViewModels/GuestbookListItemViewModel.cs#GuestbookListItemViewModel
// 自製範例：列表畫面需要的資料（輸出邊界）——沒有 OwnerId，只有算好的 CanEdit
using System.Collections.Generic;

public class GuestbookListItemViewModel
{
    public int Id { get; set; }
    public string Name { get; set; }
    public string Preview { get; set; }
    public string CreatedAtText { get; set; }
    public bool CanEdit { get; set; }
    public List<ReplyItemViewModel> Replies { get; set; }
}
```

```csharp src=examples/mvc5/Guestbook.Mvc5/ViewModels/ReplyItemViewModel.cs#ReplyItemViewModel
// 自製範例：一則回覆在畫面上需要的資料
public class ReplyItemViewModel
{
    public int Id { get; set; }
    public int ParentId { get; set; }
    public string Name { get; set; }
    public string Content { get; set; }
    public string CreatedAtText { get; set; }
    public bool CanEdit { get; set; }
}
```

`GuestbookService` 的列表與新增（完整檔案見 examples/mvc5/Guestbook.Mvc5/Services/GuestbookService.cs；其他方法在 M04、P01、M06 介紹）：

```csharp src=examples/mvc5/Guestbook.Mvc5/Services/GuestbookService.cs#Service-ListForUser
public List<GuestbookListItemViewModel> ListForUser(string currentUserId)
{
    List<Guestbooks> topLevel = _db.Guestbooks
        .AsNoTracking()                              // 列表只讀，不需要變更追蹤 [MS26]
        .Include(g => g.Replies)                     // 一起載入回覆（同一次查詢）
        .Where(g => g.ParentId == null)              // 只取主留言
        .OrderByDescending(g => g.CreatedAt)
        .ThenByDescending(g => g.Id)                 // 建立時間相同時，Id 大的（較晚新增）在前
        .ToList();                                   // 這一行才真正送出 SQL [MS44]

    return topLevel.Select(g => new GuestbookListItemViewModel
    {
        Id = g.Id,
        Name = g.Name,
        Preview = g.Content.Length > PreviewLength ? g.Content.Substring(0, PreviewLength) + "…" : g.Content,
        CreatedAtText = g.CreatedAt.ToString("yyyy-MM-dd HH:mm"),
        CanEdit = g.OwnerId == currentUserId,
        Replies = g.Replies
            .OrderBy(r => r.CreatedAt).ThenBy(r => r.Id)   // 回覆：舊的在前
            .Select(r => ToReplyItem(r, currentUserId))
            .ToList()
    }).ToList();
}
```

```csharp src=examples/mvc5/Guestbook.Mvc5/Services/GuestbookService.cs#Service-Create
public int Create(GuestbookFormViewModel input, string currentUserId)
{
    var entity = new Guestbooks
    {
        Name = input.Name,              // 只從 ViewModel 複製允許的欄位
        Content = input.Content,
        CreatedAt = DateTime.Now,       // 由伺服器決定，不由表單提供
        OwnerId = currentUserId
    };
    _db.Guestbooks.Add(entity);         // 狀態：Added（還沒寫入資料庫）
    _db.SaveChanges();                  // 這時才送出 INSERT [MS11]
    return entity.Id;                   // SaveChanges 後，資料庫產生的 Id 已填回物件
}
```

`new GuestbookListItemViewModel { Id = g.Id, ... }` 是物件初始設定式（object initializer）：先呼叫無參數建構式，再設定大括號內的屬性。

幾個 Entity 細節（皆以 examples/mvc5 實際建立的資料表驗證，Guestbook.Tests 的 UT-EF-01、UT-EF-02）：

- `Id`：Code First 慣例把名為 `Id`（或「類別名稱＋Id」）的屬性當主鍵；數值型別的主鍵會成為識別欄位（identity）。[MS27]
- `[Required]`、`[StringLength(20)]`：同時是驗證規則與資料表結構，`Name` 成為 `nvarchar(20) NOT NULL`。[MS35]
- `ParentId` 是 `int?`，所以是**選擇性**關聯，資料庫欄位可為 null。[MS27] 自我參照的外鍵與「不級聯刪除」在 `GuestbookContext` 中設定（D01）。
- 導覽屬性 `Parent`、`Replies` 沒有加 `virtual`，所以**不會**延遲載入（lazy loading）；需要回覆時，查詢要用 `Include(g => g.Replies)` 明確載入（見上方 `ListForUser`）。

## 逐步解說

以「列表頁」為例，追蹤資料的形狀如何轉換：

1. **資料庫**：`Guestbooks` 資料表中的多列資料。
2. **Entity**：`_db.Guestbooks...ToList()` 執行時，EF6 才送出 SQL 查詢（在這之前只是在組合查詢，稱為延遲執行 [MS44]，UT-EF-04 實測），把每一列具體化（materialize）成一個 `Guestbooks` 物件。[MS15] `AsNoTracking()` 表示這些物件只讀、不需要變更追蹤 [MS26]；`Include(g => g.Replies)` 讓同一次查詢一起載入回覆。排序用 `OrderByDescending(CreatedAt)` 再 `ThenByDescending(Id)`：時間相同時 Id 大的在前（O05 的教訓；UT-SVC-02 實測）。
3. **ViewModel**：`Select(...)` 把每個 Entity 轉成 `GuestbookListItemViewModel`，只留下畫面需要的欄位，並算出 `Preview` 與 `CanEdit`。
4. **Controller**（M04 完整示範）：呼叫 `service.ListForUser(...)`，把結果交給 `View(...)`。
5. **View**：`@model List<GuestbookListItemViewModel>`，只看得到畫面需要的資料，看不到 `OwnerId`。

各類別知道誰：

| 類別 | 知道（依賴） | 不知道 |
|---|---|---|
| `Guestbooks`（Entity） | 只有 .NET 基本型別與驗證屬性 | Controller、View、ViewModel |
| `GuestbookFormViewModel` | 驗證屬性 | Entity、資料庫 |
| `GuestbookService` | Entity、ViewModel、`GuestbookContext` | Controller、View |
| `GuestbooksController` | Service、ViewModel | 資料庫的細節 |

本課程的主線是 **Controller → GuestbookService → GuestbookContext（EF6）**，不再加一層 Repository。理由：初學者需要先看清楚資料流；Repository 的好處（替換儲存方式、方便測試）在 O05 已經用 `IGuestbookStore` 說明過。這是本課程的教學取捨（決策 I20），不是 MVC 的規定。

## 常見誤解

1. **「Model 就是資料庫／就是 Entity／就是 DbContext。」** 三者都只是 Model 一側的一部分。[MS02] [MS15]
2. **「ViewModel 是 MVC 5 內建的型別。」** 不是。ViewModel 就是普通的 C# 類別，名稱以 ViewModel 結尾只是命名慣例；框架只看它的屬性名稱與型別。
3. **「用了 ViewModel 就不用驗證 Entity。」** ViewModel 的驗證屬性處理表單輸入；Entity 上的 `[Required]`、`[StringLength]` 在 EF6 Code First 中也會影響資料庫欄位，並在 `SaveChanges` 時再驗證一次。[MS06] [MS35] Phase 3 實測：直接把 21 字的名稱存入 Entity，`SaveChanges` 丟出 `DbEntityValidationException`，且沒有送出 INSERT（UT-EF-12）。（Database First 的情況見 D01。）
4. **「Service、Repository 是 MVC 的一部分。」** 不是框架規定。官方教學示範把商業邏輯從 Controller 移到 Model 一側 [MS18]；具體叫 Service、Repository 或其他名稱，是開發者的設計。
5. **「分越多層越專業。」** 多一層就多一次轉換與理解成本，應依專案規模取捨。[MS22]

## 練習與解析

**練習 1**：Edit 頁面需要顯示「最後修改時間」，但使用者不能修改它。應該加在哪個類別？

> **解析**：建立（或擴充）一個編輯用的 ViewModel，加上唯讀顯示用的 `UpdatedAtText`。它只用於顯示；POST 回來時，伺服器不應信任或使用這個值，修改時間由 Service 在儲存時設定。

**練習 2**：為什麼 `Create` 方法不直接接收 `Guestbooks` 參數？

> **解析**：直接接收 Entity，呼叫端（最終是表單）可以設定 `OwnerId`、`CreatedAt` 等欄位。接收 `GuestbookFormViewModel` 後，Service 只複製允許的欄位，其餘由伺服器決定。這是防止 overposting 的一種做法（M04、[Bind 與 overposting](K-bind-overposting.md)）。

**練習 3**：判斷正誤：「只要 Controller 呼叫了 `_db.Guestbooks.Add(entity)`，資料就存進資料庫了。」

> **解析**：錯誤。`Add` 只讓 DbContext 開始追蹤這個實體（狀態為 Added），呼叫 `SaveChanges` 才會執行 INSERT。（見 [DbContext 與變更追蹤](../data-access/K-dbcontext-change-tracking.md)）

## 重點整理

- MVC 的 Model 是「資料＋規則」的整個區域，不等於資料庫、Entity 或 DbContext。[MS02]
- Entity 對應資料表；ViewModel 對應畫面；Service 封裝使用情境；Repository 是可選的模式。
- 官方入門教學把 Entity 直接當 Model 是教學簡化；本課程改用 ViewModel 作為輸入邊界。[MS04] [MS03]
- 本課程主線：Controller → GuestbookService → GuestbookContext。
- 資料形狀的轉換：資料表 → Entity → ViewModel → View。

## 延伸與來源

- [MS02] MVC 5 對 Model 的定義。
- [MS04] 入門教學中以 EF 實體作為 Model（教學簡化，知識衝突 #4）。
- [MS03] 以 view model 傳資料優於 ViewBag。
- [MS06] DataAnnotations 與 Code First 在 SaveChanges 時的驗證。
- [MS15] DbContext 的職責與實體的具體化。
- [MS18] Model 的職責、商業邏輯應從 Controller 移出（ASP.NET Core 文件，只取概念）。
- [MS22] 分層的取捨。
- [MS26] AsNoTracking；[MS27] Code First 主鍵與關聯慣例；[MS35] DataAnnotations 對資料表與驗證的影響；[MS44] 查詢的延遲執行。
- 本頁 C# 程式碼與 examples/mvc5 同步，已建置並以 Guestbook.Tests（UT-SVC-01～03、UT-EF-01、UT-EF-04、UT-EF-12）與 HTTP 測試（HT-01）驗證。
- 延後 ingest 的 MS08（Contoso University EF6 教學）可能補充更完整的 Service／Repository 範例，列為待補來源。

## 相關知識頁面

- [Model、Entity、ViewModel、Service、Repository 的差異](K-model-entity-viewmodel.md)
- [D01 資料存取](../data-access/D01-data-access-ef6.md)
- [DbContext 與變更追蹤](../data-access/K-dbcontext-change-tracking.md)
- [MVC 與三層式架構](../comparisons/K-mvc-vs-three-tier.md)
- 下一單元：[M04 Controller 深入](M04-controller-deep-dive.md)
