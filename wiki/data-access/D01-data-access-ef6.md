---
id: D01
kind: lesson
title: 資料存取（Entity Framework 6）
summary: 用 EF6 的 DbContext 與 DbSet 存取資料：查詢何時真正執行、變更追蹤如何運作、為什麼要 SaveChanges 才寫入，以及 Code First 與 Database First 的差異。
tags: [data-access, ef6, dbcontext, dbset, linq, change-tracking, code-first, database-first, guestbook]
prerequisites: [M03]
related: [K-dbcontext-change-tracking, K-code-first-vs-database-first, M04, P01, C01]
sources: [MS04, MS09, MS10, MS11, MS15, MS16, MS17, MS06, MS25, MS26, MS27, MS28, MS29, MS35, MS44, SELF]
version_scope: Entity Framework 6 / .NET Framework 4.8 / C# 7.3（不適用 EF Core）
status: published
updated: 2026-12-08
code_verified: true
---

## 學習目標

1. 說明 `DbContext` 與 `DbSet<T>` 的角色，並寫出 Guestbook 的 `GuestbookContext`。
2. 指出一段 LINQ 查詢在哪一行才真正送到資料庫。
3. 說出五種實體狀態，並追蹤「查出 → 修改 → SaveChanges」時狀態的變化。
4. 回答常見疑問：**DbContext 是否會把整個資料庫載入記憶體？EF 如何追蹤物件變更？為什麼呼叫 SaveChanges 才會寫入資料庫？**
5. 比較 Code First 與 Database First，並知道本課程為什麼選擇 Code First。

## 先修知識

- [M03 Model 深入](../mvc/M03-model-deep-dive.md)：Entity、Service、ViewModel 的分工。
- [O05 物件協作](../oop/O05-object-collaboration.md)：LINQ 的 `OrderByDescending(e => ...)`、lambda。
- 基本 SQL：`SELECT`、`INSERT`、`UPDATE`、`DELETE`、主鍵。
- **ORM（Object-Relational Mapping）**：在物件（C# 類別）與關聯式資料表之間自動轉換的工具。EF6 是為 .NET Framework 設計的 ORM。[MS17] 本單元只需要知道「EF6 幫你把 C# 操作翻譯成 SQL」。

## 白話解釋

DbContext 像一位**圖書館員**：

- 你說「我要 2026 年的留言」（LINQ 查詢），館員不會立刻去書庫，而是先記下你的需求；等你真的要看（`ToList()`、`foreach`）才去書庫拿。
- 館員會**記住借出去的每一本書原本長什麼樣子**。你在書上做了修改，館員比對後就知道哪幾頁被改了（變更追蹤）。
- 你說「我要新增一本」（`Add`），館員先放在待辦籃裡。
- 只有你說「好，全部歸檔」（`SaveChanges`），館員才一次把新增、修改、刪除寫回書庫（資料庫）。
- 館員只記得**你借過的書**，不是整座圖書館。

> 比喻的限制：館員不會主動通知你書庫裡的書被別人改了；同時有兩個人修改同一筆資料時（並行衝突）需要另外處理，本課程不展開。

## 正式定義

- **DbContext**：使用 EF6 時程式主要互動的類別，可以：撰寫並執行查詢、把查詢結果具體化（materialize）成實體物件、追蹤對這些物件的變更、把變更保存回資料庫。[MS15]
- **DbSet&lt;T&gt;**：context 上的屬性，代表某種實體的集合，可以用來查詢、`Add`、`Remove`。存取 DbSet 屬性本身只是一個「起始查詢」，不會執行。[MS15 §Defining a DbContext derived class]
- **查詢執行的時機**：以 `foreach` 列舉、呼叫 `ToList`、`ToArray` 等集合操作、呼叫 `First`、`Any` 等運算子，或呼叫 `Load`、`Find`（實體不在 context 中時）時，才會送到資料庫。[MS15] 這稱為延遲執行（deferred execution）；`Count`、`First` 這類傳回單一值的查詢則立即執行。[MS44]
- **LINQ 查詢一律往返資料庫**；`Find` 先找 context 中已追蹤的實體，找不到才查資料庫，都找不到回傳 `null`。已 `Add` 但尚未儲存的實體不會出現在 LINQ 查詢結果中；沒有結果時回傳空集合，不是 `null`。[MS16]
- **實體狀態**：[MS11 §Entity states and SaveChanges]
  - Added：被追蹤，但資料庫中還沒有。
  - Unchanged：被追蹤、資料庫中存在，屬性值與資料庫相同。
  - Modified：被追蹤、資料庫中存在，部分或全部屬性被修改。
  - Deleted：被追蹤、資料庫中存在，下次 `SaveChanges` 時刪除。
  - Detached：未被追蹤。
- **SaveChanges**：Added → INSERT；Modified → UPDATE；Deleted → DELETE。完成後，Added 與 Modified 變成 Unchanged，Deleted 被分離。[MS11] 每次 `SaveChanges` 的所有命令包在**同一個交易**中，任何一個失敗就全部復原。[MS25]
- **不追蹤的查詢**：`AsNoTracking()` 查出的實體不被 context 追蹤，適合唯讀情境 [MS26]；修改這些物件後 `SaveChanges` 不會寫入（UT-EF-06）。
- **生命週期**：Web 應用程式每個請求使用一個 context；由程式碼建立的 context 用完要釋放（Dispose）；context 不是執行緒安全的；長時間存活的 context 會隨載入的物件增加而大量耗用記憶體。[MS15 §Lifetime]
- **EF6 不是 EF Core**：EF6 為 .NET Framework 設計，EF Core 是重新撰寫的版本，兩者 API 不同；EDMX 與 EF Designer 只有 EF6 支援。[MS17] 本課程的程式碼不得使用 EF Core API。

## 為何需要

W02 的反例用字串拼 SQL，造成 SQL injection，而且每個查詢都要手寫轉換「資料列 ↔ 物件」的程式。EF6 讓你：

- 以 C# 的 LINQ 撰寫查詢，由 EF6 產生 SQL（使用參數，不是字串拼接）。
- 直接拿到 `Guestbooks` 物件，修改屬性後 `SaveChanges`，不用手寫 UPDATE。
- 把資料存取集中在 `GuestbookContext`，Controller 與 Service 不必知道 SQL 細節。

代價：必須理解「查詢何時執行」「物件何時寫回」，否則會寫出意外查詢整張表，或以為已存檔但其實沒有的程式。

## 範例：Guestbook 演進第 9 步：EF6

### 本課程的選擇：Code First

**本網站以 Code First 作為主要實作教學**（決策 P3-D5）：類別就是模型，最容易逐行解說。這是教學上的選擇，**不代表**你的課堂或工作環境採用 Code First；課堂教材（S05）目前無法取得，無法核對（P3-D7）。Database First 仍保留對照說明（P3-D6）。

以下程式碼與 examples/mvc5 同步，並經建置與測試執行。

```csharp src=examples/mvc5/Guestbook.Mvc5/Data/GuestbookContext.cs#GuestbookContext
// 自製範例：DbContext——一個工作單位（unit of work），負責查詢、追蹤變更、SaveChanges
using System.Data.Entity;
using Guestbook.Mvc5.Models;

public class GuestbookContext : DbContext
{
    public GuestbookContext() : base("name=GuestbookContext")   // 連線字串名稱，寫在 Web.config
    {
    }

    public DbSet<Guestbooks> Guestbooks { get; set; }           // 代表 Guestbooks 資料表

    protected override void OnModelCreating(DbModelBuilder modelBuilder)
    {
        // 自我參照：ParentId 指向同一張表的 Id。
        // 刪除主留言時不讓資料庫自動級聯刪除；由 GuestbookService.Delete 明確刪除回覆（P01）。
        modelBuilder.Entity<Guestbooks>()
            .HasOptional(g => g.Parent)
            .WithMany(g => g.Replies)
            .HasForeignKey(g => g.ParentId)
            .WillCascadeOnDelete(false);
    }
}
```

```xml
<!-- examples/mvc5/Guestbook.Mvc5/Web.config（節錄）。以 Windows 整合驗證連線 LocalDB，不在檔案中放任何密碼 -->
<connectionStrings>
  <add name="GuestbookContext" connectionString="Data Source=(localdb)\MSSQLLocalDB;Initial Catalog=ArchitectGuestbook_Dev;Integrated Security=True;MultipleActiveResultSets=True" providerName="System.Data.SqlClient" />
</connectionStrings>
```

Code First 依類別產生資料庫：主鍵、資料表與欄位名稱依慣例決定 [MS09 §Where’s My Data?]；名為 `Id` 的數值屬性成為識別主鍵 [MS27]；`[Required]` 讓欄位成為 NOT NULL，`[StringLength(500)]` 這類屬性也會反映到資料庫欄位長度 [MS06] [MS35]。實測 examples 產生的資料表（UT-EF-01、UT-EF-02）：

| 欄位 | 產生的結構 | 來自 |
|---|---|---|
| `Id` | `int` 識別主鍵 | 名稱慣例 [MS27] |
| `Name` | `nvarchar(20) NOT NULL` | `[Required]`、`[StringLength(20)]` [MS35] |
| `Content` | `nvarchar(500) NOT NULL` | `[Required]`、`[StringLength(500)]` |
| `OwnerId` | NOT NULL | `[Required]` |
| `ParentId` | 可為 NULL，外鍵指向同表 `Id`，刪除規則 NO ACTION | `int?` 與 `WillCascadeOnDelete(false)` |

examples/mvc5 以資料庫初始器（`GuestbookDbInitializer`）在第一次使用時建立資料庫與種子資料，方便教學；正式專案的模型改變後應改用 Migrations 更新資料庫（Package Manager Console 執行 `Enable-Migrations`、`Add-Migration`、`Update-Database`）。[MS09 §5. Dealing with Model Changes] 本專案沒有實際執行 Migrations。

### 對照：Database First

Database First 從**既有資料庫**反向產生模型：以「ADO.NET Entity Data Model」精靈選擇「Generate from Database」，模型存在 `.edmx` 檔，由 EF Designer 檢視；實體類別與 context 由範本自動產生；資料庫改變後在設計工具執行「Update Model from Database」。[MS10] 產生的 context 名稱可以在精靈中設定，本課程統一命名為 `GuestbookContext`；精靈產生的類別在重新產生時會被覆蓋，不應手動修改。[MS10] 本專案沒有建立 EDMX 專案，Database First 只做概念說明（驗證屬性的 metadata 寫法有實測，見概念頁）。

完整比較見 [Code First 與 Database First](K-code-first-vs-database-first.md)。

### 查詢與變更追蹤

```csharp src=examples/mvc5/Guestbook.Tests/D01Samples.cs#D01-walkthrough
// 自製範例：追蹤一則留言從查詢到寫回的過程（Guestbook.Tests 實際執行：UT-EF-13）
public static void Walkthrough(int id)
{
    using (var db = new GuestbookContext())                  // 建立 context；using 結束時自動 Dispose
    {
        IQueryable<Guestbooks> query = db.Guestbooks
            .Where(g => g.ParentId == null)
            .OrderByDescending(g => g.CreatedAt);            // (1) 只是「描述」查詢，還沒執行

        List<Guestbooks> list = query.Take(10).ToList();     // (2) 這一行才送出 SELECT

        Guestbooks entry = db.Guestbooks.Find(id);           // (3) 先找 context，沒有才查資料庫
        if (entry != null)
        {
            entry.Content = "修改後的內容";                    // (4) 只改了記憶體中的物件
            entry.UpdatedAt = DateTime.Now;

            var added = new Guestbooks
            {
                Name = "小華", Content = "新留言", CreatedAt = DateTime.Now, OwnerId = "demo-user-2"
            };
            db.Guestbooks.Add(added);                         // (5) 狀態 Added，尚未寫入

            db.SaveChanges();                                 // (6) 一次送出 UPDATE 與 INSERT
            // (7) entry 與 added 的狀態都變回 Unchanged；added.Id 已有資料庫產生的值
        }
    }
}
```

## 逐步解說

| 步驟 | 程式 | 資料庫有動作嗎？ | 實體狀態 |
|---|---|---|---|
| (1) | `Where`、`OrderByDescending` | 否，只建立查詢 [MS15] | — |
| (2) | `ToList()` | 是：送出 SELECT（含 TOP 10、WHERE、ORDER BY） | 查到的物件為 Unchanged |
| (3) | `Find(id)` | 這筆不在 context 中才查詢 [MS16] | Unchanged |
| (4) | 設定 `Content`、`UpdatedAt` | 否 | 在 SaveChanges 時會被偵測為 Modified（見下方說明） |
| (5) | `Add(added)` | 否 | Added [MS11] |
| (6) | `SaveChanges()` | 是：在一個交易中送出 UPDATE 與 INSERT [MS11] [MS25] | — |
| (7) | 完成後 | — | 都變成 Unchanged [MS11] |

**實際執行結果**（UT-EF-13 以 EF6 的命令攔截器記錄送出的 SQL [MS29]）：

- 傳入一則主留言的 id：只有 **1 個 SELECT**（第 (2) 步，含 `TOP (10)` 與 `ORDER BY`）；第 (3) 步的 `Find` 在 context 中找到同一筆，**沒有**再查資料庫。
- 傳入一則回覆的 id（回覆不在第 (2) 步的結果中）：**2 個 SELECT**，第二個來自 `Find`。
- `SaveChanges` 送出 1 個 UPDATE 與 1 個 INSERT；UPDATE 是 `UPDATE [dbo].[Guestbooks] SET [Content] = @0, [UpdatedAt] = @1 WHERE ([Id] = @2)`，**只有**被修改的兩個欄位。

**EF 怎麼知道 `Content` 被改了？** 查詢時，context 記住了實體的原始屬性值；呼叫 `SaveChanges` 時比對目前值與原始值，有差異的實體視為 Modified，只有差異的欄位會出現在 UPDATE 中。官方來源只描述狀態的定義與 SaveChanges 的行為 [MS11]，「只更新有差異的欄位」以上面的 SQL 實測為依據（UT-EF-07、UT-EF-13）。這和 M04 提到的 `EntityState.Modified` 不同：手動設定 Modified 會把**所有**屬性標為已修改 [MS11]，實測 UPDATE 包含所有欄位（UT-EF-08）。

**資料庫的值何時改變？** 只有第 (6) 步。在那之前，即使程式已經改了物件、加了新物件，資料庫完全沒變（UT-EF-03：`Add` 之後、`SaveChanges` 之前，資料表仍是空的）；如果在 (6) 之前發生例外或忘了呼叫 `SaveChanges`，修改就會遺失。

### 常見疑問：DbContext 是否會把整個資料庫載入記憶體？

不會。DbContext 只會具體化**你查詢的結果**，並追蹤這些物件。[MS15] 存取 `db.Guestbooks` 本身不會查詢 [MS15]；但若寫 `db.Guestbooks.ToList()`，就真的會把整張 Guestbooks 表載入記憶體，所以篩選（`Where`）與筆數限制（`Take`）要放在 `ToList()` **之前**。另外，長時間存活的 context 會累積追蹤的物件而耗用大量記憶體，這是 Web 應用程式「每個請求一個 context」的原因之一。[MS15]

### 常見疑問：EF 如何追蹤物件變更？

被 context 查出或加入的實體都有狀態（Added、Unchanged、Modified、Deleted、Detached）。[MS11] 修改被追蹤物件的屬性後，EF6 會在 `SaveChanges` 前偵測到變更，把狀態視為 Modified。只有被追蹤的物件才會被偵測；`new` 出來但沒有 `Add` 的物件是 Detached，改了也不會寫入。詳見 [DbContext 與變更追蹤](K-dbcontext-change-tracking.md)。

### 常見疑問：為什麼呼叫 SaveChanges 才會寫入資料庫？

因為 EF6 的設計是「先在記憶體中累積變更，再一次保存」：`SaveChanges` 依狀態產生並執行 INSERT、UPDATE、DELETE。[MS11] 這讓多筆變更可以一起送出，而且**全部成功或全部不變**：每次 `SaveChanges` 包在一個交易中。[MS25] 實測：刪除主留言與回覆時，在第一個 DELETE 之後故意插入新回覆讓後續命令失敗，已送出的 DELETE 全部被復原（UT-EF-11）。也讓你在儲存前有機會檢查：Code First 會在 `SaveChanges` 時依驗證屬性檢查，失敗丟出 `DbEntityValidationException`，不會送出任何 SQL。[MS06] [MS35]（UT-EF-12） 這也是 AGENTS §2 強調「DbContext 追蹤實體不代表已寫入資料庫」的原因。

## 常見誤解

1. **「`db.Guestbooks` 就是整張表的資料。」** 它只是起始查詢，列舉或 `ToList()` 時才執行。[MS15]
2. **「`Add` 之後就能用 LINQ 查到。」** 尚未儲存的 Added 實體不會出現在 LINQ 查詢結果中；`Find` 則找得到。[MS16]
3. **「查無資料時會回傳 null。」** LINQ 查詢回傳空集合；`Find` 與 `FirstOrDefault` 才可能回傳 null。[MS16]
4. **「把 context 設成 static 可以重複使用，效能比較好。」** context 不是執行緒安全的，也會累積記憶體；Web 應用程式應每個請求一個並釋放。[MS15]
5. **「EF Core 的文件也適用 EF6。」** 兩者 API 不同；例如 `DbContextOptions`、`UseSqlServer` 是 EF Core 的寫法。[MS17]
6. **「Code First 是課堂採用的方式。」** 無法確認；本網站選擇 Code First 是教學上的決定（P3-D5），不代表課堂做法（P3-D7）。
7. **「`AsNoTracking()` 查出來的物件，改完也會被存。」** 不會，context 沒有追蹤它們。[MS26]（UT-EF-06）
8. **「刪除主留言時，資料庫一定會擋下仍有回覆的情況。」** 只有在回覆**沒有**被 context 載入時才會：EF6 送出 DELETE，資料庫外鍵（NO ACTION）擋下，SqlException 547（UT-EF-10）。如果回覆已被載入（例如用了 `Include(g => g.Replies)`），EF6 會先把回覆的 `ParentId` 改成 null，再刪除主留言，**回覆因此變成主留言**，沒有任何錯誤（UT-EF-15）。可為 null 的外鍵代表「選擇性」關聯 [MS27]，把外鍵設為 null 就是移除關聯 [MS28]，EF6 正是這樣處理被載入的回覆。所以 P01 的刪除必須明確刪除回覆。

## 練習與解析

**練習 1**：下列程式送出幾次 SQL 查詢？

```csharp src=examples/mvc5/Guestbook.Tests/D01Samples.cs#D01-exercise-query-count
var q = db.Guestbooks.Where(g => g.Name == "小明");
int n = q.Count();
var first = q.FirstOrDefault();
foreach (var g in q) { Console.WriteLine(g.Content); }
```

> **解析**：三次。第一行只建立查詢；`Count()`、`FirstOrDefault()`、`foreach` 各執行一次。若要重複使用結果，先 `ToList()` 存起來。[MS15] [MS44]（UT-EF-14 實際執行這段程式，記錄到 3 個命令。）

**練習 2**：以下 Service 方法執行後，資料庫有什麼變化？

```csharp src=examples/mvc5/Guestbook.Tests/D01Samples.cs#D01-exercise-rename
public void Rename(int id, string name)
{
    var g = _db.Guestbooks.Find(id);
    g.Name = name;
}
```

> **解析**：沒有變化。物件被修改、狀態會被偵測為 Modified，但沒有呼叫 `SaveChanges`，request 結束、context 被釋放後，變更就消失了（UT-EF-16 實際執行：呼叫後資料庫的 Name 沒有改變）。（另外，`Find` 找不到時 `g` 為 null，會丟出 NullReferenceException，應先檢查。）

**練習 3**：要顯示「最新 20 則主留言」，以下兩種寫法差在哪？(a) `db.Guestbooks.ToList().Where(g => g.ParentId == null).OrderByDescending(g => g.CreatedAt).Take(20)` (b) `db.Guestbooks.Where(g => g.ParentId == null).OrderByDescending(g => g.CreatedAt).Take(20).ToList()`

> **解析**：(a) 先 `ToList()`，把整張表載入記憶體再篩選；(b) 篩選、排序、筆數限制都轉成 SQL，由資料庫處理，只傳回 20 筆。應使用 (b)。

**練習 4**：刪除一則留言的 Service 方法怎麼寫？

> **解析**：

```csharp src=examples/mvc5/Guestbook.Tests/D01Samples.cs#D01-exercise-delete
public bool Delete(int id)
{
    var g = _db.Guestbooks.Find(id);
    if (g == null) return false;
    _db.Guestbooks.Remove(g);   // 狀態 Deleted
    _db.SaveChanges();          // 執行 DELETE，之後實體被分離 [MS11]
    return true;
}
```

> 這個寫法**只適用於沒有回覆的留言**（UT-EF-16 實測：可刪除沒有回覆的留言，找不到時傳回 false）。若有回覆（`ParentId` 指向它）：回覆沒有被載入時，資料庫外鍵擋下 DELETE，丟出例外（UT-EF-10）；回覆已被載入時，回覆會變成主留言（UT-EF-15）。examples 的 `GuestbookService.Delete` 先查出並刪除回覆，再刪主留言，在同一次 `SaveChanges` 中完成（P01，UT-EF-09）。

## 重點整理

- DbContext 負責查詢、具體化、追蹤變更、保存；DbSet 代表實體集合。[MS15]
- 查詢在列舉、`ToList`、`First`、`Find` 等時才執行；篩選要放在 `ToList()` 之前。[MS15]
- 五種狀態：Added、Unchanged、Modified、Deleted、Detached；`SaveChanges` 依狀態執行 INSERT / UPDATE / DELETE。[MS11]
- 修改物件不等於寫入資料庫；只有 `SaveChanges` 會寫入。
- Web 應用程式每個請求一個 context，用完釋放；不要共用 static context。[MS15]
- 每次 `SaveChanges` 是一個交易，全部成功或全部不變。[MS25]
- Code First（本課程的主要做法，P3-D5）與 Database First（EDMX）都只適用 EF6；EF Core 不是 EF6 的直接替代品。[MS09] [MS10] [MS17]

## 延伸與來源

- [MS15] DbContext 的職責、查詢執行時機、生命週期。
- [MS16] 查詢與 `Find`。
- [MS11] 實體狀態與 SaveChanges。
- [MS09] Code First；[MS10] Database First；[MS17] EF6 與 EF Core 的比較。
- [MS04] MVC 5 入門教學中的 DbContext 與 DbSet。
- [MS06] StringLength 會影響資料庫結構、SaveChanges 時的驗證。
- [MS25] 交易；[MS26] AsNoTracking；[MS27] Code First 慣例；[MS28] 關聯、導覽屬性與外鍵；[MS29] SQL 紀錄與攔截；[MS35] Data Annotations；[MS44] 延遲執行。
- 本頁程式碼與 examples/mvc5（GuestbookContext）及 Guestbook.Tests（D01Samples）同步；行為證據：UT-EF-01～15（reports/evidence/mvc5-latest.log）。
- 限制：Migrations 與 Database First（EDMX）沒有實際執行；並行衝突不在範圍內。延後 ingest：MS08（Contoso University EF6 + MVC 5 教學）。

## 相關知識頁面

- [DbContext 與變更追蹤](K-dbcontext-change-tracking.md)
- [Code First 與 Database First](K-code-first-vs-database-first.md)
- [M04 Controller 深入](../mvc/M04-controller-deep-dive.md)：POST Edit 中的更新方式。
- [P01 留言板實作](../practice/P01-guestbook.md)
- [C01 架構比較](../comparisons/C01-architecture-comparison.md)：EF6 與 EF Core。
