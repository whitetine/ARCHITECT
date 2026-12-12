---
id: O04
kind: lesson
title: 繼承與多型
summary: 用 is-a 關係理解繼承，用 virtual / override 與介面實作理解多型，並看清 override 與 new（隱藏）的差別。
tags: [oop, inheritance, polymorphism, virtual, override, interface]
prerequisites: [O03]
related: [K-interface, K-composition, K-constructor, O05]
sources: [S02-04, S02-05, S02-06, S02-07, MS12, MS13, MS38, MS41, MS42, MS43, SELF]
version_scope: C# 7.3 / .NET Framework 4.8
status: published
updated: 2026-12-08
code_verified: true
---

## 學習目標

1. 判斷兩個類別之間是不是 is-a 關係，並寫出 `class B : A`。
2. 說出衍生類別會繼承哪些成員、不會繼承哪些成員。
3. 使用 `virtual`、`override`、`abstract`，並說出 `override` 與 `new`（隱藏）的執行結果差異。
4. 用父型別或介面型別的變數操作不同的物件（多型）。

## 先修知識

- [O03 封裝與抽象](O03-encapsulation-abstraction.md)：存取修飾詞、介面。
- [建構式](K-constructor.md)：`: this(...)`。

## 白話解釋

**繼承**：「狗是一種動物」。如果動物都會呼吸，狗不必重新定義呼吸，直接繼承。衍生類別是基底類別的「特殊化」。[S02-04]

**多型**：主管說「所有人把報告交上來」，每個人交的報告內容都不同，但主管只需要知道「每個人都會交報告」。程式中，呼叫端拿著「父型別」或「介面」的變數呼叫同一個方法，實際執行的是各物件自己的版本。[S02-05]

> 比喻的限制：現實中的分類很少是嚴格的樹狀結構；程式中的繼承一旦建立，基底類別的修改會影響所有衍生類別，比現實分類更「牽一髮動全身」。[S02-04]

## 正式定義

- **繼承**：以既有的抽象建立新的抽象。[MS12] 衍生類別自動包含基底類別的 public、protected、internal 成員，但**不包含建構式**。[MS13] 基底類別的 private 成員，衍生類別無法存取。[S02-04]
- **`: base(...)`**：衍生類別的建構式必須能初始化基底類別；基底類別只有帶參數的建構式時，衍生類別要以 `: base(...)` 明確呼叫。[MS12] 建立衍生類別物件時，基底建構式先於衍生建構式執行（完整順序見 [建構式](K-constructor.md)，已實測）。[MS38]
- **`virtual` / `override`**：`virtual` 方法允許衍生類別提供不同實作；衍生類別用 `override` 改寫。只有 `virtual`、`abstract` 或 `override` 的成員可以被覆寫，覆寫時名稱、參數與回傳型別都要相同。[MS12] [MS42]
- **`abstract`**：抽象方法沒有實作，衍生類別**必須**覆寫；含抽象方法的類別必須是抽象類別，不能直接 `new`。[MS12] [S02-06] [MS41]
- **`sealed`**：禁止被繼承。[MS13] [MS41]
- **方法隱藏（`new`）**：衍生類別宣告同名方法但不用 `override` 時，是「隱藏」基底方法；忘記寫 `override` 也會被當成隱藏（編譯器給警告 CS0114，已實測）。[S02-06] [MS43]
- **多型**：在不同的衍生類別中，以不同方式實作繼承來的成員。[MS12] 用父型別變數操作物件時，只能呼叫父型別有宣告的成員。[S02-05] 執行時，呼叫 virtual 成員會執行物件實際型別（最衍生）的覆寫版本。[MS43]

## 為何需要

Guestbook 的首頁要顯示留言列表，後台要顯示完整內容，手機版要顯示截短的預覽。如果寫成一個大方法加一堆 `if (模式 == ...)`，每加一種顯示方式就要改這個方法。

用多型，每種顯示方式是一個類別，呼叫端只依賴共同的型別。新增顯示方式時，只要加一個新類別，呼叫端不必修改。

但繼承也有代價：衍生類別與基底類別強耦合，基底一改全部受影響，所以來源 S02-04 的作者提醒要謹慎使用繼承。[S02-04] O05 會介紹常用的替代方案：組合。

## 範例：留言的不同顯示方式

```csharp src=examples/oop/Architect.Oop/O04/Formatters.cs#O04-formatters
// 自製範例：抽象類別 + virtual / override
using System;

public abstract class EntryFormatter
{
    // 抽象方法：每種格式都必須提供
    public abstract string Format(Guestbooks entry);

    // virtual 方法：提供預設行為，衍生類別可以選擇改寫
    public virtual string Title()
    {
        return "留言";
    }
}

public class FullFormatter : EntryFormatter
{
    public override string Format(Guestbooks entry)
    {
        return entry.Name + "（" + entry.CreatedAt.ToString("yyyy-MM-dd") + "）：" + entry.Content;
    }
}

public class PreviewFormatter : EntryFormatter
{
    private readonly int _maxLength;

    public PreviewFormatter(int maxLength)
    {
        _maxLength = maxLength;
    }

    public override string Format(Guestbooks entry)
    {
        string c = entry.Content;
        return entry.Name + "：" + (c.Length > _maxLength ? c.Substring(0, _maxLength) + "…" : c);
    }

    public override string Title()
    {
        return "留言預覽";
    }
}

public static class Program
{
    public static void Main()
    {
        var entry = new Guestbooks("小明", "大家好，這是我的第一則留言！");

        EntryFormatter[] formatters = { new FullFormatter(), new PreviewFormatter(5) };

        foreach (EntryFormatter f in formatters)   // 變數型別是基底類別
        {
            Console.WriteLine(f.Title() + " → " + f.Format(entry));
        }
    }
}
```

```csharp src=examples/oop/Architect.Oop/O04/OverrideVsNew.cs#O04-override-new
// 自製範例：override 與 new（隱藏）的差別
using System;

public class Animal
{
    public virtual string Speak() { return "……"; }
    public string Name() { return "動物"; }
}

public class Dog : Animal
{
    public override string Speak() { return "汪"; }   // 覆寫
    public new string Name() { return "狗"; }          // 隱藏
}

public static class Program
{
    public static void Main()
    {
        Animal a = new Dog();                    // 變數型別 Animal，物件實際型別 Dog
        Console.WriteLine(a.Speak());            // 汪：override 依物件實際型別
        Console.WriteLine(a.Name());             // 動物：new 依變數宣告型別
        Console.WriteLine(((Dog)a).Name());      // 狗：轉型成 Dog 後呼叫 Dog 的版本
    }
}
```

## 逐步解說

追蹤 `foreach` 迴圈：

1. `formatters` 陣列的宣告型別是 `EntryFormatter[]`，裡面放的是 `FullFormatter` 物件與 `PreviewFormatter` 物件（物件在 `{ ... }` 中以 `new` 建立）。
2. 第一圈：`f` 指向 `FullFormatter` 物件。`f.Title()`：`FullFormatter` 沒有覆寫 `Title`，執行基底的 `virtual` 版本，回傳「留言」。`f.Format(entry)`：執行 `FullFormatter` 的 `override` 版本。
3. 第二圈：`f` 指向 `PreviewFormatter` 物件。兩個方法都執行 `PreviewFormatter` 的覆寫版本，`_maxLength` 是建立該物件時傳入的 5。
4. 呼叫端從頭到尾只認得 `EntryFormatter`，這就是多型：**呼叫哪個版本，由執行時物件的實際型別決定**。

`override` 與 `new` 的差異：

- `a.Speak()`：`Speak` 是 virtual、被 override，執行時檢查物件實際是 `Dog`，所以得到「汪」。
- `a.Name()`：`Dog.Name` 用 `new` 隱藏，沒有覆寫關係；變數 `a` 的宣告型別是 `Animal`，所以執行 `Animal.Name`。這種「看變數型別」的行為很容易造成誤會，來源 S02-06 也特別示範了這一點。[S02-06]

介面也能達到多型：O03 的 `IGuestbookStore` 變數可以指向 `MemoryGuestbookStore`，之後也可以指向以資料庫實作的類別。[S02-07] 下面是一個獨立的小例子：兩個沒有繼承關係的類別實作同一個介面，呼叫端只依賴介面。

```csharp src=examples/oop/Architect.Oop/O04/Notifiers.cs#O04-interface
// 自製範例：介面（interface）描述「能做什麼」；不同類別各自實作，呼叫端只依賴介面
using System;
using System.Collections.Generic;

public interface INotifier
{
    string Notify(string message);
}

public class EmailNotifier : INotifier
{
    public string Notify(string message) { return "寄信：" + message; }
}

public class SmsNotifier : INotifier
{
    public string Notify(string message) { return "簡訊：" + message; }
}

public static class Program
{
    public static void Main()
    {
        var notifiers = new List<INotifier> { new EmailNotifier(), new SmsNotifier() };
        foreach (INotifier n in notifiers)       // 呼叫端只知道 INotifier
        {
            Console.WriteLine(n.Notify("有新留言"));
        }
    }
}
```

實際輸出：`寄信：有新留言`、`簡訊：有新留言`（examples/oop，KV-OOP-15）。

**多載與覆寫的對照**：多載（overloading）與覆寫（overriding）名稱相近，選擇方法的時機不同。

```csharp src=examples/oop/Architect.Oop/O04/OverloadVsOverride.cs#O04-overload-override
// 自製範例：多載（overloading）在編譯時依「參數」選方法；覆寫（overriding）在執行時依「物件實際型別」選方法
using System;

public class Notice
{
    // 多載：同一個類別、同名、參數不同
    public string Describe(int count) { return "int 版本：" + count; }
    public string Describe(string text) { return "string 版本：" + text; }

    // 可被覆寫的方法
    public virtual string Kind() { return "一般公告"; }
}

public class UrgentNotice : Notice
{
    // 覆寫：衍生類別、同名、同參數，取代基底的實作
    public override string Kind() { return "緊急公告"; }
}

public static class Program
{
    public static void Main()
    {
        Notice n = new UrgentNotice();
        Console.WriteLine(n.Describe(3));        // 編譯器依引數型別 int 選擇 Describe(int)
        Console.WriteLine(n.Describe("三"));     // 依引數型別 string 選擇 Describe(string)
        Console.WriteLine(n.Kind());             // 執行時依物件實際型別 UrgentNotice → 緊急公告
    }
}
```

實際輸出：`int 版本：3`、`string 版本：三`、`緊急公告`（KV-OOP-14）。多載是**編譯時**依引數型別決定呼叫哪一個方法；覆寫是**執行時**依物件實際型別決定執行哪一個版本。

## 常見誤解

1. **「為了共用程式碼就該用繼承。」** 繼承表示 is-a。只為共用幾個方法而繼承，會把不相干的類別綁在一起；來源 S02-04 舉了為了取得各種方法而層層繼承、最後無法修改的例子。[S02-04] 共用功能常用組合（O05）。
2. **「子類別同名方法就是覆寫。」** 沒寫 `override` 是隱藏，透過父型別變數呼叫時執行父類別版本。[S02-06]
3. **「衍生類別會繼承建構式。」** 不會。[MS13] 衍生類別要自己宣告建構式，並以 `: base(...)` 呼叫基底建構式。[MS12]
4. **「用父型別變數就能呼叫子類別新增的方法。」** 不行，只能呼叫父型別有宣告的成員；要轉型後才能呼叫。[S02-05]
5. **「多載（overload）就是多型。」** 多載在編譯時依參數清單選方法；本單元的多型是在執行時依物件型別選實作，兩者不同。

## 練習與解析

**練習 1**：下列哪些是合理的 is-a 關係？(a) `Reply : Guestbooks`（回覆是一種留言）(b) `GuestbookService : List<Guestbooks>`（服務是一種清單）(c) `PreviewFormatter : EntryFormatter`

> **解析**：(c) 合理。(b) 不合理：服務「使用」清單（has-a），不是清單；繼承 `List` 會把 `Clear`、`RemoveAt` 等方法全部公開，破壞封裝。(a) 看設計：本課程採用同一張表以 `ParentId` 表示回覆（AGENTS §7），不使用繼承。

**練習 2**：如果 `EntryFormatter` 的 `Title()` 沒有 `virtual`，`PreviewFormatter` 寫了 `public override string Title()` 會怎樣？

> **解析**：編譯錯誤。只有 `virtual`、`abstract` 或 `override` 的成員可以被覆寫。[MS42]
>
> ```csharp src=examples/oop/compile-fail/O04-override-nonvirtual.cs#O04-exercise-nonvirtual
> public abstract class EntryFormatter
> {
>     public string Title() { return "留言"; }                 // 沒有 virtual
> }
>
> public class PreviewFormatter : EntryFormatter
> {
>     public override string Title() { return "留言預覽"; }    // 無法覆寫：基底方法不是 virtual
> }
> ```
>
> 實際以 C# 7.3 編譯得到錯誤 **CS0506**（無法覆寫繼承的成員，因為它未標記為 virtual、abstract 或 override）。

**練習 3**：在範例中新增 `MaskedFormatter`，把名稱只顯示第一個字（例如「小**」）。呼叫端的 `foreach` 需要修改嗎？

> **解析**：不需要。只要 `MaskedFormatter : EntryFormatter` 並覆寫 `Format`，再把它加入陣列即可。這正是多型的好處。

## 重點整理

- 繼承表達 is-a；衍生類別取得基底的 public / protected / internal 成員，但不取得建構式，也無法存取 private 成員。
- `virtual` 可被覆寫、`abstract` 必須被覆寫、`sealed` 不可被繼承。
- `override` 依物件實際型別執行；`new` 隱藏依變數宣告型別執行。
- 多型讓呼叫端只依賴共同型別（基底類別或介面），新增實作時呼叫端不必改。
- 繼承是強耦合，謹慎使用；O05 介紹組合。

## 延伸與來源

- [S02-04] 繼承的動機與風險（強耦合、濫用）。本頁未採用原文會隱藏基底成員、且呼叫未定義建構式的範例。
- [S02-05] 多型；以父型別變數只能呼叫父型別成員。
- [S02-06] 抽象、覆寫、隱藏（new）的差別。
- [S02-07] 介面實作與替換。
- [MS12] virtual / override / abstract、`: base()` 的官方說明（程式碼為 C# 8 以上，只取概念）。
- [MS13] 繼承規則、sealed。
- [MS41] abstract 與 sealed；[MS42] override 的規則；[MS43] 多型與 new 隱藏；[MS38] 基底建構式的執行順序。
- 本頁所有程式碼都已在 examples/oop 建置與執行（輸出見 reports/evidence/oop-latest.log）。

## 相關知識頁面

- [介面](K-interface.md)
- [組合](K-composition.md)
- [建構式](K-constructor.md)
- 下一單元：[O05 物件協作](O05-object-collaboration.md)
