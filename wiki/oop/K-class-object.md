---
id: K-class-object
kind: concept
title: 類別、物件與實例
summary: 類別是型別的藍圖，物件是依藍圖建立在記憶體中的實例；變數存的是指向物件的參考。
tags: [oop, class, object]
prerequisites: []
related: [O01, O02, K-constructor]
sources: [S02-01, MS13, MS39, MS40, SELF]
version_scope: C# 7.3 / .NET Framework 4.8
status: published
updated: 2026-12-08
---

## 白話解釋

類別像設計圖，物件像照設計圖做出來的成品。同一張設計圖可以做出很多成品，每個成品有自己的資料。[S02-01]

在 Guestbook 案例中，`Guestbooks` 類別描述「一則留言長什麼樣子」，而每一則實際的留言（小明的、小華的）都是一個物件。

## 正式定義

| 名詞 | 定義 | 例子 |
|---|---|---|
| 類別（class） | 型別的定義，規定成員（欄位、屬性、方法、建構式等）[MS13] | `public class Guestbooks { ... }` |
| 物件（object）／實例（instance） | 依類別配置並設定好的一塊記憶體 [MS13] | `new Guestbooks()` 的結果 |
| 實例化（instantiation） | 從類別建立物件的動作，使用 `new` [S02-01] | `var g = new Guestbooks();` |
| 參考（reference） | 類別型別的變數存的不是物件本身，而是「指向物件的位置」（C# 的 class 是參考型別 [MS40]） | `var b = g;` 讓 `b`、`g` 指向同一個物件 |

```csharp sketch
// 自製範例
Guestbooks g = new Guestbooks();  // 建立物件，g 存放指向它的參考
Guestbooks h = g;                 // 沒有 new：h 與 g 指向同一個物件
h.Name = "小華";                  // g.Name 也會變成 "小華"
```

## 常見誤解

1. **類別等於物件**：類別只有一份定義；物件可以有很多個。
2. **`var b = a;` 會複製一個新物件**：對 class 而言只複製參考，兩個變數指向同一個物件；要建立新物件必須 `new`。[MS40] 對 struct（值型別）才會複製整個值。[MS39] 兩種行為都已在 examples/oop 實測（KV-OOP-02、KV-OOP-03，見 [O02](O02-class-object.md)）。
3. **Entity 類別就是「資料庫的一列」**：EF 的實體類別的物件**代表**一列資料，但物件本身在記憶體中，修改物件不會立即改資料庫（見 [DbContext 與變更追蹤](../data-access/K-dbcontext-change-tracking.md)）。

## 延伸與來源

- [S02-01] 類別與物件的入門說明。
- [MS13] 型別是藍圖、物件是記憶體區塊；成員種類清單。
- [MS39] [MS40] 值型別與參考型別；可執行的對照範例在 [O02](O02-class-object.md)。上方程式碼是示意片段，同樣的行為由 O01 練習 1 的已驗證範例實測。

## 相關知識頁面

- [O01 物件導向入門](O01-oop-intro.md)
- [O02 類別與物件](O02-class-object.md)
- [建構式](K-constructor.md)
