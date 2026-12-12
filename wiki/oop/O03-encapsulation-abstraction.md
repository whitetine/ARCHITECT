---
id: O03
kind: lesson
title: 封裝與抽象
summary: 用存取修飾詞與屬性讓物件自己守住規則（封裝），再用介面描述「能做什麼」而不暴露「怎麼做」（抽象）。
tags: [oop, encapsulation, abstraction, interface, validation, guestbook]
prerequisites: [O02]
related: [K-encapsulation, K-interface, O04, K-modelstate-validation]
sources: [S02-03, S02-06, S02-07, MS12, MS13, MS37, MS48, SELF]
version_scope: C# 7.3 / .NET Framework 4.8
status: published
updated: 2026-12-08
code_verified: true
---

## 學習目標

1. 說出 public、private、protected、internal 的差別，並知道類別成員的預設存取層級。
2. 用屬性的 `set` 存取子或方法，把驗證規則放進類別裡（封裝）。
3. 解釋「封裝不等於全部設成 private」。
4. 說出抽象的意思，並用介面（interface）描述一組能力。

## 先修知識

- [O02 類別與物件](O02-class-object.md)：屬性、建構式、`private set`。
- 例外（exception）的基本概念：`throw` 會中止目前方法，交給呼叫端處理。

## 白話解釋

**封裝**像銀行櫃台：你不能自己走進金庫拿錢，只能在櫃台填單；櫃員會檢查你的單據是否正確，再替你處理。金庫（內部資料）被保護，櫃台（公開方法、屬性）是唯一入口，規則由銀行自己掌握。

**抽象**像點餐：你只需要知道「這家店能提供咖啡」，不需要知道咖啡機的型號。介面就是這份「能提供什麼」的菜單。

> 比喻的限制：真實的櫃台可以靠人的判斷通融，程式中的規則則必須明確寫出來；而且封裝只能防止「其他程式碼」誤用，不能取代資料庫或伺服端的安全檢查（M04 會再談伺服端驗證）。

## 正式定義

- **封裝（encapsulation）**：隱藏物件內部的狀態與實作，只透過一組公開成員存取。[MS12] 類別可以指定每個成員對外部程式碼的可存取程度，把不打算給外部使用的成員隱藏起來，以減少錯誤或惡意使用。[MS13]
- **存取修飾詞**：public、protected、internal、protected internal、private、private protected；類別成員**預設為 private**；直接宣告在命名空間中的類別預設為 internal；介面成員預設為 public。[MS13] [MS37] 初學階段先掌握前四個：

| 修飾詞 | 誰可以存取 |
|---|---|
| `public` | 任何程式碼 |
| `private` | 只有同一個類別內部 |
| `protected` | 同一個類別與其衍生類別（O04） |
| `internal` | 同一個組件（assembly，通常是同一個專案） |

- **屬性存取子**：`get` 與 `set` 可以有不同的存取層級，例如 `{ get; private set; }`；`set` 內可以檢查 `value`。[S02-03 §存取範圍與存取子] [MS48]
- **抽象（abstraction）**：只保留與目的相關的屬性與互動，以類別建模，對外提供一個簡化的表示。[MS12]
- **介面（interface）**：一份「能做什麼」的契約，類別實作介面就承諾提供這些成員；呼叫端可以只依賴介面。[S02-07] 在 C# 7.3（.NET Framework 4.8 預設）中，介面成員沒有實作內容；C# 8 起介面可以有預設實作，本課程不使用。
- **抽象類別（abstract class）**：不能直接 `new`，用來表示一群類別的共同概念，可以包含尚未實作的抽象方法。[S02-06] O04 會與介面比較。

## 為何需要

O02 的 `Guestbooks` 有 `public string Content { get; set; }`，任何程式都能寫 `entry.Content = "";`，留言就變成不合法的狀態。規則如果寫在呼叫端，每個呼叫端都要記得檢查，一定會有人漏掉。

封裝讓規則跟著資料走：只要透過 `Guestbooks` 修改內容，就一定經過同一個檢查。來源 S02-03 也以「卡牌敘述限 30 字」說明這個動機，並強調封裝可以隱藏複雜度，讓使用者不必知道內部怎麼做。[S02-03 §隱藏複雜度]

抽象則是為了**替換**：O05 會讓 `GuestbookService` 只依賴「能儲存留言」的介面，今天存在記憶體、明天換成資料庫，Service 都不必改。[S02-07 §變更的彈性]

## 範例：Guestbook 演進第 2 步：封裝與驗證

```csharp src=examples/oop/Architect.Oop/O03/Guestbooks.cs#O03-guestbooks
// 自製範例：Guestbook 演進第 2 步（封裝與驗證）
using System;

public class Guestbooks
{
    public const int NameMaxLength = 20;
    public const int ContentMaxLength = 500;

    private string _content;   // 私有欄位：外部無法直接存取

    public string Name { get; private set; }
    public DateTime CreatedAt { get; private set; }
    public DateTime? UpdatedAt { get; private set; }  // 可為 null 的實值型別：尚未修改過時為 null

    public string Content
    {
        get { return _content; }
        private set
        {
            if (string.IsNullOrWhiteSpace(value))
            {
                throw new ArgumentException("留言內容不可空白", nameof(value));
            }
            if (value.Length > ContentMaxLength)   // 長度剛好 500 可以接受；501 才拒絕
            {
                throw new ArgumentException("留言內容最多 " + ContentMaxLength + " 字", nameof(value));
            }
            _content = value;
        }
    }

    public Guestbooks(string name, string content)
    {
        if (string.IsNullOrWhiteSpace(name) || name.Length > NameMaxLength)
        {
            throw new ArgumentException("名稱必填，最多 " + NameMaxLength + " 字", nameof(name));
        }
        Name = name;
        Content = content;          // 經過 set 存取子的檢查
        CreatedAt = DateTime.Now;
    }

    // 修改內容的唯一入口：同時記錄修改時間
    public void Edit(string newContent)
    {
        Content = newContent;       // 不合法時會丟出例外，UpdatedAt 不會被改
        UpdatedAt = DateTime.Now;
    }
}
```

```csharp src=examples/oop/Architect.Oop/O03/IGuestbookStore.cs#O03-store-interface
// 自製範例：抽象——描述「能儲存與讀取留言」這件事，不談怎麼存
using System.Collections.Generic;

public interface IGuestbookStore
{
    void Add(Guestbooks entry);
    IList<Guestbooks> GetAll();   // 依新增順序傳回
}
```

`IList<Guestbooks>` 中的 `<Guestbooks>` 是泛型（generic）語法，意思是「裝著 `Guestbooks` 的清單」；本課程只需要會讀，不需要自己寫泛型類別。

## 逐步解說

追蹤 `entry.Edit("");`：

1. 呼叫端呼叫 `Edit`，參數 `newContent` 為空字串。
2. `Edit` 執行 `Content = newContent;`，因為 `set` 是 `private`，只有類別內部能這樣寫。
3. 進入 `set` 存取子，`value` 是 `""`，`string.IsNullOrWhiteSpace` 為 true，丟出 `ArgumentException`。
4. 例外中止 `Edit`，下一行 `UpdatedAt = DateTime.Now;` **不會執行**，物件仍保持修改前的合法狀態。
5. 例外傳回呼叫端；呼叫端若沒有處理，程式會中止並顯示錯誤。

如果呼叫端寫 `entry.Content = "新內容";`：編譯失敗，因為 `set` 是 `private`。外部想改內容，只能透過 `Edit`。

追蹤長度邊界：內容剛好 500 字時，`value.Length > 500` 為 false，可以接受；501 字才被拒絕。來源 S02-03 的範例條件寫成「小於 30」，實際只接受 29 字，與文字說明的「限 30 字」差 1，這是常見的邊界錯誤。[S02-03]

## 常見誤解

1. **「封裝就是把欄位全部設成 private。」** 封裝的目標是讓物件自己守住規則。`Name` 的 `get` 是 public，外部可以讀；只有會破壞規則的寫入被限制。全部 private 的物件反而無法使用。
2. **「有 getter / setter 就是封裝。」** `{ get; set; }` 兩邊都公開，任何人都能寫任何值，和公開欄位差不多。關鍵是 `set` 有沒有限制、有沒有檢查。
3. **「驗證寫在類別裡，伺服端就不用驗證了。」** 類別內的檢查保護的是物件。Web 應用程式中，使用者送來的資料仍要在伺服端驗證並把錯誤顯示給使用者（[ModelState 與驗證](../mvc/K-modelstate-validation.md)）。兩者層次不同，都需要。
4. **「介面裡的方法不能有內容，所有 C# 版本都一樣。」** 這只在 C# 7.3 以前成立；C# 8 起介面可以有預設實作。教學來源 S02-07 的說法要搭配版本理解。[S02-07]
5. **「抽象就是 abstract 關鍵字。」** 抽象是設計概念（只保留重要的部分）[MS12]；`abstract` 類別與介面只是實現抽象的兩種語法工具。

## 練習與解析

**練習 1**：以下哪些程式碼在類別**外部**可以編譯？

```csharp src=examples/oop/compile-fail/O03-private-members.cs#O03-exercise-access
var g = new Guestbooks("小明", "哈囉");
string a = g.Content;      // (1)
g.Content = "改掉";        // (2)
g.Edit("改掉");            // (3)
var t = g._content;        // (4)
```

> **解析**：(1)、(3) 可以。(2) 失敗：`set` 是 private。(4) 失敗：`_content` 是 private 欄位。
>
> 實際以 C# 7.3 編譯：(2) 得到 **CS0272**（set 存取子無法存取），(4) 得到 **CS0122**（因保護層級而無法存取）。補充：如果呼叫端在**另一個專案（組件）**，編譯器根本看不到 private 成員，錯誤碼會變成 CS0200（屬性唯讀）與 CS1061（找不到成員）；結論相同，都無法編譯。（Phase 3 實測）

**練習 2**：新增規則「名稱不可包含 `<` 字元」。應該寫在哪裡？為什麼不寫在呼叫端？

> **解析**：寫在建構式的名稱檢查裡（若之後允許改名，也寫在改名的方法裡）。寫在類別內，所有建立留言的路徑都會經過同一個檢查；寫在呼叫端，每新增一個呼叫端就要再寫一次，很容易漏掉。（注意：防止 HTML 注入的正確做法是輸出時編碼，見 M05；這裡只是練習封裝的位置。）

**練習 3**：寫一個 `MemoryGuestbookStore` 類別實作 `IGuestbookStore`，用 `List<Guestbooks>` 儲存。

> **解析**：
>
> ```csharp src=examples/oop/Architect.Oop/O03/ExerciseAnswers.cs#O03-exercise-memory-store
> public class MemoryGuestbookStore : IGuestbookStore
> {
>     private readonly List<Guestbooks> _items = new List<Guestbooks>();
>
>     public void Add(Guestbooks entry) { _items.Add(entry); }
>
>     public IList<Guestbooks> GetAll() { return _items.AsReadOnly(); }
> }
> ```
>
> `List<T>.AsReadOnly()` 回傳唯讀的包裝集合（`ReadOnlyCollection<T>`，它也實作 `IList<T>`）。呼叫端若對它呼叫 `Add`，會在執行時丟出 `NotSupportedException`（examples/oop 實測，KV-OOP-21），因此無法繞過 `MemoryGuestbookStore.Add` 直接修改內部清單，這也是封裝。需要 `using System.Collections.Generic;`。

## 重點整理

- 封裝 = 隱藏內部狀態，只透過公開成員存取；目的在於讓物件自己守住規則，而不是全部設成 private。
- 類別成員預設為 private；屬性的 get / set 可以有不同存取層級。
- 規則放在 set 存取子或方法中，所有修改路徑都會經過檢查。
- 抽象 = 只保留重要部分；介面描述「能做什麼」，讓實作可以替換。
- Guestbook 第 2 步：`Content` 只能透過 `Edit` 修改，空白與超過 500 字都會被拒絕。

## 延伸與來源

- [S02-03 §存取範圍與存取子] 存取修飾詞與屬性；[S02-03 §隱藏複雜度] 封裝的目的。本頁指出原文範例的邊界錯誤與通用 `Exception` 的問題。
- [S02-06] 抽象類別的概念（O04 詳述）。
- [S02-07 §變更的彈性] 介面帶來可替換的彈性。
- [MS12] 封裝與抽象的官方定義。
- [MS13] [MS37] 存取修飾詞清單與預設存取層級。
- [MS48] 屬性存取子可以有不同的存取層級。

## 相關知識頁面

- [封裝](K-encapsulation.md)
- [介面](K-interface.md)
- [ModelState 與驗證](../mvc/K-modelstate-validation.md)：Web 層的驗證與物件內的檢查如何分工。
- 下一單元：[O04 繼承與多型](O04-inheritance-polymorphism.md)
