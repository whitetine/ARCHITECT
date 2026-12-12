---
id: K-encapsulation
kind: concept
title: 封裝
summary: 封裝是隱藏內部狀態、只透過公開成員存取，目的在於讓物件自己守住規則；它不等於把所有成員設成 private。
tags: [oop, encapsulation, validation]
prerequisites: [K-class-object]
related: [O03, K-modelstate-validation, K-coupling-cohesion]
sources: [S02-03, S02-04, MS12, MS13, MS37, MS48, MS49, SELF]
version_scope: C# 7.3 / .NET Framework 4.8
status: published
updated: 2026-12-08
---

## 白話解釋

封裝像櫃台：資料放在後面，外面的人只能透過櫃台（公開的方法與屬性）辦事，櫃台會檢查每一筆申請。這樣「留言內容不可空白」這種規則，只要寫在櫃台一次，所有人都得遵守。

## 正式定義

- 隱藏物件的內部狀態與功能，只允許透過一組公開成員存取。[MS12]
- 以存取修飾詞控制可見範圍；類別成員預設 private。[MS13] [MS37]
- 官方建議欄位通常設為 private 或 protected，要公開的資料透過屬性或方法提供，以便驗證輸入。[MS49]
- 屬性存取子可以分別設定可見範圍，並在 `set` 中檢查值。[S02-03 §存取範圍與存取子] [MS48]

| 寫法 | 封裝程度 |
|---|---|
| `public string Content;` | 無：任何人可寫任何值 |
| `public string Content { get; set; }` | 幾乎無：只是把欄位包成屬性 |
| `public string Content { get; private set; }` + 驗證過的 `Edit()` | 有：修改只能經過類別自己的規則 |

## 常見誤解

1. **封裝 = 全部 private**：外部需要讀的資料就應該公開讀取；要保護的是「會破壞規則的寫入」。
2. **有 getter / setter 就是封裝**：`{ get; set; }` 兩邊都公開時，任何值都能寫入，與公開欄位幾乎相同（上表第二列）。封裝的關鍵是寫入路徑有沒有規則；O03 範例以 examples/oop 實測：空白內容、501 字內容都被拒絕，且失敗時狀態不變（KV-OOP-08～10）。
3. **物件內有驗證，Web 表單就不用驗證**：物件內的檢查保護程式邏輯；Web 層的驗證（DataAnnotations、ModelState）負責把錯誤回報給使用者。兩者分工不同（見 [ModelState 與驗證](../mvc/K-modelstate-validation.md)）。
4. **繼承不影響封裝**：基底類別的 protected 成員會暴露給所有衍生類別，形成強耦合；來源 S02-04 認為繼承與封裝天生有衝突。[S02-04]

## 延伸與來源

- [S02-03] 封裝與存取子；原文範例的長度條件有差 1 的邊界錯誤，本專案範例已修正。
- [S02-04] 繼承對封裝的影響。
- [MS12] [MS13] [MS37] 官方定義與存取修飾詞。
- [MS48] 屬性與存取子；[MS49] 欄位的存取層級建議。

## 相關知識頁面

- [O03 封裝與抽象](O03-encapsulation-abstraction.md)
- [ModelState 與驗證](../mvc/K-modelstate-validation.md)
- [內聚與耦合](K-coupling-cohesion.md)
