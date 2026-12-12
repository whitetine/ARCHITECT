---
id: K-separation-of-concerns
kind: concept
title: 關注點分離（SoC）
summary: 依職責拆分程式，讓每段程式只關心一件事；它是 OOP 職責拆分、MVC 與分層架構共同的出發點。
tags: [architecture, separation-of-concerns, oop, mvc]
prerequisites: []
related: [W02, O05, M01, K-coupling-cohesion, K-mvc-vs-three-tier]
sources: [MS22, MS18, MS03, S04, S02-07, SELF]
version_scope: 與框架無關的設計原則
status: published
updated: 2026-12-08
---

## 白話解釋

廚房裡切菜的人不管收銀，收銀的人不管洗碗。每個人只處理自己的事，出了問題也知道去找誰。關注點分離就是在程式裡做同樣的分工。

## 正式定義

- 依職責或關注點拆分應用程式，讓程式碼庫有條理、容易找到功能的實作位置。[MS22 §What are layers?]
- MVC 架構模式以 Model、View、Controller 三組元件達成關注點分離。[MS18]
- 在 ASP.NET MVC 5 的教學中：View 不應執行商業邏輯或直接存取資料庫，只處理 Controller 提供的資料。[MS03]

**OOP ↔ SoC ↔ MVC 的關係**（SELF 整理）：

| 層次 | 拆分的單位 | 例子 |
|---|---|---|
| 類別層級（OOP） | 類別與介面 | `Guestbooks`、`GuestbookService`、`IGuestbookStore`（O05）[S02-07] |
| 呈現層級（MVC） | Model / View / Controller | `GuestbooksController`、`Index.cshtml`（M01） |
| 應用程式層級（分層） | UI / 商業邏輯 / 資料存取 | 三層式架構（C01）[MS22] |

三者是同一個原則在不同尺度的應用，不能互相替代。

## 常見誤解

1. **SoC = MVC**：MVC 只是實現 SoC 的一種模式。
2. **檔案分開就是 SoC**：把 SQL 從 View 搬到 Controller，只是換了位置，關注點仍然混在 Controller 裡。
3. **SoC 越細越好**：拆分有理解成本，要依專案規模取捨。來源 S04 也提醒，MVC 的出發點是程式碼變亂才需要整理。[S04]

## 延伸與來源

- [MS22 §What are layers?] 分層與 SoC。
- [MS18] MVC 模式與 SoC（ASP.NET Core 文件，概念與框架無關）。
- [MS03] MVC 5 中 View 的職責限制。
- [S04] 從混雜程式碼重構的動機。
- [S02-07] 依賴介面以達成關注點分離。

## 相關知識頁面

- [W02 為何需要架構](W02-why-architecture.md)
- [O05 物件協作](../oop/O05-object-collaboration.md)
- [M01 MVC 概念](../mvc/M01-mvc-concept.md)
- [內聚與耦合](../oop/K-coupling-cohesion.md)
- [MVC 與三層式架構](../comparisons/K-mvc-vs-three-tier.md)
