# Phase 3 知識驗證紀錄（knowledge-validation）

> 2026-12-08（Asia/Taipei）。逐篇核對 37 篇 Wiki 文章中的技術敘述。「原始敘述」指 Phase 2 草稿或 Phase 3 初稿中的說法；「結果」是**原始敘述**的驗證結果，FAIL / PARTIAL 的項目已依「修正」欄改寫（除非另有註明）。
>
> 證據編號：
> - KV-OOP-xx：examples/oop 的 `Checks.cs` 斷言（reports/evidence/oop-latest.log）
> - 編譯失敗案例：examples/oop/compile-fail（同一組件與跨組件兩種編譯方式）
> - UT-xx：examples/mvc5/Guestbook.Tests（SVC 服務層、VM ViewModel、EF EF6 行為、MB Model Binding、VD ViewBag/ViewData、JS JsonResult、RT 路由），資料庫 `ArchitectGuestbook_UnitTest`
> - HT-xx：IIS Express 上的 HTTP 整合測試（examples/mvc5/tools/mvc5_verify.py），資料庫 `ArchitectGuestbook_HttpTest`
> - 流程紀錄：reports/evidence/mvc5-flow-*.log
>
> 版本欄縮寫：**OOP** = C# 7.3（LangVersion 明確設定）/ .NET Framework 4.8 / Roslyn 4.14 / MSBuild 17.14；**MVC** = ASP.NET MVC 5.2.9（Razor 3.2.9）/ .NET Framework 4.8 / IIS Express 10；**EF** = EntityFramework 6.5.1 / LocalDB（SQL Server 2019）；**概念** = 與框架版本無關。
>
> 結果定義：PASS（敘述正確且有證據）、FAIL（敘述錯誤）、PARTIAL（部分正確、措辭不精確，或只有原始碼／文件依據而沒有執行證據）、NOT_RUN（沒有執行環境或刻意不在本階段執行）、NOT_APPLICABLE（純概念或設計決策，不適用執行驗證）。

## 統計

| 結果 | 數量 |
|---|---|
| PASS | 98 |
| FAIL（已修正） | 12 |
| PARTIAL（已修正或已記錄限制） | 15 |
| NOT_RUN | 9 |
| NOT_APPLICABLE | 4 |
| 合計 | 138 |

FAIL 項目全部已在文章中修正；PARTIAL 與 NOT_RUN 的限制寫在各文章的「延伸與來源」與本表「限制」欄。

## 知識衝突的處理

| 編號 | 主題 | Phase 2 狀態 | Phase 3 結果 |
|---|---|---|---|
| #1 | 內聚的定義（S02-08 與一般定義） | 並列 | Phase 3 未解決；**Phase 4 處理**：以 S08（SWEBOK v4.0a）為正式定義，S02-08 的說法並列為白話補充；K-coupling-cohesion 改為 reviewed |
| #2 | 「SSR」一詞（S04 的 SPA 脈絡） | 並列 | NOT_APPLICABLE：用語差異，保留說明 |
| #3 | 驗證何時發生（MS06 vs MS23） | 並列、待驗證 | **已解決**：在 Model Binding 中完成（MS50 原始碼、UT-MB-02） |
| #4 | Model 的範圍（MS02/MS04 vs MS18） | 並列 | NOT_APPLICABLE：架構選擇，保留說明 |
| #5 | RedirectToAction 的狀態碼 | 來源未寫明，不斷言 | **已解決**：302（MS36、MS50、HT-03／12／23） |

## 逐項紀錄

| ID | 文章 | 原始敘述 | 驗證方法 | 證據 | 版本 | 結果 | 修正 | 限制 |
|---|---|---|---|---|---|---|---|---|
| KV-O01-01 | O01 | 同一類別建立的多個物件各自保存資料 | 執行斷言 | KV-OOP-01 | OOP | PASS | — | — |
| KV-O01-02 | O01 | 練習：`b = a` 後改 `b.Name`，`a.MakePreview()` 得到「B：1234567890…」 | 執行斷言 | KV-OOP-02 | OOP | PASS | — | — |
| KV-O01-03 | O01 | 程序式與物件導向兩版範例產生相同輸出 | 執行並比對 expected-output.txt | oop-latest.log | OOP | PASS | — | — |
| KV-O01-04 | O01 | C# 的型別定義（class、struct、record）都是藍圖 [MS13] | 官方文件版本核對 | MS13 | OOP | PARTIAL | 註明 record 是 C# 9 語法，C# 7.3 不支援 | — |
| KV-O02-01 | O02 | 只定義帶參數建構式時，`new Guestbooks()` 無法編譯 | 預期編譯失敗 | CS1729 | OOP | PASS | — | — |
| KV-O02-02 | O02 | 建構式多載以 `this(...)` 串接；static 計數每次 +1 | 執行斷言 | KV-OOP-05 | OOP | PASS | — | — |
| KV-O02-03 | O02 | 欄位與屬性的差異 | 官方文件 + 反射斷言 | MS48、MS49、KV-OOP-06 | OOP | PASS | — | — |
| KV-O02-04 | O02 | （Phase 3 新增）值型別指派複製整個值，參考型別共用物件 | 官方文件 + 執行斷言 | MS39、MS40、KV-OOP-03 | OOP | PASS | 新增段落與同步程式碼 | — |
| KV-O02-05 | O02 | 練習 2 解答（三個建構式串接） | 解答改為可編譯檔案並執行 | KV-OOP-20 | OOP | PASS | 解答由示意改為 `O02/ExerciseAnswers.cs` | — |
| KV-O03-01 | O03 | `Content` 的 set 是 private，`_content` 是 private 欄位 | 官方文件 + 反射斷言 | MS37、KV-OOP-07 | OOP | PASS | — | — |
| KV-O03-02 | O03 | 空白內容被拒；500 字可、501 字拒；Edit 失敗時狀態不變 | 執行斷言 | KV-OOP-08～10 | OOP | PASS | — | — |
| KV-O03-03 | O03 | 練習：(2) CS0272、(4) CS0122 | 預期編譯失敗（同一組件） | oop-latest.log | OOP | PASS | — | — |
| KV-O03-04 | O03 | 呼叫端在另一個組件時錯誤碼為 CS0200、CS1061 | 預期編譯失敗（參考已建置組件） | oop-latest.log「跨組件」步驟 | OOP | PASS | 由一次性手動實測改為自動化步驟 | — |
| KV-O03-05 | O03 | 練習 3 解答：`GetAll` 傳回唯讀包裝 | 執行斷言 | KV-OOP-21 | OOP | PASS | 解答改為 `O03/ExerciseAnswers.cs` | — |
| KV-O04-01 | O04 | 抽象類別不能實例化 | 官方文件 + 執行斷言 | MS41、KV-OOP-11 | OOP | PASS | — | — |
| KV-O04-02 | O04 | 以基底型別呼叫 virtual / abstract 方法，執行實際型別的版本 | 官方文件 + 執行斷言 | MS42、MS43、KV-OOP-12 | OOP | PASS | — | — |
| KV-O04-03 | O04 | override 依物件型別、new 依變數型別 | 執行斷言 | KV-OOP-13 | OOP | PASS | 範例改為可執行 | — |
| KV-O04-04 | O04 | 多載在編譯時決定，覆寫在執行時決定 | 執行斷言 | KV-OOP-14 | OOP | PASS | 新增同步範例 | — |
| KV-O04-05 | O04 | 不同類別實作同一介面，呼叫端只依賴介面 | 執行斷言 | KV-OOP-15 | OOP | PASS | — | — |
| KV-O04-06 | O04 | 覆寫非 virtual 方法 → CS0506；忘了 override → 警告 CS0114（視為隱藏） | 預期編譯失敗 | oop-latest.log | OOP | PASS | 練習改為 compile-fail 檔案 | — |
| KV-O05-01 | O05 | `ListNewestFirst` 以 `OrderByDescending(e => e.CreatedAt)` 讓新留言在前 | 執行斷言 | KV-OOP-19（修正前 FAIL） | OOP | FAIL | 兩則同時建立時時間相同、排序穩定，結果相反；改為 `Reverse()` 並說明，資料庫版改用 `ThenByDescending(Id)` | — |
| KV-O05-02 | O05 | Service 可搭配任何 `IGuestbookStore`；拒絕 null | 執行斷言（測試替身） | KV-OOP-16、17 | OOP | PASS | — | — |
| KV-O05-03 | O05 | `AsReadOnly` 的清單不能被外部新增 | 執行斷言 | KV-OOP-18 | OOP | PASS | — | — |
| KV-O05-04 | O05 | `GuestbookManager` 反例（職責混雜） | 編譯 | oop-latest.log | OOP | PASS | — | 只編譯、未執行；文章只用來說明設計問題 |
| KV-KCO-01 | K-class-object | 類別是型別定義，物件是執行期的實例；參考型別變數存放參考 | 官方文件 | MS39、MS40 | OOP | PASS | 程式碼標為示意 | — |
| KV-KCON-01 | K-constructor | 建構順序：衍生欄位初始設定式 → 基底欄位 → 基底建構式 → 衍生建構式 → 物件初始設定式 | 執行斷言 | KV-OOP-04、MS38 | OOP | PASS | 新增同步範例 | — |
| KV-KCON-02 | K-constructor | Model Binding 以無參數建構式建立模型 | 原始碼 + 執行 | MS50、UT-MB-06 | MVC | PASS | — | — |
| KV-KCON-03 | K-constructor | 框架以無參數建構式建立 Controller（沒有設定 DependencyResolver 時） | 原始碼 + 執行（Phase 4） | MS50、UT-CF-01、UT-CF-02 | MVC | PASS | Phase 4 補上執行測試 | — |
| KV-KENC-01 | K-encapsulation | 封裝不等於全部 private；存取修飾詞的預設值 | 官方文件 | MS37、MS48、MS49 | OOP | PASS | 新增常見誤解 2 | — |
| KV-KINT-01 | K-interface | 原文「MVC 5 沒有 DI」 | 原始碼 + 執行（Phase 4） | MS50、UT-CF-01、UT-CF-03 | MVC | PARTIAL | 改為「沒有內建 DI 容器，只有 DependencyResolver 擴充點」；Phase 4 補上執行測試 | 原始敘述 PARTIAL；修正後的敘述已有執行證據 |
| KV-KCOMP-01 | K-composition | Controller 自己建立 context 是組合；取捨說明 | 範例核對 | Controller-ctor 區塊（已建置） | MVC | PASS | 補充取捨說明 | — |
| KV-KCC-01 | K-coupling-cohesion | 內聚的一般性定義 | 來源核對（Phase 4） | S08 §3.1.4（SWEBOK v4.0a，引自 ISO/IEC/IEEE 24765:2017） | 概念 | PASS | Phase 4 以 S08 為正式定義，與 S02-08 並列；文章改為 reviewed | ISO/IEC/IEEE 24765 原文未取得 |
| KV-KCC-02 | K-coupling-cohesion | S02-08 對耦合與內聚的說法 | 來源核對 | S02-08 | 概念 | PASS | — | — |
| KV-W01-01 | W01 | 範例：POST 新增後伺服器回應 200 與 HTML | HTTP 測試 | HT-03、HT-05 | MVC | FAIL | 改為 302 `Location: /`，瀏覽器再 GET 得到 200 | — |
| KV-W01-02 | W01 | 範例請求的 Host 為 `localhost:44300` | 專案設定核對 | Guestbook.Mvc5.csproj（IIS Express 51480） | MVC | FAIL | 改為 51480 | — |
| KV-W01-03 | W01 | 中文表單值以 UTF-8 百分比編碼送出 | 位元組核對 | Python 編碼比對 | 概念 | PASS | — | — |
| KV-W01-04 | W01 | 請求與回應訊息格式（示意） | 與 HTTP 測試紀錄對照 | HT-03 標頭 | 概念 | PARTIAL | 註明 headers 為示意，實際依瀏覽器而定 | 沒有瀏覽器擷取 |
| KV-KHTTP-01 | K-http-request-response | 狀態碼表（200、302、400、403、404、500）在 Guestbook 中的出現情境 | HTTP 測試 | HT-01～28 | MVC | PASS | — | — |
| KV-W02-01 | W02 | 字串串接 SQL 造成 injection；EF6 以參數傳值 | SQL 紀錄 | HT-13、UT-EF-13（`@0`、`@p0`） | EF | PASS | — | 反例程式碼為示意，未執行 |
| KV-W02-02 | W02 | 反例：留言含 `<script>` 會在瀏覽器執行 | HTTP 測試 | HT-09 | MVC | PARTIAL | 補充：MVC 5 預設的請求驗證會先拒絕（MS52）；反例描述的是沒有這層保護的手寫程式 | — |
| KV-KSOC-01 | K-separation-of-concerns | 關注點分離的定義與好處 | 文件核對 | MS18、MS22（只取與框架無關的概念） | 概念 | NOT_APPLICABLE | — | — |
| KV-M01-01 | M01 | `Index` 由 Service 取得 ViewModel 清單並回傳 View | 同步程式碼 + HTTP | Controller-Index、HT-01 | MVC | PASS | 區塊改為同步 | — |
| KV-M01-02 | M01 | 每個請求建立新的 Controller | 原始碼閱讀 | MS50 | MVC | PASS | — | — |
| KV-M02-01 | M02 | 預設路由 `{controller}/{action}/{id}`，預設 Home / Index | 文件 + 路由比對 | MS02、UT-RT-01 | MVC | PARTIAL | 範本預設 Home；examples 改為 Guestbooks，兩者並列 | — |
| KV-M02-02 | M02 | `/Details/abc` → `id` 為 null 並在 ModelState 記錄錯誤 | 原始碼 + HTTP | MS50、HT-27 | MVC | PASS | 補上實測 | 以 Edit 驗證（範例沒有 Details） |
| KV-M02-03 | M02 | public 方法都可由網址呼叫，`[NonAction]` 例外 | 原始碼 + 執行（Phase 4） | MS50、UT-NA-01、HT-24 | MVC | PASS | Phase 4 補上執行測試 | 以 ControllerActionInvoker 直接執行；沒有以 HTTP 請求呼叫 [NonAction] 方法 |
| KV-M02-04 | M02 | 同名 Action：有選擇器屬性且符合請求者優先 | 原始碼 + HTTP | MS50、HT-11、HT-12 | MVC | PASS | 措辭改精確 | — |
| KV-M02-05 | M02 | 篩選器 → Model Binding → Action → 結果的執行順序 | 原始碼 + 流程紀錄 | MS50、mvc5-flow-*.log | MVC | PASS | — | 流程紀錄沒有細到每個篩選器 |
| KV-M02-06 | M02 | value provider 順序（表單 → 路由 → 查詢字串） | 原始碼 + HTTP | MS51、HT-25 | MVC | PASS | 新增 | — |
| KV-M02-07 | M02 | 不存在的 Action → 404 | HTTP 測試 | HT-24 | MVC | PASS | — | — |
| KV-M03-01 | M03 | Code First 依慣例與屬性產生資料表結構 | 查詢資料庫結構 | UT-EF-01、UT-EF-02、MS27、MS35 | EF | PASS | — | — |
| KV-M03-02 | M03 | 列表：主留言新到舊（時間相同以 Id），回覆舊到新 | 執行測試 | UT-SVC-02 | EF | PASS | 程式碼同步（含 `ThenByDescending`） | — |
| KV-M03-03 | M03 | `Include` 後沒有回覆的留言得到空清單 | 執行測試 | UT-SVC-02 | EF | PASS | — | — |
| KV-M03-04 | M03 | SaveChanges 時依 DataAnnotations 驗證 | 執行測試 | UT-EF-12 | EF | PASS | — | — |
| KV-M03-05 | M03 | 查詢延遲執行 | 執行測試 | UT-EF-04、MS44 | EF | PASS | — | — |
| KV-M03-06 | M03 | Service 只從 ViewModel 複製允許的欄位 | 執行測試 | UT-SVC-01、UT-SVC-05 | EF | PASS | — | — |
| KV-M04-01 | M04 | 課堂舊寫法（Entity + `Bind(Include)` + `Modified`）可以運作，只是 OwnerId 被清成 null | 直接呼叫 DefaultModelBinder + EF6 | UT-MB-03、04、05、UT-EF-08 | MVC/EF | FAIL | 被排除的 `[Required] OwnerId` 仍被驗證，ModelState 永遠無效；舊寫法移到 K-bind-overposting 並附測試 | — |
| KV-M04-02 | M04 | 驗證在繫結時完成（知識衝突 #3） | 原始碼 + 測試 | MS50、UT-MB-02 | MVC | PASS | 衝突結案 | — |
| KV-M04-03 | M04 | （Phase 3 新發現）表單欄位 `Id` 蓋過網址 `{id}`；授權仍依實際 id | HTTP + 流程紀錄 | HT-25、MS51 | MVC | PASS | 新增常見疑問 | — |
| KV-M04-04 | M04 | AntiForgery 不符時 Action 不執行 | 原始碼 + HTTP | MS50、HT-06、HT-22 | MVC | PASS | 補上「授權篩選器，繫結前執行」 | 回應 500 是未處理例外的結果，官方未規定狀態碼 |
| KV-M04-05 | M04 | POST Edit 只更新 Name、Content、UpdatedAt | SQL 紀錄 | HT-13、UT-EF-07 | EF | PASS | — | — |
| KV-M04-06 | M04 | POST 成功後 PRG | HTTP | HT-12 | MVC | PASS | 補上 302 與 `Location: /` | — |
| KV-M04-07 | M04 | GET / POST Edit 的步驟與角色分工 | 流程紀錄 | mvc5-flow-get-edit.log、mvc5-flow-post-edit.log | MVC/EF | PASS | 新增實際紀錄與「紀錄與真實流程的差異」 | — |
| KV-M04-08 | M04 | 逐步解說寫 `EditorFor` | 與範例核對 | View-Edit 區塊 | MVC | FAIL | 改為 `TextBoxFor` | — |
| KV-M04-09 | M04 | `[Authorize]` 不能檢查「只有作者能改」 | 官方文件 | MS47 | MVC | PASS | 新增 | — |
| KV-M04-10 | M04 | （Phase 3 初稿）`Modified` 會把沒繫結的欄位用預設值覆寫 | 對照 UT-EF-08 的實際內容 | UT-EF-08（測的是表單送來的 attacker 值） | EF | PARTIAL | 改寫為「所有欄位都放進 UPDATE」；Bind + 預設值的組合註明未實測 | Bind + Modified 的組合未實測 |
| KV-M04-11 | M04 | 用戶端驗證不能取代伺服端驗證 | HTTP | HT-07（範例關閉用戶端驗證） | MVC | PASS | — | — |
| KV-M05-01 | M05 | Razor `@` 預設 HTML 編碼（原為 SELF，待驗證） | 原始碼 + HTTP | MS50、HT-26 | MVC | PASS | 補上依據 | — |
| KV-M05-02 | M05 | ViewBag 與 ViewData 是同一份資料（原為 SELF） | 執行測試 | UT-VD-01、MS50 | MVC | PASS | — | Controller 端實作不在 MS50 節錄中 |
| KV-M05-03 | M05 | `Html.Partial` 嵌入部分檢視 | HTTP | HT-01 | MVC | PASS | — | 沒有已核對的官方 API 頁 |
| KV-M05-04 | M05 | 「實際專案中 `@model` 要寫完整命名空間」 | 與 Views/Web.config 核對 | Views/Web.config `<namespaces>` | MVC | FAIL | 改為說明 namespaces 設定 | — |
| KV-M05-05 | M05 | 表單頁 `@section scripts` 與 jqueryval 提供用戶端驗證 | 與範例核對 + HTTP | HT-28（無 `data-val`） | MVC | FAIL | 改為「VS 範本如此；examples 刻意不使用」 | — |
| KV-M05-06 | M05 | `BeginForm`、helper 產生的 form / label / input / token | HTTP（檢查 HTML） | HT-28 | MVC | PASS | — | — |
| KV-M05-07 | M05 | 練習 2：`<b>hi</b>` 顯示成 `&lt;b&gt;` | HTTP | HT-09、HT-26 | MVC | PARTIAL | 預設設定下根本存不進去（請求驗證）；練習改用 `a < b & "c"` | — |
| KV-M05-08 | M05 | 列表頁標題「留言列表」、空清單文字 | 與範例核對 | View-Index 區塊 | MVC | FAIL | 改為「留言板」「目前沒有留言。」 | — |
| KV-M06-01 | M06 | `Json()` 以 GET 回傳需要 AllowGet（原為 SELF） | 原始碼 + 執行 | MS50、UT-JS-01 | MVC | PASS | 補上依據 | 範例沒有 JSON 端點 |
| KV-M06-02 | M06 | `IsAjaxRequest()` 依 `X-Requested-With` | 原始碼 + HTTP | MS32、MS50、HT-16、HT-18 | MVC | PASS | — | — |
| KV-M06-03 | M06 | AJAX 回覆回傳沒有 Layout 的片段 | HTTP | HT-16 | MVC | PASS | — | — |
| KV-M06-04 | M06 | 驗證失敗回傳 400 與表單片段；`TrySkipIisCustomErrors` | HTTP + 官方文件 | HT-19、MS33 | MVC | PASS | — | 只在 IIS Express 觀察 |
| KV-M06-05 | M06 | 練習 3：回覆的回覆回傳 400「只能回覆主留言」 | HTTP | HT-19 | MVC | PARTIAL | 狀態碼正確；訊息改為實際文字 | — |
| KV-M06-06 | M06 | 練習 1：`fetch` 跟隨 302 拿到整頁 | 瀏覽器實測（Phase 4） | BT-05 | 概念 | PASS | 改為實測結果（follow：200、redirected、整頁 HTML；manual：opaqueredirect） | Chromium headless |
| KV-M06-07 | M06 | `guestbook.js` 送出表單並插入片段 | 瀏覽器實測（Phase 4） | BT-01～BT-04、BT-08 | — | PASS | 網站標示改為「已在真實瀏覽器操作測試」 | Chromium headless；其他瀏覽器未測 |
| KV-M06-08 | M06 | `Replies` 不論有沒有 AJAX 標頭都回傳同一段片段 | HTTP | HT-20 | MVC | PASS | 新增 | — |
| KV-KMB-01 | K-model-binding | 型別轉換失敗會記錄在 ModelState，Action 仍會執行（原註「Phase 3 驗證」） | HTTP | HT-27、MS50 | MVC | PASS | — | — |
| KV-KMB-02 | K-model-binding | 模型需要無參數建構式 | 執行 | UT-MB-06 | MVC | PASS | — | — |
| KV-KMB-03 | K-model-binding | 只繫結請求中出現的屬性 | 原始碼 + 執行 | MS50、UT-MB-03 | MVC | PASS | 新增常見誤解 6 | — |
| KV-KMS-01 | K-modelstate-validation | 驗證時機（衝突 #3） | 原始碼 + 執行 | MS50、UT-MB-02 | MVC | PASS | 衝突結案 | — |
| KV-KMS-02 | K-modelstate-validation | （新發現）驗證範圍是整個模型，包括被 Bind 排除的屬性 | 執行 | UT-MB-04、05 | MVC | PASS | 新增 | — |
| KV-KMS-03 | K-modelstate-validation | 驗證失敗時重新顯示表單並保留輸入 | HTTP | HT-07、HT-08 | MVC | PASS | — | — |
| KV-KBO-01 | K-bind-overposting | `Bind(Include)` 擋下未列出的屬性 | 執行 | UT-MB-03 | MVC | PASS | — | — |
| KV-KBO-02 | K-bind-overposting | ViewModel 沒有多餘屬性可被繫結 | 執行 + HTTP | UT-MB-01、HT-04、HT-12 | MVC | PASS | 新增實測表 | — |
| KV-KPRG-01 | K-prg-redirecttoaction | 重新導向的狀態碼「不斷言」（衝突 #5） | 原始碼 + HTTP | MS36、MS50、HT-03、HT-12、HT-23 | MVC | PASS | 改為 302，衝突結案 | — |
| KV-KPRG-02 | K-prg-redirecttoaction | `return View("Index")` 時重新整理會重送 POST | 瀏覽器實測（Phase 4） | BT-06、BT-07 | 概念 | PASS | 補上實測結果 | headless 無法觀察「確認重新提交」提示 |
| KV-KCSRF-01 | K-csrf-antiforgery | 沒有 token 的 POST 被拒絕 | HTTP | HT-06、HT-19、HT-22 | MVC | PASS | 範例改為同步的 Delete | 狀態碼 500 為未處理例外 |
| KV-KRZ-01 | K-razor | `@` 輸出預設編碼；`Html.Raw` 不編碼 | 原始碼 + 官方文件 + HTTP | MS50、MS30、HT-26 | MVC | PASS | — | — |
| KV-KPV-01 | K-partialview-ajax | Partial View 與 AJAX 是兩件事 | HTTP | HT-01、HT-16、HT-20 | MVC | PASS | — | — |
| KV-KRT-01 | K-routing | 表格：`/` 對應 HomeController | 路由比對 | UT-RT-01 | MVC | PARTIAL | 改為 examples 的 GuestbooksController，並說明範本差異 | — |
| KV-KRT-02 | K-routing | Routing 不檢查型別或資料是否存在 | 路由比對 + HTTP | UT-RT-02、HT-10、HT-27 | MVC | PASS | 新增常見誤解 4 | — |
| KV-KMEV-01 | K-model-entity-viewmodel | ViewModel 與 Entity 之間的欄位複製由開發者撰寫 | 執行 | UT-SVC-01、UT-SVC-05 | EF | PASS | — | — |
| KV-D01-01 | D01 | 建立查詢不送 SQL，`ToList` 才送 SELECT | SQL 紀錄 | UT-EF-04、UT-EF-13 | EF | PASS | 範例改為由測試實際執行 | — |
| KV-D01-02 | D01 | `Find` 先找 context | SQL 紀錄 | UT-EF-05、UT-EF-13（已載入 1 次 SELECT、未載入 2 次） | EF | PASS | — | — |
| KV-D01-03 | D01 | 追蹤中的實體只 UPDATE 有變更的欄位（原為 SELF） | SQL 紀錄 | UT-EF-07、UT-EF-13 | EF | PASS | — | 官方來源未描述比對機制細節 |
| KV-D01-04 | D01 | 每次 SaveChanges 是一個交易 | 官方文件 + 執行 | MS25、UT-EF-09、UT-EF-11 | EF | PASS | 新增 | 回滾以資料筆數證明；EF 紀錄沒有「Rolled back」字樣 |
| KV-D01-05 | D01 | 練習 1：送出三次查詢 | 執行 | UT-EF-14 | EF | PASS | — | — |
| KV-D01-06 | D01 | 練習 2：沒有 SaveChanges，資料庫不變 | 執行 | UT-EF-16 | EF | PASS | — | — |
| KV-D01-07 | D01 | 練習 4：有回覆時「需要先決定怎麼處理」 | 執行 | UT-EF-10、UT-EF-15、UT-EF-16 | EF | PARTIAL | 補上兩種實際結果（外鍵錯誤／回覆變主留言） | — |
| KV-D01-08 | D01 | Web.config 範例 `Initial Catalog=GuestbookDb` | 與實際設定核對 | Web.config | EF | FAIL | 改為實際的 `ArchitectGuestbook_Dev` | — |
| KV-D01-09 | D01 | Code First 是「暫定方案」 | 決策核對 | P3-D5 | 概念 | NOT_APPLICABLE | 依 P3-D5 改為正式選擇，並保留 P3-D7 聲明 | — |
| KV-D01-10 | D01 | Migrations 指令 | 官方文件 | MS09 | EF | NOT_RUN | 註明範例使用初始器，未執行 Migrations | — |
| KV-D01-11 | D01 | `AsNoTracking` 的物件改了也不會寫入 | 執行 | UT-EF-06、MS26 | EF | PASS | 新增 | — |
| KV-D01-12 | D01 | （新發現）回覆已載入時只刪主留言，回覆的 ParentId 被設為 null | 執行 | UT-EF-15、MS27、MS28 | EF | PASS | 新增常見誤解 8 | — |
| KV-KDB-01 | K-dbcontext-change-tracking | 手動 Modified 與修改屬性的差異（原註 Phase 3 驗證） | SQL 紀錄 | UT-EF-07、UT-EF-08 | EF | PASS | 新增實測表 | — |
| KV-KCF-01 | K-code-first-vs-database-first | 「名為 Id 即主鍵」待驗證 | 官方文件 + 查詢結構 | MS27、UT-EF-01 | EF | PASS | — | — |
| KV-KCF-02 | K-code-first-vs-database-first | Database First 用 partial class + metadata 類別加驗證屬性（原為 SELF） | 執行 | UT-MB-07 | MVC | PASS | 新增同步範例 | 只驗證 MVC 繫結；EF6 SaveChanges 是否套用未測；沒有實際 EDMX |
| KV-KCF-03 | K-code-first-vs-database-first | EDMX、Update Model from Database 的流程 | 官方文件 | MS10 | EF | NOT_RUN | — | 沒有建立 EDMX 專案 |
| KV-KCF-04 | K-code-first-vs-database-first | 「EF6 另有從既有資料庫產生 Code First 類別的做法」 | 來源核對 | 無已登錄來源 | EF | NOT_RUN | 刪除該主張，改為有依據的誤解 | — |
| KV-C01-01 | C01 | Core 的 `NotFound()`、`BadRequest()`（原註待核對） | 官方文件 | MS53（新增） | ASP.NET Core 8.0（對照） | PASS | 新增來源 | 不執行 Core 程式碼 |
| KV-C01-02 | C01 | MVC 5 的 `HttpNotFound()`、`HttpStatusCodeResult(400)` | HTTP | HT-10、HT-15 | MVC | PASS | — | — |
| KV-C01-03 | C01 | 「MVC 5 沒有內建 DI 容器」 | 原始碼閱讀 | MS50 | MVC | PASS | 補上 DependencyResolver | — |
| KV-C01-04 | C01 | ASP.NET MVC 5 建立在 System.Web 上（原為 SELF） | 原始碼 + 建置 | MS50、專案參考 | MVC | PASS | — | — |
| KV-C01-05 | C01 | layer 與 tier 的差異；N-Layer 依賴規則 | 官方文件 | MS22 | 概念 | NOT_APPLICABLE | — | — |
| KV-KMV3-01 | K-mvc-vs-three-tier | MVC ≠ 三層式架構 | 官方文件 | MS18、MS22 | 概念 | NOT_APPLICABLE | 補上 examples 的實際組織 | — |
| KV-P01-01 | P01 | 舊寫法「本身可以運作」 | 執行 | UT-MB-04 | MVC | FAIL | 改為「無法運作」並連到 K-bind-overposting | — |
| KV-P01-02 | P01 | 練習 4：資料庫的 OwnerId 會被改成 null | 執行 | UT-MB-04、UT-EF-08 | MVC/EF | FAIL | ModelState 先擋下，走不到 Modified | — |
| KV-P01-03 | P01 | 刪除主留言連同回覆，一個交易 | 執行 + HTTP | UT-EF-09、UT-EF-11、UT-SVC-08、HT-23 | EF | PASS | 新增實測表 | — |
| KV-P01-04 | P01 | 直接送 POST 刪除別人的留言 → 403 | HTTP | HT-22 | MVC | PASS | — | — |
| KV-P01-05 | P01 | 安全清單六項 | HTTP + 執行 | HT-04、06、07、09、13、14、22、25、26 | MVC/EF | PASS | 每項加上實測編號；新增「請求驗證」一列 | — |
| KV-P01-06 | P01 | RedirectToAction「來源未寫明狀態碼」 | HTTP | HT-23 | MVC | PASS | 改為 302 | — |
| KV-P01-07 | P01 | 回覆：ParentId 由網址、OwnerId 由伺服器決定 | HTTP + 執行 | HT-17、UT-SVC-06、UT-SVC-07 | MVC/EF | PASS | — | — |
| KV-P02-01 | P02 | 題 2-1：刪除主留言時，回覆留在資料庫 | 執行 | UT-EF-10、UT-EF-15 | EF | FAIL | 改為外鍵錯誤／回覆變主留言兩種結果 | — |
| KV-P02-02 | P02 | 題 2-2：沒設定 OwnerId 只影響之後的授權 | 執行 + 官方文件 | UT-EF-12、MS35 | EF | PARTIAL | 補上：SaveChanges 驗證失敗，丟出 DbEntityValidationException | — |
| KV-P02-03 | P02 | 題 2-1：沒有 `[HttpPost]` 時「預設接受 GET」 | 原始碼閱讀 | MS50 | MVC | PARTIAL | 改為「接受任何 HTTP 方法」 | — |
| KV-P02-04 | P02 | 題 2-1：`Remove(null)` 丟出例外 | 執行 | UT-EF-17 | EF | PASS | 補上例外型別 | — |
| KV-P02-05 | P02 | 題 2-4：`[FromServices]` 是 Core 寫法 | 來源核對 | 無已登錄來源 | 概念 | NOT_RUN | 改題，只用 MS18 已載明的建構式 DI 與 `IActionResult` | — |
| KV-P02-06 | P02 | 題 2-3：沒有 SaveChanges 時資料不變 | 執行 | UT-EF-16 | EF | PASS | — | — |
| KV-P02-07 | P02 | 題 3-1 參考解答 | 同步程式碼 + HTTP | Controller-Create、HT-03、HT-04 | MVC | PASS | 解答改為同步區塊 | — |
| KV-P02-08 | P02 | 題 2-2：成功後 `return View("Index", ...)` 時重新整理會重送 | 瀏覽器實測（Phase 4） | BT-07 | 概念 | PASS | 補上實測結果 | headless 無法觀察「確認重新提交」提示 |
| KV-P02-09 | P02 | （Phase 3 初稿）`List<Guestbooks>` 交給 `@model List<…ViewModel>` 會在執行時出錯 | — | 未實測 | MVC | NOT_RUN | 刪除該句，避免未驗證的主張 | — |

| KV-M06-09 | M06 | （Phase 4 瀏覽器測試發現）`guestbook.js` 新增第一則回覆後，「尚無回覆。」提示仍留在頁面上 | 瀏覽器實測 | BT-02（修正前觀察到提示數量 1，修正後 0） | MVC | FAIL | `guestbook.js` 插入片段後移除 `.empty`；BT-02 改為檢查提示已移除 | — |
| KV-SCOPE-01 | M04、K-bind-overposting、P01 | 「舊寫法永遠無法運作」「ModelState 一定無效」 | 與實測條件核對 | UT-MB-03～05、UT-EF-08 | MVC/EF | PARTIAL | 加上適用範圍：OwnerId 有 [Required]、被 Bind 排除、無自訂 binder；其他專案需依其模型判斷 | 「Bind + Modified 寫入 null」的組合仍未實測 |

## Phase 4 更新（2026-12-09）

- 新增執行證據：UT-NA-01（`[NonAction]`）、UT-CF-01～03（預設 Controller Factory 與 DependencyResolver）、BT-01～BT-08（Playwright + Chromium，對 IIS Express 上的 Guestbook 操作）。
- 新增來源 S08（SWEBOK Guide v4.0a，第 3 章 §1）：K-coupling-cohesion 的內聚一般定義有了可追溯來源，文章改為 reviewed（知識衝突 #1 以並列方式處理，不再是來源缺口）。
- 「結果」欄仍是**原始敘述**的驗證結果；Phase 4 補上證據的項目，結果改為 PASS（原本因缺少執行證據而為 PARTIAL / NOT_RUN）。
- Phase 4 後統計（140 項）：PASS 105、FAIL（已修正）13、PARTIAL 13、NOT_RUN 5、NOT_APPLICABLE 4。上方「統計」表為 Phase 3 結束時的數字。

## 未驗證或只有文件依據的項目（摘要）

- 瀏覽器端行為：Phase 4 已以 Chromium（Playwright headless）實測（BT-01～08）。其他瀏覽器（Firefox、Safari）未測；headless 無法觀察「確認重新提交表單」提示。
- 只有原始碼依據、沒有執行證據：無（KV-KCON-03、KV-M02-03 已於 Phase 4 補上）。
- 沒有執行環境：EDMX / Database First 流程、Migrations（維持文件驗證，未實際操作）。
- 來源缺口：ISO/IEC/IEEE 24765 原文未取得（只經 S08 引用）；`Html.Partial` 官方 API 頁。
- 未實測組合：Bind(Include) + EntityState.Modified 把未繫結欄位以 null / 預設值寫入。
