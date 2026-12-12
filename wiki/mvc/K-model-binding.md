---
id: K-model-binding
kind: concept
title: Model Binding（模型繫結）
summary: 框架在呼叫 Action 之前，依名稱把路由、查詢字串與表單的值轉成參數或物件；它不會查詢資料庫。
tags: [mvc, model-binding, form]
prerequisites: [K-http-request-response]
related: [M02, M04, K-modelstate-validation, K-bind-overposting, K-model-entity-viewmodel, K-routing, K-constructor]
sources: [MS02, MS05, MS23, MS50, MS51, S07, SELF]
version_scope: ASP.NET MVC 5.2
status: published
updated: 2026-12-08
---

## 白話解釋

瀏覽器送來的只是一串文字：`Name=小明&Content=你好`。Model Binding 是框架裡的「翻譯員」：照著你的 Action 參數清單，把文字翻成 C# 的 `string`、`int`，或整個 `GuestbookFormViewModel` 物件，再交給你的 Action。

## 正式定義

- 查詢字串與路由片段的值依名稱對應到 Action 參數（名稱不分大小寫）。[MS02]
- 表單欄位的 `name` 與 Model 屬性同名時，model binder 用表單值建立物件。[MS05] 表單資料本身以 `name=value` 配對送出。[S07]
- MVC 5 預設使用 `DefaultModelBinder`，它「把瀏覽器請求對應到資料物件」；成員包含 `BindModel`、`CreateModel`、`BindProperty`、`GetFilteredModelProperties`，以及 `OnModelUpdating`、`OnModelUpdated`、`OnPropertyValidating`、`OnPropertyValidated` 等掛鉤。[MS23]
- **值從哪裡來、誰優先**：MVC 5 預設依序查詢 ChildAction 值 → 表單 → JSON 內容 → 路由值 → 查詢字串 → 上傳檔案，先找到的優先。[MS51] 所以表單欄位 `Id` 會蓋過網址中的 `{id}`（HT-25）。

**表單 name → 屬性的對應**（以 `GuestbookFormViewModel` 為例）：

```text
POST body:  Name=小明 & Content=你好 & __RequestVerificationToken=...
                │            │                 │
                ▼            ▼                 ▼
input.Name = "小明"   input.Content = "你好"   （沒有同名屬性 → 忽略）
```

**繫結流程**（依 MVC 5.2.9 原始碼整理 [MS50]，並以直接呼叫 DefaultModelBinder 的測試驗證）：

```text
框架準備呼叫 Edit(int id, GuestbookFormViewModel input)
  ├─ id    ← 路由片段 "5" → 轉型成 int
  └─ input ← CreateModel：以 Activator.CreateInstance 建立空的 GuestbookFormViewModel（需要無參數建構式）
             BindProperty：只設定請求中「有出現」的屬性（Name、Content）
             OnModelUpdated：依 [Required] 等屬性驗證「整個模型」，錯誤寫入 ModelState
框架呼叫 Edit(5, input)  ← 這時你的程式才開始執行
```

## 常見誤解

1. **Model Binding 會查資料庫**：不會。它只處理請求中的值；查資料要在 Action 或 Service 中呼叫 EF6（AGENTS §2）。
2. **欄位要用 `id` 屬性對應**：對應依據是 HTML 的 `name` 屬性，不是 `id`。
3. **繫結失敗會讓程式當掉**：型別轉換失敗（例如 `"abc"` 轉 `int?`）會記錄在 ModelState，參數為 null，Action 仍會執行；開發者要檢查參數與 `ModelState.IsValid`。[MS50] 實測：`GET /Guestbooks/Edit/abc` 繫結結果 `id=null`、`ModelState.IsValid=False`，Action 回應 400（HT-27）。若參數是不可為 null 的 `int` 且沒有值，MVC 5 會在呼叫 Action 前丟出例外，這也是範例使用 `int?` 的原因。
4. **只會繫結我想要的欄位**：預設會繫結所有同名的公開屬性，這正是 overposting 的來源（見 [Bind 與 overposting](K-bind-overposting.md)）。
5. **ViewModel 可以只有帶參數的建構式**：`CreateModel` 以 `Activator.CreateInstance` 建立物件 [MS50]，沒有無參數建構式時丟出 MissingMethodException（UT-MB-06 實測）。ViewModel 保留無參數建構式（[建構式](../oop/K-constructor.md)）。
6. **表單上沒有的屬性會被清成 null**：不會被「清」，而是根本沒有設定：DefaultModelBinder 只繫結請求中出現的屬性 [MS50]，其他屬性維持建構後的預設值（UT-MB-03：`CreatedAt` 是 `0001-01-01`）。

## 延伸與來源

- [MS02] 查詢字串與路由片段的繫結。
- [MS05] 表單 name 與屬性的對應。
- [MS23] DefaultModelBinder 的成員。
- [MS50] MVC 5.2.9 原始碼：CreateModel、只繫結存在的屬性、OnModelUpdated 驗證、ConvertProviderResult。
- [MS51] value provider 的預設順序。
- 行為證據：UT-MB-01～06（直接呼叫 DefaultModelBinder）、HT-25、HT-27（reports/evidence/mvc5-latest.log）。
- [S07] 表單資料格式。

## 相關知識頁面

- [M02 請求生命週期](M02-request-lifecycle.md)
- [M04 Controller 深入](M04-controller-deep-dive.md)
- [ModelState 與驗證](K-modelstate-validation.md)
- [Bind 與 overposting](K-bind-overposting.md)
- [Model、Entity、ViewModel、Service、Repository](K-model-entity-viewmodel.md)
- [Routing](K-routing.md)
