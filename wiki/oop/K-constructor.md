---
id: K-constructor
kind: concept
title: 建構式
summary: 建構式在 new 時自動執行，負責讓物件一出生就處於合法狀態；可多載、可用 this() 與 base() 鏈結。
tags: [oop, constructor]
prerequisites: [K-class-object]
related: [O02, O04, K-model-binding]
sources: [S02-02, MS12, MS38, MS50, SELF]
version_scope: C# 7.3 / .NET Framework 4.8
status: published
updated: 2026-12-09
---

## 白話解釋

建構式是物件的「開卡手續」。`new` 一個物件時，C# 一定會執行某一個建構式，讓你有機會設定必要的資料、檢查參數是否合理。

## 正式定義

- 名稱與類別相同、沒有回傳型別；在 `new` 時由執行環境呼叫。[S02-02 §建構式] [MS38]
- 可以多載：依參數清單選擇要執行哪一個。[S02-02 §多載]
- `: this(...)`：先呼叫同類別的另一個建構式。`: base(...)`：先呼叫基底類別的建構式（O04）。[MS12]
- 沒有宣告任何建構式時，編譯器提供無參數的預設建構式；自行宣告後就不再提供。[MS12] [MS38]（實測：錯誤 CS1729，見 O02 練習 1。）
- **執行順序**（有繼承時）：衍生類別的欄位初始設定式 → 基底類別的欄位初始設定式 → 基底類別建構式 → 衍生類別建構式 → 物件初始設定式（`new X { ... }` 的大括號）。[MS38]

```csharp sketch
// 自製範例
public class Guestbooks
{
    public string Name { get; private set; }
    public string Content { get; private set; }

    public Guestbooks(string name, string content)
    {
        if (string.IsNullOrWhiteSpace(content))
        {
            throw new ArgumentException("留言內容不可空白", nameof(content));
        }
        Name = name;
        Content = content;
    }

    public Guestbooks(string content) : this("匿名", content) { }
}
```

下面的範例用一個記錄步驟的輔助方法，實際觀察建構順序：

```csharp src=examples/oop/Architect.Oop/O02/ConstructorOrder.cs#K-constructor-order
// 自製範例：建立衍生類別物件時，欄位初始設定式與建構式的執行順序
using System;
using System.Collections.Generic;

public static class Trace
{
    public static readonly List<string> Steps = new List<string>();

    public static int Log(string step)
    {
        Steps.Add(step);
        return 0;
    }
}

public class BaseEntry
{
    protected readonly int BaseMarker = Trace.Log("基底類別的欄位初始設定式");

    public BaseEntry()
    {
        Trace.Log("基底類別建構式");
    }
}

public class ReplyEntry : BaseEntry
{
    protected readonly int ReplyMarker = Trace.Log("衍生類別的欄位初始設定式");

    public ReplyEntry() : base()
    {
        Trace.Log("衍生類別建構式");
    }

    private string _note;

    public string Note
    {
        get { return _note; }
        set
        {
            Trace.Log("物件初始設定式（設定 Note）");
            _note = value;
        }
    }
}

public static class Program
{
    public static void Main()
    {
        Trace.Steps.Clear();
        var reply = new ReplyEntry { Note = "嗨" };   // { Note = ... } 是物件初始設定式

        foreach (string step in Trace.Steps)
        {
            Console.WriteLine(step);
        }
    }
}
```

實際執行輸出（examples/oop，KV-OOP-04）：

```text
衍生類別的欄位初始設定式
基底類別的欄位初始設定式
基底類別建構式
衍生類別建構式
物件初始設定式（設定 Note）
```

注意第一行：**衍生類別的欄位初始設定式比基底建構式更早執行**，但衍生類別的建構式本體在基底建構式之後。因此在基底建構式中呼叫被衍生類別覆寫的 virtual 方法時，衍生類別的建構式本體還沒執行，這是常見的陷阱。

## 常見誤解

1. **建構式可以回傳值**：不行，沒有回傳型別。
2. **鏈結的建構式會在自己的本體之後才執行**：相反，`: this(...)` 與 `: base(...)` 指定的建構式**先**執行。
3. **MVC 的 Model Binding 會呼叫我寫的有參數建構式**：不會。MVC 5.2.9 的 `DefaultModelBinder.CreateModel` 以 `Activator.CreateInstance(type)` 建立物件 [MS50]，這個呼叫只使用無參數建構式（[Model Binding](../mvc/K-model-binding.md)）。所以作為表單輸入的 ViewModel 通常只寫屬性、不寫有參數建構式；本課程的 `GuestbookFormViewModel` 就是如此，並在 examples/mvc5 的 HTTP 測試中實際繫結成功。只有帶參數建構式的模型，繫結時丟出 MissingMethodException（UT-MB-06）；Controller 也一樣，預設 Controller Factory 建立只有帶參數建構式的 Controller 時丟出 InvalidOperationException（UT-CF-01）。
4. **欄位初始設定式一定在建構式之後執行**：相反，欄位初始設定式在建構式本體之前執行；有繼承時，衍生類別的欄位初始設定式甚至在基底建構式之前（見上方實測）。[MS38]

## 延伸與來源

- [S02-02] 建構式與多載。
- [MS12] 建構式鏈結、衍生類別建構式必須呼叫基底建構式。
- [MS38] 建構式的呼叫時機、預設建構式與完整的執行順序（本頁以 examples/oop 實測）。
- [MS50] `DefaultModelBinder.CreateModel`（ASP.NET MVC 5.2.9 原始碼）。

## 相關知識頁面

- [O02 類別與物件](O02-class-object.md)
- [O04 繼承與多型](O04-inheritance-polymorphism.md)
- [Model Binding](../mvc/K-model-binding.md)
