---
id: W02
kind: lesson
title: 為何需要架構
summary: 從一個把 SQL、規則與 HTML 全部寫在一起的留言板出發，看出混雜程式碼的問題，理解關注點分離，並回答「為什麼需要 MVC、不用 MVC 能不能建網站」。
tags: [web, architecture, separation-of-concerns, refactoring, guestbook]
prerequisites: [W01]
related: [K-separation-of-concerns, M01, O05, C01]
sources: [S04, MS22, MS03, S07, MS52, SELF]
version_scope: 架構概念；範例為 ASP.NET（.NET Framework 4.8，System.Web）
status: published
updated: 2026-12-08
---

## 學習目標

1. 指出「混雜程式碼」中混在一起的各種職責（資料存取、商業規則、畫面輸出）。
2. 說出混雜程式碼在維護、安全與分工上的具體問題。
3. 解釋關注點分離（separation of concerns），並把它和 O05 的內聚、耦合連起來。
4. 回答兩個常見疑問：**為什麼需要 MVC？不用 MVC 能建網站嗎？**

## 先修知識

- [W01 Web 基礎](W01-web-basics.md)：Request / Response、表單。
- 建議已讀 [O05 物件協作](../oop/O05-object-collaboration.md)：職責拆分的概念。
- 會讀簡單的 SQL（`SELECT`、`INSERT`）。

## 白話解釋

小吃攤剛開時，老闆一個人點餐、煮麵、收錢、洗碗都沒問題。生意變好以後，一個人做全部就會手忙腳亂：煮到一半要收錢，收錢時忘了湯在滾。於是開始分工：有人點餐、有人煮、有人收銀。

程式也是一樣。留言板剛開始可能只有一個檔案，查資料庫、判斷規則、輸出 HTML 全寫在一起。功能變多以後，改一個地方就會不小心弄壞另一個地方。來源 S04 就用「小明的留言板」說了這個故事：一開始全部寫在一起，後來因為難以維護而重構成 MVC。[S04 §第一幕：在很久很久以前…] [S04 §第二幕：痛改前非]

> 比喻的限制：小吃攤分工後需要更多人手；程式的職責拆分則不一定要更多人，同一個人寫也能受益。拆分本身也有成本（檔案變多、需要理解流程），小程式不一定值得。

## 正式定義

- **關注點分離（separation of concerns）**：依職責或關注點拆分應用程式，讓程式碼庫保持有條理，開發者容易找到某個功能實作在哪裡。[MS22 §What are layers?]
- **混雜程式碼**：同一段程式同時負責「取得輸入、存取資料、執行規則、產生輸出」。
- **重構（refactoring）**：在不改變外部行為的前提下改善程式結構。
- **MVC**：一種把程式碼依 Model、View、Controller 職責切分的**設計模式**；照這種方式切分程式碼都可以稱為 MVC，因此無法只看網站畫面判斷它是不是 MVC。[S04 §第二幕：痛改前非] 詳細定義見 M01。

## 為何需要

混雜程式碼的五個問題：

1. **難以修改**：想改留言列表的外觀，要在 SQL 與 C# 判斷之間找 HTML 字串。
2. **規則重複**：「內容不可空白」在新增與編輯兩個地方各寫一次，改規則時容易漏改其中一處。
3. **安全漏洞**：直接把使用者輸入拼進 SQL 字串會造成 SQL injection；直接把輸入拼進 HTML 會造成 XSS。混在一起時很難一眼看出哪裡沒處理。
4. **難以測試**：要測試「內容超過 500 字會被拒絕」，必須真的連上資料庫、真的產生 HTML。
5. **難以分工**：設計師要改畫面，卻得在充滿 SQL 的檔案裡工作。

### 常見疑問：為什麼需要 MVC？

MVC 是處理上述問題的一種成熟分工方式：Controller 接收請求、Model 負責資料與規則、View 只負責呈現。[S04 §第二幕：痛改前非] 它讓 View 不碰資料庫，也不執行商業邏輯。[MS03] ASP.NET MVC 5 再以框架提供路由、模型繫結、檢視引擎等基礎設施，讓開發者照這個分工寫程式。

### 常見疑問：不使用 MVC 能建網站嗎？

可以。MVC 是一種組織程式碼的方式，不是建立網站的必要條件（SELF 整理）：

- 純靜態網站（例如本教學網站本身）根本不需要伺服端程式。
- 同一個 .NET Framework 也有其他寫法，例如本頁範例的 HTTP 處理常式，或其他頁面模型。
- 前端單頁應用（SPA）搭配 API，畫面狀態與路由搬到瀏覽器處理。[S04 §第三幕：毛很多的使用者]

選擇 MVC 的理由是「分工與維護」，不是「沒有 MVC 就做不出來」。

## 範例：混雜的留言板（反例）

以下是自製反例，**刻意示範不良寫法，不可使用於任何專案**。它以 ASP.NET 的 HTTP 處理常式（`IHttpHandler`，屬於 .NET Framework 的 `System.Web`）寫成，一個方法包辦全部。

```csharp sketch antipattern
// 自製反例：混雜程式碼（有 SQL injection 與 XSS 漏洞，請勿使用）
using System.Data.SqlClient;
using System.Text;
using System.Web;

public class GuestbookHandler : IHttpHandler
{
    public bool IsReusable { get { return false; } }

    public void ProcessRequest(HttpContext context)
    {
        string cs = "（連線字串：示範用，實際不可寫死在程式碼中）";
        using (var conn = new SqlConnection(cs))
        {
            conn.Open();

            // ① 取得輸入 + ② 商業規則 + ③ 資料存取，全部混在一起
            if (context.Request.HttpMethod == "POST")
            {
                string name = context.Request.Form["Name"];
                string content = context.Request.Form["Content"];
                if (!string.IsNullOrWhiteSpace(content))
                {
                    // 危險：把使用者輸入直接拼進 SQL → SQL injection
                    var insert = new SqlCommand(
                        "INSERT INTO Guestbooks(Name, Content) VALUES(N'" + name + "', N'" + content + "')", conn);
                    insert.ExecuteNonQuery();
                }
            }

            // ④ 產生畫面
            var html = new StringBuilder("<html><body><h1>留言板</h1>");
            var select = new SqlCommand("SELECT Name, Content FROM Guestbooks", conn);
            using (var reader = select.ExecuteReader())
            {
                while (reader.Read())
                {
                    // 危險：未編碼直接輸出 → XSS
                    html.Append("<p>" + reader["Name"] + "：" + reader["Content"] + "</p>");
                }
            }
            html.Append("<form method='post'><input name='Name'><textarea name='Content'></textarea>");
            html.Append("<button>送出</button></form></body></html>");
            context.Response.Write(html.ToString());
        }
    }
}
```

## 逐步解說

把反例的每一段標上它的「關注點」：

| 段落 | 做的事 | 關注點 | MVC 中應該在哪裡 |
|---|---|---|---|
| `context.Request.Form["Name"]` | 從 POST body 取出表單值 | 取得輸入 | Controller 的 Action 參數（由 Model Binding 完成，M04） |
| `if (!string.IsNullOrWhiteSpace(content))` | 檢查內容 | 商業規則 / 驗證 | Model（驗證屬性、Guestbooks 類別，M03、M04） |
| `new SqlCommand("INSERT ...")` | 寫入資料庫 | 資料存取 | 資料存取層（EF6 的 DbContext，D01），由 Service 或 Controller 呼叫 |
| `html.Append("<p>" + ...)` | 產生 HTML | 呈現 | View（Razor，會自動編碼輸出，M05） |
| `context.Response.Write` | 送出回應 | 回應 | 框架執行 ActionResult（M02） |

追蹤一次 POST 請求：

1. 瀏覽器送出 `POST`，body 為 `Name=...&Content=...`（W01）。
2. `ProcessRequest` 讀出兩個值，檢查內容不為空白。
3. 用字串串接組出 SQL 並執行。若有人在名稱欄輸入 `'`（單引號），SQL 語法就會被破壞；精心設計的輸入甚至能執行任意 SQL。
4. 重新查詢全部留言，用字串串接成 HTML。若留言內容包含 `<script>`，瀏覽器會執行它（XSS）。（補充：ASP.NET 預設的請求驗證會拒絕表單中像 `<script>` 這樣的輸入並回應錯誤 [MS52]，Phase 3 以 examples/mvc5 實測為 HTTP 500（HT-09）。但它只擋下部分寫法，也擋不到從其他來源進入資料庫的內容，不能取代輸出編碼。）
5. 把 HTML 寫入回應。

這段程式**能運作**，問題在於所有關注點糾纏在一起。M01 之後會逐步把它拆成 Controller、Model、View，並修掉兩個安全漏洞：EF6 以參數化查詢存取資料庫（D01；Phase 3 的 SQL 紀錄顯示值以 `@0`、`@p0` 等參數傳送，見 reports/evidence/mvc5-flow-post-edit.log），Razor 的 `@` 輸出預設會做 HTML 編碼（M05；HT-26 實測）。

## 常見誤解

1. **「MVC 等於三層式架構。」** 不等於。MVC 是呈現層內的職責分工模式；三層式架構（UI / 商業邏輯 / 資料存取）是整個應用程式的分層方式。兩者可以並用。詳見 [C01](../comparisons/C01-architecture-comparison.md)。
2. **「用了 MVC 框架，程式就自動有好架構。」** 框架只提供結構。把 SQL 寫在 Controller、把商業規則寫在 View，仍然是混雜程式碼，只是換了檔案。
3. **「看網站畫面就能知道它是不是 MVC。」** MVC 是程式碼的組織方式，從外部看不出來。[S04 §第二幕：痛改前非]
4. **「分層越多越好。」** 每一層都有理解與維護成本。小型專案過度分層，反而增加複雜度。

## 練習與解析

**練習 1**：在反例中，如果要把「內容最多 500 字」加進規則，需要改哪裡？如果還有「編輯留言」的處理常式呢？

> **解析**：要改 `if` 判斷。若編輯功能是另一個混雜的處理常式，也必須再改一次；規則分散兩處，很容易只改到一處。拆出 Model 之後，規則只寫在一個地方（O03、M04）。

**練習 2**：名稱欄輸入 `a'); DELETE FROM Guestbooks; --`，組出來的 SQL 長什麼樣？

> **解析**：`INSERT INTO Guestbooks(Name, Content) VALUES(N'a'); DELETE FROM Guestbooks; --', N'...')`。單引號提前結束字串，後面的 `DELETE` 成為獨立的 SQL 敘述，`--` 把其餘部分變成註解。這就是 SQL injection。解法是參數化查詢，不是自己過濾字元。

**練習 3**：用一句話說明「關注點分離」和 O05 的「高內聚、低耦合」有什麼關係。

> **解析**：關注點分離是把不同職責放到不同模組的做法；做到之後，每個模組只關注一件事（高內聚），模組之間透過清楚的介面合作（低耦合）。

## 重點整理

- 混雜程式碼把取得輸入、規則、資料存取、呈現糾纏在一起，難改、難測、容易有安全漏洞。
- 關注點分離：依職責拆分，讓每段程式碼只關心一件事。[MS22 §What are layers?]
- MVC 是一種分工方式（設計模式），不是建網站的必要條件；也不等於三層式架構。
- 反例中的 SQL injection 與 XSS 將分別在 D01（EF6 參數化查詢）與 M05（Razor 輸出編碼）處理。

## 延伸與來源

- [S04] Huli〈跟著小明一起搞懂技術名詞：MVC、SPA 與 SSR〉：從混雜的留言板重構成 MVC 的故事（原文範例為 PHP，本頁改寫為 C# 反例）。
- [MS22 §What are layers?] 依關注點分層的動機。
- [MS03] View 不應執行商業邏輯或直接存取資料庫。
- [S07] 表單資料的取得方式與「不要信任使用者」原則。
- [MS52] ASP.NET 的請求驗證（HttpRequestValidationException）。
- 本頁的反例是刻意的錯誤示範（標示為示意片段），沒有編譯或執行；修正後的寫法由 examples/mvc5 驗證。

## 相關知識頁面

- [關注點分離](K-separation-of-concerns.md)
- 下一單元：[M01 MVC 概念](../mvc/M01-mvc-concept.md)
- [O05 物件協作](../oop/O05-object-collaboration.md)：同樣的拆分思維用在類別層級。
- [C01 架構比較](../comparisons/C01-architecture-comparison.md)：MVC 與三層式架構。
