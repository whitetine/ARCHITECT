---
id: O01
kind: lesson
title: 物件導向入門
summary: 從「資料和函式分開放」的程序式寫法出發，理解物件導向為什麼把資料與行為包在一起，以及類別與物件的差別。
tags: [oop, class, object, guestbook]
prerequisites: []
related: [K-class-object, O02, M01]
sources: [S02, S02-01, MS13, MS12, SELF]
version_scope: C# 7.3 / .NET Framework 4.8
status: published
updated: 2026-12-08
code_verified: true
---

## 學習目標

讀完本單元，你應該能夠：

1. 用自己的話說出程序式（procedural）與物件導向（Object-Oriented Programming，OOP）寫法的差別。
2. 區分類別（class）與物件（object），並說出「實例化（instantiation）」是什麼。
3. 看懂一段 C# 程式碼中，物件在哪一行被建立、方法由誰呼叫。
4. 知道物件導向的四個原則（抽象、封裝、繼承、多型）分別會在哪個單元學到。

## 先修知識

- 會寫基本的 C# 或任一程式語言：變數、`if`、迴圈、函式（方法）呼叫與回傳值。
- 不需要任何物件導向經驗。本單元會從零開始說明。

## 白話解釋

想像你要寫一個留言板（Guestbook）。每一則留言有「留言者名稱」和「內容」，還有一些規則，例如「內容不能是空的」。

**程序式的想法**像一張待辦清單：資料放在一堆變數或陣列裡，處理資料的函式放在另一邊。要顯示留言時，就把名稱和內容當參數傳給 `PrintMessage(name, content)`。資料和規則分開放，誰都可以改資料。

**物件導向的想法**是把「一則留言」當成一個東西：它自己帶著名稱與內容，也自己知道怎麼產生預覽文字、怎麼檢查內容是否合法。程式的其他部分不必知道細節，只要請這則留言「把預覽給我」。

**比喻：設計圖與房子。** 類別像建築設計圖，規定房子有幾個房間、門開在哪裡；物件是照設計圖蓋出來的一棟棟房子。同一張設計圖可以蓋很多棟，每棟住著不同的人（各自的資料）。[S02-01]

> 比喻的限制：房子蓋好就不會動，但物件除了資料，還有「行為」（方法）可以被呼叫；而且設計圖本身在 C# 裡也可以有一些「屬於設計圖、不屬於任何一棟房子」的成員（static 成員），這點在比喻中看不出來，O02 會再說明。

## 正式定義

- **類別（class）**：一種型別的定義，像藍圖一樣規定這個型別「有哪些資料、能做哪些事」。C# 的型別定義（class、struct 等）都扮演藍圖的角色。[MS13]（MS13 也列出 record，但 record 是 C# 9 才有的語法，本課程使用的 C# 7.3 不支援。）
- **物件（object）**：依照藍圖在記憶體中配置並設定好的一塊資料。[MS13] 一個物件也稱為該類別的一個**實例（instance）**。
- **實例化（instantiation）**：從類別建立物件的動作，C# 使用 `new` 關鍵字。[S02-01]
- **成員（member）**：類別裡宣告的東西，例如欄位（field）、屬性（property）、方法（method）、建構式（constructor）。C# 沒有全域變數或全域函式，連程式進入點 `Main` 也要寫在類別裡。[MS13]
- **物件導向的四個原則**：抽象（abstraction）、封裝（encapsulation）、繼承（inheritance）、多型（polymorphism）。[MS12] 本課程依序在 O03（封裝與抽象）、O04（繼承與多型）介紹。

## 為何需要

程序式寫法在小程式裡完全可行；問題出在程式變大以後：

1. **資料散落**：留言的名稱、內容、時間如果放在三個平行陣列，新增一個欄位就要改所有用到陣列的地方，而且很容易對錯索引。
2. **規則重複**：「內容不能是空的」如果寫在每個用到內容的函式裡，改規則時要找遍全部程式碼。
3. **誰都能改資料**：資料是公開的變數，任何一段程式都可能把它改壞，出錯時很難追。

物件導向讓「資料」和「守護這份資料的規則」待在同一個地方。後續的 MVC（M01）也是在這種「把職責放到對的地方」的思考上建立的，但 MVC 本身並不要求一定要用 OOP，兩者是不同層次的概念（見 [M01 常見誤解](../mvc/M01-mvc-concept.md#常見誤解)）。

本系列教學來源也是從公司新人訓練的整理出發，強調先理解物件導向的「為什麼」再學語法。[S02]

## 範例：同一個留言功能的兩種寫法

以下為自製範例（SELF），沿用全課程的 Guestbook 案例。類別名稱 `Guestbooks` 依課程統一命名（AGENTS §7），一個 `Guestbooks` 物件代表**一則**留言。

**寫法 A：程序式**

```csharp src=examples/oop/Architect.Oop/O01/ProceduralGuestbook.cs#O01-procedural
// 自製範例：程序式寫法（資料與函式分開）
using System;

public static class ProceduralGuestbook
{
    public static string MakePreview(string name, string content)
    {
        if (content.Length > 10)
        {
            content = content.Substring(0, 10) + "…";
        }
        return name + "：" + content;
    }

    public static void Main()
    {
        string[] names = { "小明", "小華" };
        string[] contents = { "大家好，這是我的第一則留言！", "Hi" };

        for (int i = 0; i < names.Length; i++)
        {
            Console.WriteLine(MakePreview(names[i], contents[i]));
        }
    }
}
```

**寫法 B：物件導向**

```csharp src=examples/oop/Architect.Oop/O01/OopGuestbook.cs#O01-oop
// 自製範例：物件導向寫法（資料與行為放在同一個類別）
using System;

public class Guestbooks
{
    public string Name;      // 欄位：留言者名稱（O03 會改成屬性並加上保護）
    public string Content;   // 欄位：留言內容

    public string MakePreview()
    {
        string text = Content.Length > 10 ? Content.Substring(0, 10) + "…" : Content;
        return Name + "：" + text;
    }
}

public static class Program
{
    public static void Main()
    {
        Guestbooks first = new Guestbooks();   // 實例化：建立第一個物件
        first.Name = "小明";
        first.Content = "大家好，這是我的第一則留言！";

        Guestbooks second = new Guestbooks();  // 同一個類別，再建立另一個物件
        second.Name = "小華";
        second.Content = "Hi";

        Console.WriteLine(first.MakePreview());
        Console.WriteLine(second.MakePreview());
    }
}
```

## 逐步解說

以寫法 B 為例，依執行順序追蹤：

| 步驟 | 程式碼 | 發生了什麼 | 由誰負責 |
|---|---|---|---|
| 1 | `Main()` 開始 | .NET 執行環境呼叫程式進入點 `Main` | 執行環境（框架） |
| 2 | `new Guestbooks()` | 在記憶體配置一個新物件，欄位先是預設值（`string` 為 `null`），把物件的參考存進變數 `first` | 開發者寫 `new`，配置記憶體由執行環境完成 |
| 3 | `first.Name = "小明"` | 修改 `first` 這個物件自己的 `Name` 欄位 | 開發者 |
| 4 | `new Guestbooks()` 第二次 | 建立**另一個**物件，存進 `second`；它和 `first` 的資料互不影響 | 開發者 |
| 5 | `first.MakePreview()` | `Main` 呼叫 `first` 的方法；方法內的 `Name`、`Content` 指的是 `first` 自己的資料 | 開發者寫呼叫；方法本體也是開發者寫的 |
| 6 | `return Name + "：" + text` | 回傳字串給呼叫者（`Main`） | — |
| 7 | `Console.WriteLine(...)` | `Main` 把回傳值交給 `Console.WriteLine` 印出 | .NET 類別庫 |

重點：

- **物件在哪裡建立？** 第 2、4 步的 `new`。
- **資料從哪裡來？** 這個例子是 `Main` 直接寫死；到 MVC 單元，資料會改從使用者送出的表單來（M04）。
- **資料何時改變？** 第 3 步指定欄位時。注意寫法 B 的欄位是 `public`，任何人都能改，O03 會說明為什麼要改用屬性與封裝。
- **方法由誰呼叫？** `Main` 呼叫 `first.MakePreview()`；呼叫時必須透過某個物件（`first.`），方法才知道要用哪一份資料。

## 常見誤解

1. **「有寫 class 就是物件導向。」** 寫法 A 也有 `class`，但它把所有東西寫成 `static` 方法，資料仍然由呼叫者傳來傳去。物件導向的重點是讓物件「擁有」資料並負責自己的規則，而不只是語法上有沒有 class。
2. **「類別就是物件。」** 類別是藍圖，物件是依藍圖建立的實例。`Guestbooks` 是類別，`first`、`second` 才是物件。[S02-01]
3. **「物件導向一定比程序式好。」** 小型腳本用程序式更直接。物件導向的好處在程式變大、需求常改時才明顯。這是工程取捨，不是對錯。
4. **「MVC 一定要用物件導向。」** MVC 是職責分離的模式，不要求一定用 OOP；只是 ASP.NET MVC 5 以 C# 撰寫，所以實務上會大量使用類別。詳見 M01。

## 練習與解析

**練習 1**：下列程式執行後印出什麼？

```csharp src=examples/oop/Architect.Oop/O01/OopGuestbook.cs#O01-alias
Guestbooks a = new Guestbooks();
a.Name = "A";
a.Content = "1234567890123";
Guestbooks b = a;
b.Name = "B";
Console.WriteLine(a.MakePreview());
```

> **解析**：印出 `B：1234567890…`（已在 examples/oop 實際執行驗證，KV-OOP-02）。`Guestbooks b = a;` 沒有建立新物件（沒有 `new`），只是讓 `b` 也指向同一個物件，所以改 `b.Name` 就是改 `a` 指向的那個物件。內容超過 10 個字，只保留前 10 個字再加「…」。

**練習 2**：在寫法 A 中新增「留言時間」需要改哪些地方？在寫法 B 呢？

> **解析**：寫法 A 要新增一個平行陣列、修改 `MakePreview` 的參數，以及所有呼叫 `MakePreview` 的地方。寫法 B 只要在 `Guestbooks` 類別加一個欄位，需要時在 `MakePreview` 內使用即可；呼叫端 `first.MakePreview()` 不必修改。

**練習 3**：下列敘述哪一個正確？(a) 一個類別只能建立一個物件 (b) 物件是依類別配置的記憶體區塊 (c) `new` 會建立新的類別

> **解析**：(b)。一個類別可以建立任意多個物件；`new` 建立的是物件（實例），不是類別。[MS13]

## 重點整理

- 程序式把資料和函式分開；物件導向把資料與操作它的行為放在同一個類別。
- 類別是藍圖，物件是實例；`new` 負責實例化。
- 呼叫實例方法要透過物件，方法裡使用的是該物件自己的資料。
- 四個原則（抽象、封裝、繼承、多型）會在 O03、O04 學到。
- 物件導向是工程取捨，也不是 MVC 的必要條件。

## 延伸與來源

- [S02] 系列前言：說明系列的寫作背景（新人訓練筆記）與各篇主題。
- [S02-01] 類別與物件：設計圖與實體的說法、`new` 的用法。注意：原文範例有大小寫不一致、少分號的問題，本頁改寫為可讀的自製範例。
- [MS13] 型別是藍圖、物件是記憶體區塊；C# 沒有全域變數與全域方法。
- [MS12] 物件導向四原則的官方說法。注意：該頁程式碼使用 C# 8 以上語法，本課程只取其概念。
- 指定來源 S01（另一篇物件導向概念文章）目前無法取得（blocked），本頁沒有引用其內容。

## 相關知識頁面

- [類別與物件（概念頁）](K-class-object.md)：類別、物件、實例、參考的精簡定義。
- 下一單元：[O02 類別與物件](O02-class-object.md)：欄位、屬性、方法、建構式。
- 跨單元：[M01 MVC 概念](../mvc/M01-mvc-concept.md)：物件導向與 MVC 的關係。
