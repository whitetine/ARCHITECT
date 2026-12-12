---
id: O02
kind: lesson
title: 類別與物件
summary: 拆解一個 C# 類別的組成：欄位、屬性、方法、建構式與 this，並把 Guestbook 留言寫成第一個完整的純 C# 類別。
tags: [oop, class, constructor, property, guestbook]
prerequisites: [O01]
related: [K-class-object, K-constructor, O03]
sources: [S02-01, S02-02, S02-03, MS13, MS12, MS38, MS39, MS40, MS48, MS49, SELF]
version_scope: C# 7.3 / .NET Framework 4.8
status: published
updated: 2026-12-08
code_verified: true
---

## 學習目標

1. 說出欄位（field）、屬性（property）、方法（method）、建構式（constructor）各自的用途。
2. 用建構式在建立物件時就給定必要資料，並解釋 `this` 指的是誰。
3. 認識多載（overload）與建構式鏈結 `: this(...)`。
4. 區分「屬於物件」的成員與「屬於類別」的 `static` 成員。
5. 說出值型別（struct）與參考型別（class）在指派時的差別。

## 先修知識

- [O01 物件導向入門](O01-oop-intro.md)：類別與物件、`new`。
- C# 基本型別：`string`、`int`、`DateTime`。

## 白話解釋

把一個類別想成一張「留言卡」的格式：

- **欄位**是卡片上的格子，用來存資料。
- **屬性**是格子的「窗口」：外面的人透過窗口讀寫格子，窗口可以決定要不要讓人寫、寫的值合不合規定。
- **方法**是這張卡片會做的事，例如「產生預覽文字」。
- **建構式**是「開卡手續」：一張新卡片誕生時一定要先做的事，例如寫上名稱與建立時間。
- **this** 是卡片指著自己說「我的」。

## 正式定義

- **欄位**：直接宣告在類別（或 struct）中的變數，儲存物件的狀態。官方建議欄位通常設為 private 或 protected，要公開的資料改用屬性或方法提供，才能加入驗證。[MS49]
- **屬性**：提供 `get` / `set` 存取子（accessor）的成員，外部用起來像欄位，實際上是方法；可寫成自動實作屬性 `public string Name { get; set; }`，由編譯器產生隱藏的欄位。get 與 set 可以有不同的存取層級（例如 `private set`）。[S02-03] [MS48] 會在 O03 深入。
- **方法**：物件的行為。實例方法透過物件呼叫（`entry.MakePreview()`）。
- **建構式**：與類別同名、沒有回傳型別的特殊方法，在 `new` 時由執行環境呼叫，用來設定初始狀態。[S02-02] [MS38] 有繼承時，欄位初始設定式與基底建構式的執行順序見 [建構式（概念頁）](K-constructor.md)。
- **多載**：同名的方法或建構式，以不同的參數清單區分。[S02-02 §多載]
- **建構式鏈結**：`: this(...)` 讓一個建構式先呼叫同類別的另一個建構式，初始化邏輯只寫一次。[S02-02] [MS12]
- **預設建構式**：類別沒有宣告任何建構式時，編譯器會提供一個無參數建構式；一旦自行宣告建構式，編譯器就不再自動產生。[MS12] [MS38]（本頁練習 1 以實際編譯驗證：錯誤 CS1729。）
- **this**：在實例成員中代表「目前這個物件」。
- **static 成員**：屬於類別本身、不屬於任何一個物件，透過類別名稱存取。[MS13]
- **值型別與參考型別**：`struct`（以及 `int`、`DateTime` 等）是值型別，變數直接包含資料，指派時複製整個值；`class` 是參考型別，變數儲存的是指向物件的參考，指派時只複製參考，兩個變數會指向同一個物件。[MS39] [MS40] 本課程的 `Guestbooks` 是 class，所以 O01 練習 1 的 `b = a` 不會建立新物件。

## 為何需要

O01 的寫法 B 先 `new Guestbooks()`，再一行一行設定 `Name`、`Content`。如果呼叫者忘了設定 `Content`，`MakePreview()` 會因為 `Content` 是 `null` 而發生例外。

建構式把「一則留言至少要有名稱與內容」變成語法上的要求：不給這兩個值就建不出物件。這是讓物件「一出生就是合法狀態」的第一步，O03 會再加上驗證規則。

## 範例：Guestbook 演進第 1 步：純 C# 類別

```csharp src=examples/oop/Architect.Oop/O02/Guestbooks.cs#O02-guestbooks
// 自製範例：Guestbook 演進第 1 步（純 C#，尚無驗證；驗證在 O03 加入）
using System;

public class Guestbooks
{
    // 屬性（自動實作）：外部可以讀，也可以寫
    public string Name { get; set; }
    public string Content { get; set; }

    // 屬性：外部只能讀，只能在類別內部設定
    public DateTime CreatedAt { get; private set; }

    // static 欄位：屬於類別，所有物件共用（用來數「總共建立了幾則」）
    public static int CreatedCount;

    // 建構式 1：呼叫者給名稱與內容
    public Guestbooks(string name, string content)
    {
        this.Name = name;          // this.Name 是屬性；name 是參數
        this.Content = content;
        this.CreatedAt = DateTime.Now;
        CreatedCount++;            // static 成員不需要 this
    }

    // 建構式 2（多載）：沒給名稱時當作「匿名」，交給建構式 1 處理
    public Guestbooks(string content) : this("匿名", content)
    {
    }

    // 方法：產生預覽文字
    public string MakePreview(int maxLength)
    {
        string text = Content.Length > maxLength ? Content.Substring(0, maxLength) + "…" : Content;
        return Name + "：" + text;
    }

    // 多載的方法：不給長度時預設 10
    public string MakePreview()
    {
        return MakePreview(10);
    }
}

public static class Program
{
    public static void Main()
    {
        var a = new Guestbooks("小明", "大家好，這是我的第一則留言！");
        var b = new Guestbooks("路過看看");

        Console.WriteLine(a.MakePreview());      // 小明：大家好，這是我的第一…
        Console.WriteLine(b.MakePreview(20));    // 匿名：路過看看
        Console.WriteLine(Guestbooks.CreatedCount); // 2
    }
}
```

**對照：值型別與參考型別的指派**（第二個自製範例，與上面的類別無關）

```csharp src=examples/oop/Architect.Oop/O02/ValueAndReference.cs#O02-value-reference
// 自製範例：值型別（struct）與參考型別（class）的指派差異
using System;

public struct PointValue          // struct：值型別
{
    public int X;
}

public class PointObject          // class：參考型別
{
    public int X;
}

public static class Program
{
    public static void Main()
    {
        PointValue v1 = new PointValue();
        v1.X = 1;
        PointValue v2 = v1;        // 複製整個值：v2 是另一份資料
        v2.X = 99;
        Console.WriteLine("struct：v1.X = " + v1.X + "，v2.X = " + v2.X);

        PointObject o1 = new PointObject();
        o1.X = 1;
        PointObject o2 = o1;       // 複製的是「參考」：o1、o2 指向同一個物件
        o2.X = 99;
        Console.WriteLine("class：o1.X = " + o1.X + "，o2.X = " + o2.X);
    }
}
```

實際執行輸出（examples/oop，KV-OOP-03）：

```text
struct：v1.X = 1，v2.X = 99
class：o1.X = 99，o2.X = 99
```

`v2 = v1` 複製了整個 struct，所以改 `v2.X` 不影響 `v1`；`o2 = o1` 只複製參考，兩個變數指向同一個物件。

## 逐步解說

追蹤 `var b = new Guestbooks("路過看看");`：

1. 編譯器依參數個數與型別，選出只有一個 `string` 參數的建構式 2（多載解析）。
2. 建構式 2 有 `: this("匿名", content)`，所以**在執行自己的大括號之前**，先呼叫建構式 1，參數 `name` 為 `"匿名"`、`content` 為 `"路過看看"`。
3. 建構式 1 設定 `Name`、`Content`、`CreatedAt`，並把 `static` 的 `CreatedCount` 加 1。
4. 回到建構式 2 的大括號（空的），建立完成，`new` 運算式回傳物件的參考，存入變數 `b`。

追蹤 `b.MakePreview(20)`：

1. `Main` 透過 `b` 呼叫方法，參數 `maxLength` 為 20。
2. 方法內的 `Content` 是 `b` 這個物件的 `Content`（等於 `this.Content`）。
3. 內容只有 4 個字，不需截斷，回傳 `"匿名：路過看看"` 給 `Main`，再交給 `Console.WriteLine`。

`this` 的用途：建構式 1 的參數 `name` 與屬性 `Name` 名稱只差大小寫。寫 `this.Name` 可以明確表示「這個物件的屬性」。在這裡省略 `this` 也能編譯，因為 C# 區分大小寫；但當參數與成員**完全同名**時，就必須用 `this.` 區分。

## 常見誤解

1. **「建構式可以有回傳型別。」** 不行。寫了回傳型別（包括 `void`）就變成普通方法，不再是建構式。[S02-02]
2. **「宣告了有參數的建構式，`new Guestbooks()` 仍然可以用。」** 不行。一旦自行宣告建構式，編譯器就不再產生無參數的預設建構式。[MS12] 到 MVC 單元時這點很重要：Model Binding 預設需要能建立物件（見 [Model Binding](../mvc/K-model-binding.md)），所以 ViewModel 通常保留無參數建構式。
3. **「在建構式裡可以隨意使用其他欄位的值。」** 要注意順序：欄位在被賦值之前是預設值。來源 S02-02 的卡牌範例就在等級尚未設定時用等級計算攻擊力，算出的結果是 0。[S02-02]
4. **「static 欄位每個物件各一份。」** 相反，static 成員整個類別只有一份。

## 練習與解析

**練習 1**：以下程式哪一行無法編譯？為什麼？

```csharp src=examples/oop/compile-fail/O02-missing-ctor.cs#O02-exercise-ctor
var c = new Guestbooks();
var d = new Guestbooks("小美", "嗨");
```

> **解析**：第一行。`Guestbooks` 宣告了建構式，編譯器不再提供無參數建構式，也沒有任何建構式接受 0 個參數。實際以 C# 7.3 編譯得到錯誤 **CS1729**（「Guestbooks」未包含接受 0 個引數的建構函式）。

**練習 2**：加入第三個建構式，讓呼叫者可以指定建立時間（用於匯入舊資料）。要求：初始化邏輯不可重複寫兩份。

> **解析**（其中一種寫法）：把設定邏輯集中在參數最多的建構式，其他建構式用 `: this(...)` 鏈結過去。
>
> ```csharp src=examples/oop/Architect.Oop/O02/ExerciseAnswers.cs#O02-exercise-chain
> public Guestbooks(string name, string content) : this(name, content, DateTime.Now) { }
>
> public Guestbooks(string name, string content, DateTime createdAt)
> {
>     Name = name;
>     Content = content;
>     CreatedAt = createdAt;
>     CreatedCount++;
> }
> ```

**練習 3**：`CreatedAt` 為什麼用 `{ get; private set; }` 而不是 `{ get; set; }`？

> **解析**：建立時間應該在建立物件時決定，之後外部不該修改。`private set` 讓外部只能讀取，只有類別內部可以設定。這是封裝的雛形，O03 會正式說明。

## 重點整理

- 欄位存資料；屬性是存取資料的窗口；方法是行為；建構式是建立物件時的初始化。
- 建構式與類別同名、沒有回傳型別；可多載，可用 `: this(...)` 鏈結。
- 自行宣告建構式後，編譯器不再提供無參數預設建構式。
- `this` 指目前物件；`static` 成員屬於類別本身。
- Guestbook 第 1 步：`Guestbooks` 類別有屬性、建構式與方法，但還沒有驗證。

## 延伸與來源

- [S02-01] 類別、物件、欄位與方法的入門介紹。
- [S02-02 §建構式] [S02-02 §多載] 建構式與多載；本頁另外指出原文範例的初始化順序問題。
- [MS12] 自行定義建構式後不再產生預設建構式；`: this()` 與 `: base()`。
- [MS13] 成員種類清單、static 成員。
- [MS38] 建構式的呼叫時機與預設建構式；[MS48] 屬性與存取子；[MS49] 欄位。
- [MS39] [MS40] 值型別與參考型別的指派差異（以 examples/oop 實測）。

## 相關知識頁面

- [類別、物件與實例](K-class-object.md)
- [建構式](K-constructor.md)
- 下一單元：[O03 封裝與抽象](O03-encapsulation-abstraction.md)
