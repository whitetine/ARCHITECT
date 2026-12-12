---
id: K-mvc-vs-three-tier
kind: concept
title: MVC 與三層式架構
summary: MVC 是職責分離模式，主要組織「請求處理與畫面」；三層式架構（UI / BLL / DAL）是整個應用程式的邏輯分層；三階層部署（tier）是實體部署。三者不相等，但可以同時存在。
tags: [comparisons, architecture, mvc, n-layer, layer, tier]
prerequisites: [K-separation-of-concerns]
related: [C01, M01, M03, K-model-entity-viewmodel]
sources: [MS22, MS18, SELF]
version_scope: 架構概念，與框架版本無關
status: published
updated: 2026-12-08
---

## 白話解釋

「MVC 是不是三層式架構？」就像問「廚房分成『備料、烹調、擺盤』是不是等於餐廳分成『外場、廚房、倉庫』」。都是分工，但分的是不同的東西，而且一個分法可以套在另一個分法的裡面。

> 比喻的限制：真實專案的層數與命名不固定；MVC 的 Model 也可能跨到商業邏輯層。

## 正式定義

| | MVC | 三層式架構（N-Layer） | 三階層部署（N-Tier） |
|---|---|---|---|
| 是什麼 | 架構模式：Model、View、Controller 三組元件 [MS18 §MVC pattern] | 邏輯分層：UI、BLL、DAL [MS22 §Traditional "N-Layer" architecture applications] | 實體部署目標：不同的伺服器或程序 [MS22 §What are layers?] |
| 回答的問題 | 一次請求由誰接收、誰準備資料、誰產生畫面 | 程式碼放在哪一層、哪一層可以呼叫哪一層 | 程式實際在哪幾台機器上執行 |
| 依賴規則 | View 與 Controller 依賴 Model，Model 不依賴兩者 [MS18] | UI → BLL → DAL，UI 不直接呼叫 DAL [MS22] | 不規定程式碼結構 |

常見組合（開發者設計的選擇，不是框架規定）：

```text
UI layer ─┬─ Controller ┐
          ├─ View       ├─ MVC
          └─ ViewModel  ┘
BLL ────── Service（以及廣義 Model 的商業規則）
DAL ────── DbContext / 資料存取類別
```

examples/mvc5 是這種組合的一個實例：**一個** Visual Studio 專案（一個 layer 一個資料夾：Controllers、Views、ViewModels 屬於 UI；Services 是 BLL；Data 是 DAL；Models 放跨層共用的實體），開發時全部跑在同一台電腦的 IIS Express，資料庫是同一台電腦的 LocalDB。所以它有三個 layer、只有一個專案，部署上是單一機器。這是專案的組織選擇，不是 MVC 5 的規定。

## 三個問題的答案

1. **MVC 是否等於三層式架構？** 不等於。MVC 不規定資料存取要放在哪裡；三層式架構不規定畫面怎麼產生。（AGENTS §2）
2. **MVC 的 M 是不是 DAL？** 不是。Model 代表應用程式狀態與商業邏輯 [MS18 §Model Responsibilities]，範圍依架構而異；DAL 只負責資料存取。
3. **三層就要三台伺服器嗎？** 不用。layer 是邏輯分離；N-Layer 部署在單一 tier 很常見。[MS22 §What are layers?]

## 常見誤解

1. **把 Controller 叫做「商業邏輯層」**：Controller 處理使用者互動並選擇 View [MS18 §Controller Responsibilities]；商業規則應移出 Controller。[MS18]
2. **「我們沒有 Service，所以不是 MVC」**：MVC 不要求 Service；Service 是分層設計的選擇。
3. **「分了三個專案就是三層部署」**：專案（.csproj）是程式碼組織；部署幾台機器是 tier 的問題。

## 延伸與來源

- [MS22] Layer 與 tier、傳統 N-Layer 的依賴規則與缺點。
- [MS18] MVC 模式的職責與依賴方向（概念部分與框架無關）。

## 相關知識頁面

- [C01 架構比較](C01-architecture-comparison.md)
- [M01 MVC 概念](../mvc/M01-mvc-concept.md)
- [M03 Model 深入](../mvc/M03-model-deep-dive.md)
- [Model、Entity 與 ViewModel](../mvc/K-model-entity-viewmodel.md)
- [關注點分離](../web/K-separation-of-concerns.md)
