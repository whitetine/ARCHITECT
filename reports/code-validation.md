# 程式碼驗證矩陣（code-validation）

> 由 scripts/report_code_validation.py 依實際檔案產生（Phase 3 建立，Phase 4 更新：2026-12-09）。「已編譯」與「已執行」只依 `reports/evidence/*-latest.json` 中雜湊相符的建置紀錄與測試編號判定；
> 一個專案建置成功**不代表**所有 Wiki 片段都已驗證：只有內容與範例檔區域逐字一致（validate 的 ART_CODE_SRC_* 檢查）且雜湊相符的區塊才算「已編譯」。

## 統計

- Wiki 中的 C# / Razor / JavaScript 區塊共 73 個。
- 與範例檔同步並有建置證據（verified）：53；預期編譯失敗且錯誤碼相符：3；JavaScript 已同步但未在瀏覽器執行：0；JavaScript 已在真實瀏覽器測試：1。
- 示意片段（sketch，未編譯）：10；改寫自官方範例的示意：1；反例：2；對照用（core / efcore / modern，未編譯）：3。
- 未標示、不同步或缺少證據：0。

建置環境：Visual Studio Community 2022、MSBuild 17.14.40.60911、Roslyn csc 4.14.0（LangVersion 7.3）、.NET Framework 4.8 targeting pack；VS2019 未測。
測試編號：KV-OOP-xx（examples/oop Checks）、UT-xx（examples/mvc5/Guestbook.Tests）、HT-xx（IIS Express HTTP 整合測試），見 reports/knowledge-validation.md。

## 逐區塊對照

| Wiki ID | 區塊位置 | 來源檔 | 類型 | 可執行 | 已編譯 | 已執行 | 僅示意 | 證據 |
|---|---|---|---|---|---|---|---|---|
| C01 | wiki/comparisons/C01-architecture-comparison.md:91 | — | csharp / sketch | 否 | 否 | 否 | 是（示意片段） | 無；行為依據見文章引用與測試編號 |
| C01 | wiki/comparisons/C01-architecture-comparison.md:106 | — | csharp / contrast | 否 | 否 | 否 | 是（對照用：ASP.NET Core / 新版 C#） | 不得作為 MVC 5 範例 |
| C01 | wiki/comparisons/C01-architecture-comparison.md:179 | — | csharp / contrast | 否 | 否 | 否 | 是（對照用：ASP.NET Core / 新版 C#） | 不得作為 MVC 5 範例 |
| C01 | wiki/comparisons/C01-architecture-comparison.md:190 | — | csharp / sketch | 否 | 否 | 否 | 是（示意片段） | 無；行為依據見文章引用與測試編號 |
| D01 | wiki/data-access/D01-data-access-ef6.md:78 | `examples/mvc5/Guestbook.Mvc5/Data/GuestbookContext.cs#GuestbookContext` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-EF-01～17；HT-02（Code First 建立資料庫） | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| D01 | wiki/data-access/D01-data-access-ef6.md:131 | `examples/mvc5/Guestbook.Tests/D01Samples.cs#D01-walkthrough` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-EF-13 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| D01 | wiki/data-access/D01-data-access-ef6.md:211 | `examples/mvc5/Guestbook.Tests/D01Samples.cs#D01-exercise-query-count` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-EF-14 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| D01 | wiki/data-access/D01-data-access-ef6.md:222 | `examples/mvc5/Guestbook.Tests/D01Samples.cs#D01-exercise-rename` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-EF-16 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| D01 | wiki/data-access/D01-data-access-ef6.md:240 | `examples/mvc5/Guestbook.Tests/D01Samples.cs#D01-exercise-delete` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-EF-16 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| K-code-first-vs-database-first | wiki/data-access/K-code-first-vs-database-first.md:42 | `examples/mvc5/Guestbook.Mvc5/Models/Guestbooks.cs#Guestbooks-entity` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-EF-01、02、12；UT-MB-03～05 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| K-code-first-vs-database-first | wiki/data-access/K-code-first-vs-database-first.md:74 | `examples/mvc5/Guestbook.Tests/DbFirstMetadataSample.cs#K-dbfirst-metadata` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-MB-07 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| K-bind-overposting | wiki/mvc/K-bind-overposting.md:26 | — | csharp / sketch-official | 否 | 否 | 否 | 是（示意：改寫自官方文件範例） | 官方文件引用；行為以文章列出的測試驗證 |
| K-bind-overposting | wiki/mvc/K-bind-overposting.md:70 | `examples/mvc5/Guestbook.Mvc5/ViewModels/GuestbookFormViewModel.cs#GuestbookFormViewModel` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-VM-01；UT-MB-01、02；HT-07 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| K-csrf-antiforgery | wiki/mvc/K-csrf-antiforgery.md:32 | `examples/mvc5/Guestbook.Mvc5/Views/Guestbooks/Delete.cshtml#View-Delete` | cshtml / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release，含 Razor 預先編譯） | 是：HT-21 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| K-csrf-antiforgery | wiki/mvc/K-csrf-antiforgery.md:48 | `examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Delete` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：HT-21～23 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| K-razor | wiki/mvc/K-razor.md:34 | — | cshtml / sketch | 否 | 否 | 否 | 是（示意片段） | 無；行為依據見文章引用與測試編號 |
| K-routing | wiki/mvc/K-routing.md:28 | `examples/mvc5/Guestbook.Mvc5/App_Start/RouteConfig.cs#RouteConfig` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-RT-01、02；HT-01～28 經由此路由 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M01 | wiki/mvc/M01-mvc-concept.md:84 | — | csharp / sketch | 否 | 否 | 否 | 是（示意片段） | 無；行為依據見文章引用與測試編號 |
| M01 | wiki/mvc/M01-mvc-concept.md:104 | — | cshtml / sketch | 否 | 否 | 否 | 是（示意片段） | 無；行為依據見文章引用與測試編號 |
| M01 | wiki/mvc/M01-mvc-concept.md:118 | `examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Index` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：HT-01、HT-05 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M02 | wiki/mvc/M02-request-lifecycle.md:69 | `examples/mvc5/Guestbook.Mvc5/App_Start/RouteConfig.cs#RouteConfig` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-RT-01、02；HT-01～28 經由此路由 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M02 | wiki/mvc/M02-request-lifecycle.md:91 | — | csharp / sketch | 否 | 否 | 否 | 是（示意片段） | 無；行為依據見文章引用與測試編號 |
| M03 | wiki/mvc/M03-model-deep-dive.md:75 | `examples/mvc5/Guestbook.Mvc5/Models/Guestbooks.cs#Guestbooks-entity` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-EF-01、02、12；UT-MB-03～05 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M03 | wiki/mvc/M03-model-deep-dive.md:103 | `examples/mvc5/Guestbook.Mvc5/ViewModels/GuestbookFormViewModel.cs#GuestbookFormViewModel` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-VM-01；UT-MB-01、02；HT-07 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M03 | wiki/mvc/M03-model-deep-dive.md:123 | `examples/mvc5/Guestbook.Mvc5/ViewModels/GuestbookListItemViewModel.cs#GuestbookListItemViewModel` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-SVC-03；HT-01 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M03 | wiki/mvc/M03-model-deep-dive.md:138 | `examples/mvc5/Guestbook.Mvc5/ViewModels/ReplyItemViewModel.cs#ReplyItemViewModel` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-SVC-02；HT-16 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M03 | wiki/mvc/M03-model-deep-dive.md:153 | `examples/mvc5/Guestbook.Mvc5/Services/GuestbookService.cs#Service-ListForUser` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-SVC-02、03；HT-01 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M03 | wiki/mvc/M03-model-deep-dive.md:179 | `examples/mvc5/Guestbook.Mvc5/Services/GuestbookService.cs#Service-Create` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-SVC-01；HT-03、04 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M04 | wiki/mvc/M04-controller-deep-dive.md:66 | `examples/mvc5/Guestbook.Mvc5/Infrastructure/SimulatedCurrentUser.cs#SimulatedCurrentUser` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：HT-10、HT-14、HT-22、HT-25（403）；UT-SVC-03、04 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M04 | wiki/mvc/M04-controller-deep-dive.md:79 | `examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-ctor` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：HT-01～28（每個請求建立 Controller） | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M04 | wiki/mvc/M04-controller-deep-dive.md:89 | `examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Create` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：HT-03～09、HT-26、HT-28 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M04 | wiki/mvc/M04-controller-deep-dive.md:110 | `examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Edit` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：HT-10～15、HT-25、HT-27 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M04 | wiki/mvc/M04-controller-deep-dive.md:154 | `examples/mvc5/Guestbook.Mvc5/Services/GuestbookService.cs#Service-Find-CanModify-Update` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-SVC-04、05；HT-12、13 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M04 | wiki/mvc/M04-controller-deep-dive.md:176 | `examples/mvc5/Guestbook.Mvc5/Views/Guestbooks/Edit.cshtml#View-Edit` | cshtml / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release，含 Razor 預先編譯） | 是：HT-11、HT-14 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M05 | wiki/mvc/M05-view-deep-dive.md:67 | `examples/mvc5/Guestbook.Mvc5/Views/Shared/_Layout.cshtml#View-Layout` | cshtml / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release，含 Razor 預先編譯） | 是：HT-01、HT-28（Razor 執行） | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M05 | wiki/mvc/M05-view-deep-dive.md:92 | `examples/mvc5/Guestbook.Mvc5/Views/Guestbooks/Index.cshtml#View-Index` | cshtml / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release，含 Razor 預先編譯） | 是：HT-01、HT-05 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M05 | wiki/mvc/M05-view-deep-dive.md:110 | `examples/mvc5/Guestbook.Mvc5/Views/Guestbooks/_GuestbookItem.cshtml#View-GuestbookItem` | cshtml / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release，含 Razor 預先編譯） | 是：HT-01、HT-26 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M05 | wiki/mvc/M05-view-deep-dive.md:136 | `examples/mvc5/Guestbook.Mvc5/Views/Guestbooks/Create.cshtml#View-Create` | cshtml / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release，含 Razor 預先編譯） | 是：HT-07、HT-08、HT-28 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M06 | wiki/mvc/M06-async-update.md:69 | `examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Reply` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：HT-16～19 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M06 | wiki/mvc/M06-async-update.md:101 | `examples/mvc5/Guestbook.Mvc5/Views/Guestbooks/_ReplyForm.cshtml#View-ReplyForm` | cshtml / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release，含 Razor 預先編譯） | 是：HT-01（嵌入列表）、HT-19（400 片段） | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| M06 | wiki/mvc/M06-async-update.md:115 | `examples/mvc5/Guestbook.Mvc5/Scripts/guestbook.js#Script-guestbook` | js / verified-browser | 是（瀏覽器端） | 不適用（JavaScript） | 是：BT-01～BT-08（Playwright + Chromium，對 IIS Express 上的網站操作）；伺服器端另有 HT-16、HT-19、HT-20 | 否 | mvc5-latest.log／json（inputs 雜湊相符，含 BT 步驟） |
| M06 | wiki/mvc/M06-async-update.md:181 | `examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Replies` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：HT-20 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| K-class-object | wiki/oop/K-class-object.md:30 | — | csharp / sketch | 否 | 否 | 否 | 是（示意片段） | 無；行為依據見文章引用與測試編號 |
| K-composition | wiki/oop/K-composition.md:30 | — | csharp / sketch | 否 | 否 | 否 | 是（示意片段） | 無；行為依據見文章引用與測試編號 |
| K-constructor | wiki/oop/K-constructor.md:27 | — | csharp / sketch | 否 | 否 | 否 | 是（示意片段） | 無；行為依據見文章引用與測試編號 |
| K-constructor | wiki/oop/K-constructor.md:50 | `examples/oop/Architect.Oop/O02/ConstructorOrder.cs#K-constructor-order` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Runner 執行並與 expected-output.txt 比對；KV-OOP-04 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| K-interface | wiki/oop/K-interface.md:34 | `examples/oop/Architect.Oop/O04/Notifiers.cs#O04-interface` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Runner 執行並與 expected-output.txt 比對；KV-OOP-15 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O01 | wiki/oop/O01-oop-intro.md:68 | `examples/oop/Architect.Oop/O01/ProceduralGuestbook.cs#O01-procedural` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Runner 執行並與 expected-output.txt 比對 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O01 | wiki/oop/O01-oop-intro.md:98 | `examples/oop/Architect.Oop/O01/OopGuestbook.cs#O01-oop` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Runner 執行並與 expected-output.txt 比對；KV-OOP-01 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O01 | wiki/oop/O01-oop-intro.md:164 | `examples/oop/Architect.Oop/O01/OopGuestbook.cs#O01-alias` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Runner 執行並與 expected-output.txt 比對；KV-OOP-02 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O02 | wiki/oop/O02-class-object.md:60 | `examples/oop/Architect.Oop/O02/Guestbooks.cs#O02-guestbooks` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Runner 執行並與 expected-output.txt 比對；KV-OOP-05、06 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O02 | wiki/oop/O02-class-object.md:120 | `examples/oop/Architect.Oop/O02/ValueAndReference.cs#O02-value-reference` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Runner 執行並與 expected-output.txt 比對；KV-OOP-03 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O02 | wiki/oop/O02-class-object.md:190 | `examples/oop/compile-fail/O02-missing-ctor.cs#O02-exercise-ctor` | csharp / verified-compile-fail | 否（預期編譯失敗） | 是：預期失敗，錯誤碼 CS1729 相符 | 不適用 | 否 | oop-latest.log「預期編譯失敗」 |
| O02 | wiki/oop/O02-class-object.md:201 | `examples/oop/Architect.Oop/O02/ExerciseAnswers.cs#O02-exercise-chain` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Checks KV-OOP-20 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O03 | wiki/oop/O03-encapsulation-abstraction.md:63 | `examples/oop/Architect.Oop/O03/Guestbooks.cs#O03-guestbooks` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Checks KV-OOP-07～10 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O03 | wiki/oop/O03-encapsulation-abstraction.md:115 | `examples/oop/Architect.Oop/O03/IGuestbookStore.cs#O03-store-interface` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：經 O05 的 GuestbookService 使用；KV-OOP-16 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O03 | wiki/oop/O03-encapsulation-abstraction.md:154 | `examples/oop/compile-fail/O03-private-members.cs#O03-exercise-access` | csharp / verified-compile-fail | 否（預期編譯失敗） | 是：預期失敗，錯誤碼 CS0272, CS0122 相符 | 不適用 | 否 | oop-latest.log「預期編譯失敗」 |
| O03 | wiki/oop/O03-encapsulation-abstraction.md:174 | `examples/oop/Architect.Oop/O03/ExerciseAnswers.cs#O03-exercise-memory-store` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Checks KV-OOP-21 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O04 | wiki/oop/O04-inheritance-polymorphism.md:56 | `examples/oop/Architect.Oop/O04/Formatters.cs#O04-formatters` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Runner 執行並與 expected-output.txt 比對；KV-OOP-11、12 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O04 | wiki/oop/O04-inheritance-polymorphism.md:117 | `examples/oop/Architect.Oop/O04/OverrideVsNew.cs#O04-override-new` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Runner 執行並與 expected-output.txt 比對；KV-OOP-13 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O04 | wiki/oop/O04-inheritance-polymorphism.md:161 | `examples/oop/Architect.Oop/O04/Notifiers.cs#O04-interface` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Runner 執行並與 expected-output.txt 比對；KV-OOP-15 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O04 | wiki/oop/O04-inheritance-polymorphism.md:198 | `examples/oop/Architect.Oop/O04/OverloadVsOverride.cs#O04-overload-override` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Runner 執行並與 expected-output.txt 比對；KV-OOP-14 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O04 | wiki/oop/O04-inheritance-polymorphism.md:250 | `examples/oop/compile-fail/O04-override-nonvirtual.cs#O04-exercise-nonvirtual` | csharp / verified-compile-fail | 否（預期編譯失敗） | 是：預期失敗，錯誤碼 CS0506, CS0114 相符 | 不適用 | 否 | oop-latest.log「預期編譯失敗」 |
| O05 | wiki/oop/O05-object-collaboration.md:63 | `examples/oop/Architect.Oop/O05/GuestbookManager.cs#O05-manager` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 否：只編譯，未單獨執行 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| O05 | wiki/oop/O05-object-collaboration.md:83 | `examples/oop/Architect.Oop/O05/GuestbookService.cs#O05-service` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：Runner 執行並與 expected-output.txt 比對；KV-OOP-16～19 | 否 | oop-latest.log／json（inputs 雜湊相符） |
| P01 | wiki/practice/P01-guestbook.md:101 | `examples/mvc5/Guestbook.Mvc5/Services/GuestbookService.cs#Service-CreateReply-Delete` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：UT-SVC-06～09；UT-EF-09～11；HT-16、17、23 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| P01 | wiki/practice/P01-guestbook.md:136 | `examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Delete` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：HT-21～23 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| P01 | wiki/practice/P01-guestbook.md:175 | `examples/mvc5/Guestbook.Mvc5/Views/Guestbooks/Delete.cshtml#View-Delete` | cshtml / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release，含 Razor 預先編譯） | 是：HT-21 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| P02 | wiki/practice/P02-assessment.md:57 | — | csharp / sketch-antipattern | 否 | 否 | 否 | 是（反例：刻意錯誤，不可照抄） | 無；用於找錯或說明問題 |
| P02 | wiki/practice/P02-assessment.md:154 | — | csharp / contrast | 否 | 否 | 否 | 是（對照用：ASP.NET Core / 新版 C#） | 不得作為 MVC 5 範例 |
| P02 | wiki/practice/P02-assessment.md:179 | `examples/mvc5/Guestbook.Mvc5/Controllers/GuestbooksController.cs#Controller-Create` | csharp / verified | 是（範例專案的一部分） | 是（MSBuild 17.14，Release） | 是：HT-03～09、HT-26、HT-28 | 否 | mvc5-latest.log／json（inputs 雜湊相符） |
| P02 | wiki/practice/P02-assessment.md:204 | — | cshtml / sketch | 否 | 否 | 否 | 是（示意片段） | 無；行為依據見文章引用與測試編號 |
| W02 | wiki/web/W02-why-architecture.md:71 | — | csharp / sketch-antipattern | 否 | 否 | 否 | 是（反例：刻意錯誤，不可照抄） | 無；用於找錯或說明問題 |

## 只編譯、未單獨執行的區塊

- `O05-manager`（O05 的「職責混雜」反例）：只確認可以編譯，沒有寫測試執行它；文章中用來說明設計問題，不依賴其執行結果。
- `Script-guestbook`（M06 的 JavaScript）：不經編譯；Phase 4 以 Playwright + Chromium 實際操作（BT-01～BT-08），只測試 Chromium。
