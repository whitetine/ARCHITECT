---
id: K-interface
kind: concept
title: 介面
summary: 介面是一份「能做什麼」的契約；呼叫端依賴介面而非具體類別，實作就可以替換。C# 7.3 的介面成員沒有實作內容。
tags: [oop, interface, abstraction]
prerequisites: [K-class-object]
related: [O03, O04, O05, K-composition, K-coupling-cohesion]
sources: [S02-07, S02-06, MS13, MS37, MS50, SELF]
version_scope: C# 7.3 / .NET Framework 4.8
status: published
updated: 2026-12-09
code_verified: true
---

## 白話解釋

徵人啟事寫「需要會寫 C# 的工程師」，不會寫「需要小明」。只要符合條件，誰來都可以。介面就是這份條件：它說明需要哪些能力，不指定是誰提供。來源 S02-07 也用「公司徵工程師」的例子說明這個想法。[S02-07]

## 正式定義

- 介面宣告一組成員；類別、結構可以實作多個介面，實作即承諾提供介面中所有成員。[MS13] 介面成員預設為 public。[MS37]
- 一個類別只能繼承一個基底類別，但可以實作多個介面。
- 呼叫端只依賴介面時，可以替換成其他實作，而呼叫端不必修改。[S02-07 §變更的彈性]
- 版本：在 C# 7.3 中介面成員沒有實作內容；C# 8 起可有預設實作（本課程不使用）。

| 比較 | 介面 | 抽象類別 [S02-06] |
|---|---|---|
| 表達的關係 | 能做什麼（can-do） | 是什麼（is-a） |
| 可否有實作 | C# 7.3：否 | 可以有一般方法與抽象方法 |
| 一個類別可用幾個 | 多個 | 一個 |
| 欄位 | 不可宣告實例欄位 | 可以 |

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

實際輸出：`寄信：有新留言`、`簡訊：有新留言`（examples/oop，KV-OOP-15）。Guestbook 的例子是 O03 的 `IGuestbookStore`：`GuestbookService` 只依賴這個介面，測試時可以換成記錄呼叫的替身（KV-OOP-16）。

> 版本說明：MVC 5 範例（examples/mvc5）依決策 P3-D3 **沒有**再包一層 Repository 介面，`GuestbookService` 直接使用 EF6 的 `GuestbookContext`。介面帶來的替換彈性在 OOP 範例中示範；在 MVC 範例中，這是刻意保持簡單的取捨。

## 常見誤解

1. **介面就是「沒有內容的父類別」**：介面表達能力契約，不表達「是什麼」；兩者的設計意圖不同。
2. **用了介面就一定要用相依性注入（DI）框架**：不必。O05 的範例是手動把實作傳進建構式。DI 容器屬於進階主題。MVC 5 沒有內建 DI 容器，只提供 `DependencyResolver` 擴充點；沒有設定時，Controller 以無參數建構式建立 [MS50]（UT-CF-01、UT-CF-03 實際執行）（ASP.NET Core 才內建 DI 容器，見 [C01](../comparisons/C01-architecture-comparison.md)）。
3. **所有 C# 版本的介面都不能有實作**：C# 8 起可以，閱讀較新的文件時要注意版本。

## 延伸與來源

- [S02-07] 介面的契約觀念與替換彈性。
- [S02-06] 抽象類別。
- [MS13] 可實作多個介面；[MS37] 介面成員預設 public。
- [MS50] MVC 5.2.9 原始碼：`DefaultControllerActivator` 先詢問 `DependencyResolver`，沒有結果時以 `Activator.CreateInstance` 建立 Controller。

## 相關知識頁面

- [O03 封裝與抽象](O03-encapsulation-abstraction.md)
- [O04 繼承與多型](O04-inheritance-polymorphism.md)
- [O05 物件協作](O05-object-collaboration.md)
- [組合](K-composition.md)
- [內聚與耦合](K-coupling-cohesion.md)
