---
id: K-composition
kind: concept
title: 組合（has-a）
summary: 組合是以欄位持有其他物件並把工作委派給它；比繼承鬆散，被持有的物件可以替換。
tags: [oop, composition, dependency]
prerequisites: [K-class-object]
related: [O04, O05, K-interface, K-coupling-cohesion]
sources: [S02-04, S02-07, MS50, SELF]
version_scope: C# 7.3 / .NET Framework 4.8
status: published
updated: 2026-12-08
---

## 白話解釋

汽車「有」引擎，而不是「是」引擎。引擎壞了可以換一顆，車子還是同一台車。組合就是這種「有一個、並請它幫忙做事」的關係。

## 正式定義

- 類別 A 以欄位持有類別 B（或介面 B）的物件，A 的方法把部分工作交給 B 完成，稱為 A 組合 B（has-a）。
- 與繼承（is-a）比較：

| | 繼承 | 組合 |
|---|---|---|
| 關係 | B 是一種 A | A 有一個 B |
| 耦合 | 強：基底類別的變動直接影響衍生類別 [S02-04] | 較弱：只依賴 B 公開的成員 |
| 替換 | 編譯時決定，不能換 | 可以傳入不同的實作（尤其是 B 為介面時）[S02-07] |

```csharp sketch
// 自製範例（示意片段；完整、已執行的版本見 O05，KV-OOP-16、KV-OOP-17）
public class GuestbookService
{
    private readonly IGuestbookStore _store;           // has-a
    public GuestbookService(IGuestbookStore store) { _store = store; }
    public void Post(Guestbooks entry) { _store.Add(entry); }  // 委派
}
```

## 常見誤解

1. **組合一定優於繼承**：真正的 is-a 關係用繼承很自然；組合適合「只是需要對方的能力」的情況。
2. **組合就是把所有東西 new 在自己裡面**：在類別內部 `new` 具體類別，會讓兩者綁死。把依賴由建構式傳入、並以介面為型別，才能真正替換。

   對照 MVC 5 範例：`GuestbooksController` 在欄位初始設定式中 `new GuestbookContext()`，再把它傳給 `GuestbookService` 的建構式。Service 這一層是「由建構式傳入」；Controller 這一層則是自己 `new`，因為 MVC 5 沒有設定 DI 時，Controller 只能以無參數建構式建立 [MS50]。這是本課程為了不引入 DI 容器所做的取捨（AGENTS §5：避免一開始引入複雜 DI），不是組合的最佳寫法。

## 延伸與來源

- [S02-04] 繼承造成強耦合、神之物件的反例。
- [S02-07] 依賴介面、保留替換彈性。
- 組合 / 繼承的比較表為本專案整理（SELF）。
- [MS50] MVC 5.2.9 原始碼中 Controller 的建立方式（`DefaultControllerActivator`）。

## 相關知識頁面

- [O04 繼承與多型](O04-inheritance-polymorphism.md)
- [O05 物件協作](O05-object-collaboration.md)
- [介面](K-interface.md)
- [內聚與耦合](K-coupling-cohesion.md)
