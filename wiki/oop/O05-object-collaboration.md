---
id: O05
kind: lesson
title: 物件協作
summary: 物件如何合作完成一件事：has-a 與組合、依賴、耦合與內聚；把 Guestbook 拆成 Guestbooks、GuestbookService 與儲存介面。
tags: [oop, composition, dependency, coupling, cohesion, guestbook]
prerequisites: [O04]
related: [K-composition, K-coupling-cohesion, K-interface, K-separation-of-concerns, M01]
sources: [S02-04, S02-07, S02-08, MS22, SELF]
version_scope: C# 7.3 / .NET Framework 4.8
status: published
updated: 2026-12-08
code_verified: true
---

## 學習目標

1. 區分 is-a（繼承）與 has-a（組合）關係。
2. 說出「依賴」是什麼，並看出程式碼中誰依賴誰。
3. 用自己的話解釋耦合（coupling）與內聚（cohesion），並知道教學來源與一般定義的差異。
4. 把一個「什麼都做」的類別拆成數個職責單一的類別（Guestbook 演進第 3、4 步）。

## 先修知識

- [O04 繼承與多型](O04-inheritance-polymorphism.md)：is-a、多型。
- [介面](K-interface.md)：呼叫端依賴介面、實作可替換。

## 白話解釋

一間餐廳不會讓同一個人負責點餐、煮菜、洗碗和記帳。每個人負責一件事，彼此透過明確的方式合作：服務生把單子交給廚房，廚房做好交回來。

- **組合（has-a）**：餐廳「有」廚房、「有」收銀台。程式中，`GuestbookService`「有」一個儲存元件。
- **依賴**：服務生需要廚房才能出餐，服務生**依賴**廚房。
- **耦合**：服務生和廚房綁得多緊。如果服務生必須知道每一個爐子怎麼開，耦合就很高；如果只要把單子遞進窗口，耦合就低。
- **內聚**：一個人負責的事情是否都屬於同一個目標。廚師只管煮菜是高內聚；廚師同時記帳、修水管是低內聚。

> 比喻的限制：人可以靠溝通臨機應變，程式中的協作必須事先以方法簽章（參數與回傳型別）約定清楚。

## 正式定義

- **組合（composition）**：一個物件以欄位持有另一個物件，並把部分工作交給它（has-a）。與繼承相比，組合的關係較鬆，可以在執行時替換被持有的物件。
- **依賴（dependency）**：A 使用 B（呼叫 B 的方法、以 B 為參數或欄位型別），B 改變時 A 可能受影響，就說 A 依賴 B。
- **耦合**：模組之間的關聯程度。只要有關聯就有耦合，關聯越緊密、越難分離，耦合越高；繼承是強耦合的代表。[S02-08 §耦合]
- **內聚**：來源與一般說法的重點不同，本課程並列兩者：
  - 教學來源 S02-08：內聚代表模組的獨立性，即模組能否靠自己完成工作；良好的內聚是只專注在一件事，並把不屬於自己的工作交給別人。[S02-08 §內聚]
  - 軟體工程一般定義（SELF 整理）：模組內部各元素彼此相關、為同一個目的服務的程度。
  - 兩者都導向「一個模組專心做好一件事」。差別在於：照 S02-08 的說法，「什麼都自己做」似乎也算高內聚，但同一篇也明白反對把不相關的東西硬塞進同一個類別；一般定義則直接把「塞入不相關的東西」判定為低內聚。
- **目標**：高內聚、低耦合，但不是零耦合：物件總要合作，追求的是健康的平衡。[S02-08 §內聚與耦合]
- **關注點分離（separation of concerns）**：依職責或關注點拆分程式，讓程式碼容易找到、容易修改。[MS22 §What are layers?] 見 [K-separation-of-concerns](../web/K-separation-of-concerns.md)。

## 為何需要

到 O04 為止，Guestbook 的程式都塞在 `Main` 裡。假設要加上「新增留言、列出留言、修改留言」三個功能，最直覺的寫法是一個 `GuestbookManager` 類別包辦一切：檢查輸入、存放資料、產生 HTML、寫 log……

這種「什麼都做」的類別，來源 S02-04 稱為神之物件（god object）。它的問題是：改顯示方式要動它、換儲存方式也要動它，任何修改都可能波及其他功能。[S02-04]

拆分職責之後，每個類別只有一個改變的理由。這個想法會直接延續到 MVC：Controller、Model、View 本質上也是「依職責拆分」（M01）。

## 範例：Guestbook 演進第 3、4 步

**拆分前（反例）**

```csharp src=examples/oop/Architect.Oop/O05/GuestbookManager.cs#O05-manager
// 自製範例：反例——一個類別包辦所有事
public class GuestbookManager
{
    private readonly List<string> _names = new List<string>();
    private readonly List<string> _contents = new List<string>();

    public string Post(string name, string content)
    {
        if (string.IsNullOrWhiteSpace(content)) return "<p>錯誤：內容空白</p>"; // 驗證
        _names.Add(name);                                                   // 儲存
        _contents.Add(content);
        System.IO.File.AppendAllText("log.txt", name + " posted\n");        // 記錄
        return "<p>" + name + "：" + content + "</p>";                       // 產生 HTML（還沒編碼，有 XSS 風險）
    }
}
```

**拆分後**

```csharp src=examples/oop/Architect.Oop/O05/GuestbookService.cs#O05-service
// 自製範例：Guestbook 演進第 3、4 步（組合 + 職責拆分）
using System;
using System.Collections.Generic;
using System.Linq;

// 職責 1：留言本身的規則 → Guestbooks（O03 已完成，略）

// 職責 2：儲存 → 介面 + 實作（O03 已定義 IGuestbookStore）
public class MemoryGuestbookStore : IGuestbookStore
{
    private readonly List<Guestbooks> _items = new List<Guestbooks>();
    public void Add(Guestbooks entry) { _items.Add(entry); }
    public IList<Guestbooks> GetAll() { return _items.AsReadOnly(); }
}

// 職責 3：使用情境（新增、列出）→ GuestbookService，以「組合」持有儲存元件
public class GuestbookService
{
    private readonly IGuestbookStore _store;   // has-a：Service 有一個 store

    public GuestbookService(IGuestbookStore store)  // 由外部把實作傳進來
    {
        if (store == null) throw new ArgumentNullException(nameof(store));
        _store = store;
    }

    public Guestbooks Post(string name, string content)
    {
        var entry = new Guestbooks(name, content);  // 規則由 Guestbooks 自己檢查
        _store.Add(entry);
        return entry;
    }

    public IList<Guestbooks> ListNewestFirst()
    {
        // 不用 CreatedAt 排序：連續建立的兩則留言，DateTime.Now 可能相同，排序結果會維持舊的在前
        return _store.GetAll().Reverse().ToList();   // GetAll 依新增順序傳回，反轉後最新的在前
    }
}

public static class Program
{
    public static void Main()
    {
        IGuestbookStore store = new MemoryGuestbookStore();
        var service = new GuestbookService(store);   // 手動「組裝」物件，不使用 DI 框架

        service.Post("小明", "第一則");
        service.Post("小華", "第二則");

        var formatter = new PreviewFormatter(10);   // O04 的顯示職責
        foreach (var e in service.ListNewestFirst())
        {
            Console.WriteLine(formatter.Format(e));
        }
    }
}
```

實際執行輸出（examples/oop，KV-OOP-16～19）：

```text
小華：第二則
小明：第一則
```

**Phase 3 實測修正**：這個範例原本寫成 `_store.GetAll().OrderByDescending(e => e.CreatedAt).ToList()`（依建立時間由新到舊排序）。實際執行時，兩則留言在同一瞬間建立，`DateTime.Now` 的值相同；`OrderByDescending` 遇到相同的鍵會保留原本的順序，於是「小明：第一則」反而排在前面，與預期相反。現在改成依賴介面的約定：`IGuestbookStore.GetAll()` 依新增順序傳回（O03 介面上的註解），`Reverse()` 反轉後最新的就在前面。

這個錯誤的教訓：**用時間戳記排序時，要考慮時間相同的情況**。到了資料庫版本（M03），`GuestbookService.ListForUser` 以 `OrderByDescending(g => g.CreatedAt).ThenByDescending(g => g.Id)` 處理同一時間的資料：先比時間，時間相同時再比 Id（Id 較大的是較晚新增的）。

`Reverse()`、`OrderByDescending(...)` 都是 LINQ 方法；`e => e.CreatedAt` 是 lambda 運算式，意思是「對每一則留言 e，取出它的 CreatedAt」。D01 會再遇到 LINQ。

## 逐步解說

追蹤 `service.Post("小明", "第一則")`：

| 步驟 | 發生什麼 | 誰呼叫誰 |
|---|---|---|
| 1 | `Main` 先建立 `MemoryGuestbookStore`，再把它傳進 `GuestbookService` 的建構式 | `Main` → 建構式 |
| 2 | `GuestbookService` 把收到的物件存進私有欄位 `_store`（組合） | — |
| 3 | `Main` 呼叫 `service.Post`，傳入名稱與內容 | `Main` → `GuestbookService.Post` |
| 4 | `Post` 用 `new Guestbooks(...)` 建立留言；不合法時建構式丟出例外，後面的步驟不會執行 | `Post` → `Guestbooks` 建構式 |
| 5 | `Post` 呼叫 `_store.Add(entry)`；`Post` 只知道 `_store` 是 `IGuestbookStore`，不知道它是記憶體版 | `Post` → `IGuestbookStore.Add`（多型） |
| 6 | `Post` 回傳建立好的留言給 `Main` | — |

依賴方向：`Program` 依賴 `GuestbookService`、`MemoryGuestbookStore`；`GuestbookService` 只依賴 `IGuestbookStore` 與 `Guestbooks`。要把儲存改成資料庫時，只需要寫一個新的 `IGuestbookStore` 實作，並在 `Main`（之後是 Controller）改傳入的物件；`GuestbookService` 不必修改。這就是依賴介面降低耦合的效果。[S02-07 §變更的彈性]

「由外部把依賴傳進建構式」的寫法，是相依性注入（Dependency Injection，DI）的基本形式。本課程只用手動傳入；DI 容器屬於進階主題，暫不介紹。

## 常見誤解

1. **「低耦合就是類別之間完全不要有關係。」** 物件必須合作；目標是健康的耦合（關係清楚、可替換），不是零耦合。過度追求只會把所有東西塞進同一個類別。[S02-08 §內聚與耦合]
2. **「高內聚就是一個類別把需要的東西全部自己做。」** 這是對來源字面的誤讀。同一篇文章也提醒，盲目追求內聚、把不相干的功能硬塞進同一個類別，會變成巨大的怪物。[S02-08 §內聚]
3. **「組合一定比繼承好。」** 真正的 is-a 關係（例如 O04 的各種 Formatter）用繼承很自然。原則是：只為共用程式碼時，優先考慮組合。
4. **「用了介面就要用 DI 框架。」** 不必。本單元手動在 `Main` 組裝物件。
5. **「依建立時間排序一定能得到新增順序。」** 連續建立的物件可能有相同的時間戳記，排序結果就不一定符合預期（本頁範例在 Phase 3 實測時就發生過，見上方「實測修正」）。需要穩定順序時，要加上第二個排序條件（例如 Id），或使用有明確順序約定的資料來源。

## 練習與解析

**練習 1**：指出下列關係是 is-a 還是 has-a：(a) `GuestbookService` 與 `IGuestbookStore` (b) `PreviewFormatter` 與 `EntryFormatter` (c) `Guestbooks` 與 `DateTime CreatedAt`

> **解析**：(a) has-a（組合）。(b) is-a（繼承）。(c) has-a：留言「有」建立時間。

**練習 2**：在反例 `GuestbookManager.Post` 中，找出至少三個不同的職責，並說明各自的「改變理由」。

> **解析**：驗證（規則改變時）、儲存（換成資料庫時）、記錄 log（換記錄方式時）、產生 HTML（改畫面時）。四個改變理由集中在同一個方法，任何一個改變都要修改它，這就是低內聚、高耦合。

**練習 3**：新增「依名稱搜尋留言」功能，應該加在哪個類別？

> **解析**：搜尋是使用情境，可以在 `GuestbookService` 加 `SearchByName(string keyword)`，內部用 `_store.GetAll()` 篩選。若資料量大、需要由資料庫搜尋，可以在 `IGuestbookStore` 加對應的方法，讓實作決定怎麼查。重點是不放進 `Guestbooks`（單一留言不負責「找其他留言」）。

## 重點整理

- is-a 用繼承；has-a 用組合（以欄位持有另一個物件並委派工作）。
- 依賴介面而非具體類別，可以降低耦合、方便替換。
- 內聚：來源強調「模組的獨立性」，一般定義強調「內部元素為同一目的服務」；兩者都導向單一職責。
- 目標是健康的高內聚、低耦合，不是零耦合。
- Guestbook 第 3、4 步：`Guestbooks`（規則）、`IGuestbookStore`（儲存）、`GuestbookService`（使用情境）、`EntryFormatter`（顯示）各司其職。

## 延伸與來源

- [S02-08 §內聚] [S02-08 §耦合] [S02-08 §內聚與耦合] 內聚與耦合；內聚定義的差異見上方「正式定義」。
- [S02-04] 神之物件的反例、繼承是強耦合。
- [S02-07 §變更的彈性] 依賴介面以保留替換彈性。
- [MS22 §What are layers?] 依關注點分層的動機（C01 詳述）。此來源的範例以 ASP.NET Core 為主，本頁只採用與框架無關的分層概念。
- 本頁程式碼已在 examples/oop 建置、執行，並以 KV-OOP-16～19 斷言驗證（reports/evidence/oop-latest.log）；`GuestbookManager` 反例只編譯、不執行。

## 相關知識頁面

- [組合](K-composition.md)
- [內聚與耦合](K-coupling-cohesion.md)
- [介面](K-interface.md)
- [關注點分離](../web/K-separation-of-concerns.md)
- 下一步：[W01 Web 基礎](../web/W01-web-basics.md)、[M01 MVC 概念](../mvc/M01-mvc-concept.md)
