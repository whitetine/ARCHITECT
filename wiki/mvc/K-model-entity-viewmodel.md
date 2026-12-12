---
id: K-model-entity-viewmodel
kind: concept
title: Model、Entity、ViewModel、Service、Repository
summary: 五個常被混用的名詞：MVC 的 Model 是一個區域；Entity 對應資料表；ViewModel 對應畫面；Service 封裝使用情境；Repository 封裝資料存取，是可選的模式。
tags: [mvc, model, entity, viewmodel, service, repository]
prerequisites: [K-class-object]
related: [M03, M04, K-model-binding, K-bind-overposting, D01]
sources: [MS02, MS03, MS04, MS18, SELF]
version_scope: ASP.NET MVC 5 / EF6
status: published
updated: 2026-12-08
---

## 白話解釋

一份點餐流程裡：食材清單（Entity）、端給客人的盤子（ViewModel）、廚師的做菜步驟（Service）、管倉庫的人（Repository／DbContext）。這些都屬於「廚房」（Model 區域），但各管各的事。

## 正式定義

| 名詞 | 職責 | 是否為框架內建 | 在 Guestbook 中 | 依據 |
|---|---|---|---|---|
| Model（MVC） | 應用程式資料與商業規則的整個區域 | 概念，非型別 | Models、ViewModels、Services 資料夾的內容 | [MS02] [MS18] |
| Entity | 一個物件對應資料表一列 | EF6 以 POCO 類別表示 | `Guestbooks` | [MS04] |
| ViewModel | 專為某個 View 準備的資料 | 否，普通類別 | `GuestbookFormViewModel`、`GuestbookListItemViewModel` | [MS03] |
| Service | 使用情境的步驟（新增、編輯、回覆） | 否，開發者設計 | `GuestbookService` | SELF |
| Repository | 把資料存取包在介面後面 | 否，可選模式 | O05 的 `IGuestbookStore`；主線省略 | SELF |
| DbContext | EF6 的資料存取元件 | 是（EF6） | `GuestbookContext` | D01 |

**「Data」「UpdateData」「ReplyData」等名稱**：如果你在課堂或其他專案看到這類類別或方法名稱，它們是開發者自取的名字，不是 MVC 5 的內建型別或保留字（詳見 [M04](M04-controller-deep-dive.md) 的常見疑問）。

## 常見誤解

1. **Model = Entity**：官方入門教學把 Entity 直接當 Model 使用 [MS04]，這是教學簡化，不是定義。
2. **ViewModel 會自動和 Entity 同步**：不會。兩者之間的欄位複製由開發者撰寫（Service 中的 `new Guestbooks { Name = input.Name, ... }`，見 [M03](M03-model-deep-dive.md) 中與 examples/mvc5 同步的程式碼；UT-SVC 系列測試驗證）。
3. **一定要有 Repository 才是好架構**：Repository 是可選的；DbContext 已提供查詢與儲存功能，小型專案可以直接在 Service 使用。

## 延伸與來源

- [MS02] [MS18] Model 的定義。
- [MS03] view model 優於 ViewBag。
- [MS04] 實體類別與 DbContext（入門教學的簡化寫法）。

## 相關知識頁面

- [M03 Model 深入](M03-model-deep-dive.md)
- [M04 Controller 深入](M04-controller-deep-dive.md)
- [Model Binding](K-model-binding.md)
- [Bind 與 overposting](K-bind-overposting.md)
- [D01 資料存取](../data-access/D01-data-access-ef6.md)
