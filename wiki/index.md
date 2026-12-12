# ARCHITECT Wiki 索引

本檔是 Wiki 的內容目錄（content catalog），給人和 agent 查找文章用。進行 query 或 absorb 前，請先讀這份索引。

- 教學路線與先修關係的唯一來源：[curriculum.yaml](curriculum.yaml)
- 文章規範：AGENTS.md §6；文章範本：`templates/wiki-article.md`
- 時間紀錄：[log.md](log.md)；反向連結：`_backlinks.json`（自動產生）；吸收紀錄：`_absorb_log.json`（只由 `scripts/sources_tool.py` 寫入）

下方區段由 `python scripts/build.py` 自動產生，手動修改會被覆蓋，validate 也會判定為未同步。

<!-- BEGIN GENERATED: catalog（由 scripts/build.py 產生，請勿手動修改此區段） -->

## 教學路線與先修關係

### 物件導向基礎（`wiki/oop/`）

| ID | 單元 | 範圍 | 先修 | 文章狀態 |
|---|---|---|---|---|
| O01 | 物件導向入門 | 程序式與物件導向、Class / Object | — | [published](oop/O01-oop-intro.md) |
| O02 | 類別與物件 | 欄位、屬性、方法、建構子、實例化、this | O01 | [published](oop/O02-class-object.md) |
| O03 | 封裝與抽象 | 存取修飾詞、狀態約束、介面抽象 | O02 | [published](oop/O03-encapsulation-abstraction.md) |
| O04 | 繼承與多型 | is-a、virtual/override、介面實作 | O03 | [published](oop/O04-inheritance-polymorphism.md) |
| O05 | 物件協作 | has-a、組合、依賴、耦合與內聚 | O04 | [published](oop/O05-object-collaboration.md) |

### Web 基礎（`wiki/web/`）

| ID | 單元 | 範圍 | 先修 | 文章狀態 |
|---|---|---|---|---|
| W01 | Web 基礎 | Client/Server、HTTP、URL、GET/POST、Request/Response | — | [published](web/W01-web-basics.md) |
| W02 | 為何需要架構 | 混雜程式碼的重構、關注點分離 | W01 | [published](web/W02-why-architecture.md) |

### ASP.NET MVC 5（`wiki/mvc/`）

| ID | 單元 | 範圍 | 先修 | 文章狀態 |
|---|---|---|---|---|
| M01 | MVC 概念 | Model/View/Controller 職責與邊界 | O05、W02 | [published](mvc/M01-mvc-concept.md) |
| M02 | 請求生命週期 | Routing、Controller、Action、ActionResult、View | M01 | [published](mvc/M02-request-lifecycle.md) |
| M03 | Model 深入 | Domain Model、Entity、ViewModel、Service、資料存取 | M02 | [published](mvc/M03-model-deep-dive.md) |
| M04 | Controller 深入 | GET/POST、Model Binding、ModelState、Bind、PRG | M03 | [published](mvc/M04-controller-deep-dive.md) |
| M05 | View 深入 | Razor、@model、ViewData/ViewBag、Layout、PartialView | M04 | [published](mvc/M05-view-deep-dive.md) |
| M06 | 非同步更新 | AJAX、PartialViewResult、JSON、SSR/SPA 的區別 | M05 | [published](mvc/M06-async-update.md) |

### 資料存取（EF6）（`wiki/data-access/`）

| ID | 單元 | 範圍 | 先修 | 文章狀態 |
|---|---|---|---|---|
| D01 | 資料存取 | DbContext、DbSet、LINQ、Change Tracking、SaveChanges；Code First 與 Database First 差異 | M03 | [published](data-access/D01-data-access-ef6.md) |

### 架構比較（`wiki/comparisons/`）

| ID | 單元 | 範圍 | 先修 | 文章狀態 |
|---|---|---|---|---|
| C01 | 架構比較 | MVC vs 三層式架構；MVC 5 vs ASP.NET Core MVC | M01 | [published](comparisons/C01-architecture-comparison.md) |

### 實作與評量（`wiki/practice/`）

| ID | 單元 | 範圍 | 先修 | 文章狀態 |
|---|---|---|---|---|
| P01 | 留言板實作 | CRUD、表單驗證、編輯、刪除、回覆、安全性 | M05、D01 | [published](practice/P01-guestbook.md) |
| P02 | 綜合評量 | 追蹤資料流、找錯、重構、情境題 | P01、M06、C01 | [published](practice/P02-assessment.md) |

## 概念頁

- [K-bind-overposting Bind 與 overposting](mvc/K-bind-overposting.md) — Overposting 是攻擊者多送表單上沒有的欄位，讓 Model Binding 改到不該改的屬性；MVC 5 可用 Bind(Include=...) 限制，本課程主線改用 ViewModel。（published）
- [K-class-object 類別、物件與實例](oop/K-class-object.md) — 類別是型別的藍圖，物件是依藍圖建立在記憶體中的實例；變數存的是指向物件的參考。（published）
- [K-code-first-vs-database-first Code First 與 Database First](data-access/K-code-first-vs-database-first.md) — EF6 建立模型的兩種工作流程：Code First 先寫 C# 類別再產生資料庫；Database First 從既有資料庫反向產生 EDMX 模型與類別。本網站以 Code First 為主要實作教學，並保留 Database First 的對照。（published）
- [K-composition 組合（has-a）](oop/K-composition.md) — 組合是以欄位持有其他物件並把工作委派給它；比繼承鬆散，被持有的物件可以替換。（published）
- [K-constructor 建構式](oop/K-constructor.md) — 建構式在 new 時自動執行，負責讓物件一出生就處於合法狀態；可多載、可用 this() 與 base() 鏈結。（published）
- [K-coupling-cohesion 內聚與耦合](oop/K-coupling-cohesion.md) — 耦合是模組之間相互依賴的程度，內聚是模組內部各元素彼此關聯的強度；目標是健康的高內聚、低耦合。本頁並列軟體工程知識體系與教學來源的說法。（published）
- [K-csrf-antiforgery CSRF 與 AntiForgeryToken](mvc/K-csrf-antiforgery.md) — CSRF 利用瀏覽器自動附上 cookie 的特性偽造請求；MVC 5 以 @Html.AntiForgeryToken() 與 [ValidateAntiForgeryToken] 比對兩個 token 來防禦。（published）
- [K-dbcontext-change-tracking DbContext 與變更追蹤](data-access/K-dbcontext-change-tracking.md) — DbContext 只追蹤查出或加入的實體，記錄它們的狀態；SaveChanges 時才依狀態寫入資料庫。追蹤不等於已寫入。（published）
- [K-encapsulation 封裝](oop/K-encapsulation.md) — 封裝是隱藏內部狀態、只透過公開成員存取，目的在於讓物件自己守住規則；它不等於把所有成員設成 private。（published）
- [K-http-request-response HTTP 請求與回應](web/K-http-request-response.md) — 瀏覽器送出 request、伺服器回傳 response；兩者都是獨立的訊息，HTTP 本身無狀態。（published）
- [K-interface 介面](oop/K-interface.md) — 介面是一份「能做什麼」的契約；呼叫端依賴介面而非具體類別，實作就可以替換。C# 7.3 的介面成員沒有實作內容。（published）
- [K-model-binding Model Binding（模型繫結）](mvc/K-model-binding.md) — 框架在呼叫 Action 之前，依名稱把路由、查詢字串與表單的值轉成參數或物件；它不會查詢資料庫。（published）
- [K-model-entity-viewmodel Model、Entity、ViewModel、Service、Repository](mvc/K-model-entity-viewmodel.md) — 五個常被混用的名詞：MVC 的 Model 是一個區域；Entity 對應資料表；ViewModel 對應畫面；Service 封裝使用情境；Repository 封裝資料存取，是可選的模式。（published）
- [K-modelstate-validation ModelState 與伺服端驗證](mvc/K-modelstate-validation.md) — DataAnnotations 宣告規則，繫結時檢查並把錯誤寫入 ModelState；Action 以 ModelState.IsValid 決定重新顯示表單或繼續處理。本頁並列官方教學對「驗證何時發生」的兩種描述。（published）
- [K-mvc-vs-three-tier MVC 與三層式架構](comparisons/K-mvc-vs-three-tier.md) — MVC 是職責分離模式，主要組織「請求處理與畫面」；三層式架構（UI / BLL / DAL）是整個應用程式的邏輯分層；三階層部署（tier）是實體部署。三者不相等，但可以同時存在。（published）
- [K-partialview-ajax PartialView 與 AJAX](mvc/K-partialview-ajax.md) — Partial View 是伺服器端產生 HTML 片段的範本；AJAX 是瀏覽器端 JavaScript 發出請求的方式。PartialView 不會自行發送 AJAX。（published）
- [K-prg-redirecttoaction RedirectToAction 與 PRG](mvc/K-prg-redirecttoaction.md) — RedirectToAction 回傳「重新導向」結果，讓瀏覽器自己再送一次 GET；POST 成功後重新導向（Post/Redirect/Get）可避免重新整理時重送表單。（published）
- [K-razor Razor 語法](mvc/K-razor.md) — Razor 是在 HTML 中以 @ 嵌入 C# 的伺服端範本語法；它在伺服器執行，瀏覽器只收到產生的 HTML。（published）
- [K-routing Routing（路由）](mvc/K-routing.md) — Routing 依 URL 樣式決定由哪個 Controller 的哪個 Action 處理請求；MVC 5 的預設樣式是 {controller}/{action}/{id}。（published）
- [K-separation-of-concerns 關注點分離（SoC）](web/K-separation-of-concerns.md) — 依職責拆分程式，讓每段程式只關心一件事；它是 OOP 職責拆分、MVC 與分層架構共同的出發點。（published）

## 來源狀態

共 71 筆：verified 2、absorbed 64、pending 2、blocked 3。詳見 `sources/registry.json`。

<!-- END GENERATED: catalog -->
