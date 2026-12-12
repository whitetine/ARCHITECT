---
id: K-code-first-vs-database-first
kind: concept
title: Code First 與 Database First
summary: EF6 建立模型的兩種工作流程：Code First 先寫 C# 類別再產生資料庫；Database First 從既有資料庫反向產生 EDMX 模型與類別。本網站以 Code First 為主要實作教學，並保留 Database First 的對照。
tags: [data-access, ef6, code-first, database-first, edmx, migrations]
prerequisites: [K-dbcontext-change-tracking]
related: [D01, C01, M03]
sources: [MS09, MS10, MS17, MS27, MS35, SELF]
version_scope: Entity Framework 6（EDMX / EF Designer 只有 EF6 支援）
status: published
updated: 2026-12-08
---

## 白話解釋

蓋房子可以「先畫設計圖再施工」，也可以「先有房子再量出設計圖」。

- **Code First**：先寫 C# 類別（設計圖），EF 依照類別建立資料庫（施工）。
- **Database First**：資料庫已經存在（房子），EF 讀取它的結構，產生模型與類別（設計圖）。

兩種方式最後都得到「一個 DbContext + 一組實體類別」，Controller 與 Service 的寫法幾乎一樣；差別在於**哪一邊是真相來源**，以及**結構改變時要改哪裡**。

> 比喻的限制：真實專案中兩邊都會修改；「真相來源」指的是你習慣先改的那一邊，以及同步工具的方向。

## 正式定義

| 比較項目 | Code First [MS09] | Database First [MS10] |
|---|---|---|
| 起點 | C# 類別（POCO）與繼承 `DbContext` 的類別 | 既有資料庫 |
| 模型存放 | C# 程式碼本身 | EDMX 檔（XML），以 EF Designer 圖形化編輯 |
| 類別如何產生 | 開發者手寫 | 由 EDMX 透過 T4 範本（.tt）自動產生 [MS10 §3. Reverse Engineer Model] |
| 對應規則 | 依慣例（convention）推斷資料表、欄位與主鍵；不符慣例時用 DataAnnotations 或 Fluent API 設定 [MS09 §6. Data Annotations] [MS09 §7. Fluent API] | 由資料庫結構決定 |
| 結構改變時 | 改類別 → `Add-Migration` → `Update-Database`（Code First Migrations）[MS09 §5. Dealing with Model Changes] | 改資料庫 → 在設計工具執行「Update Model from Database」→ 類別重新產生 [MS10 §5. Dealing with Database Changes] |
| 建立方式 | 新增類別與 context | 「ADO.NET Entity Data Model」精靈 → Generate from Database [MS10] |
| 在 EF Core 中 | 有對應做法（API 不同） | EDMX 格式在 EF Core 中沒有支援計畫 [MS17 §Creating a model] |

同一個 Guestbook 在兩種流程中的樣子：

**Code First**：開發者手寫的實體（與 examples/mvc5 同步；產生的資料表結構見 [D01](D01-data-access-ef6.md)，UT-EF-01 實測）：

```csharp src=examples/mvc5/Guestbook.Mvc5/Models/Guestbooks.cs#Guestbooks-entity
// 自製範例：Entity——對應資料表的一列。類別名稱 Guestbooks 是本課程的命名，不是 MVC 或 EF6 的規定。
using System;
using System.Collections.Generic;
using System.ComponentModel.DataAnnotations;

public class Guestbooks
{
    public int Id { get; set; }                        // Code First 慣例：名為 Id 的屬性是主鍵（識別欄位）[MS27]

    [Required, StringLength(20)]
    public string Name { get; set; }

    [Required, StringLength(500)]
    public string Content { get; set; }

    public DateTime CreatedAt { get; set; }
    public DateTime? UpdatedAt { get; set; }

    [Required, StringLength(50)]
    public string OwnerId { get; set; }                // 留言者（由伺服器設定，不從表單來）

    public int? ParentId { get; set; }                 // null = 主留言；有值 = 回覆（只允許一層）
    public Guestbooks Parent { get; set; }             // 導覽屬性：回覆 → 主留言
    public List<Guestbooks> Replies { get; set; }      // 導覽屬性：主留言 → 回覆
}
```

`Id` 成為識別主鍵是依名稱慣例 [MS27]；`[Required]`、`[StringLength]` 同時決定資料庫欄位（NOT NULL、長度）與 MVC / EF 的驗證。[MS35]

**Database First**：類別由 EDMX 的 T4 範本產生，驗證屬性不能寫在產生的檔案中（重新產生會被覆寫 [MS10]），常見做法是另寫一個 partial class，以 `[MetadataType]` 指向放驗證屬性的 metadata 類別：

```csharp src=examples/mvc5/Guestbook.Tests/DbFirstMetadataSample.cs#K-dbfirst-metadata
// ── 檔案一：Guestbooks.cs（Database First 由 .tt 範本產生；重新產生時會被覆寫，不要手改）
public partial class Guestbooks
{
    public int Id { get; set; }
    public string Name { get; set; }
    public string Content { get; set; }
}

// ── 檔案二：GuestbooksMetadata.cs（開發者自己的檔案，重新產生時不受影響）
[MetadataType(typeof(GuestbooksMetadata))]
public partial class Guestbooks
{
}

public class GuestbooksMetadata
{
    [Required(ErrorMessage = "請輸入名稱")]
    [StringLength(20, ErrorMessage = "名稱最多 20 字")]
    public string Name { get; set; }
}
```

本專案沒有建立 EDMX；第一段是手寫的「產生器輸出」示意（實際產生的內容依範本而定）。測試 UT-MB-07 以 MVC 5 的 DefaultModelBinder 繫結這個類別：名稱空白時 ModelState 出現 metadata 類別上的「請輸入名稱」，證實 MVC 5 會讀取 `MetadataType` 指定的驗證屬性。EF6 在 `SaveChanges` 時是否也套用 metadata 類別的屬性，本專案沒有測試。

## 本課程的立場（P3-D5～P3-D7）

- 本網站**正式選擇 Code First** 作為主要實作教學（P3-D5），因為類別直接寫在程式碼中，比較容易逐行解說；這是教學上的選擇，不是「比較好」的判斷。
- 保留 Database First 的比較教學（P3-D6），因為讀者的課堂或工作環境可能採用 EDMX。
- 課堂教材（S05）目前無法存取，**不知道課堂使用哪一種**；本 Wiki 不宣稱課堂採用 Code First 或 Database First（P3-D7）。
- Database First 時，驗證屬性要用 partial class 搭配 metadata 類別另外加，不能直接寫在產生的檔案中（上方範例，UT-MB-07）。

## 常見誤解

1. **用 Code First 就不必懂資料庫結構**：Code First 依慣例與屬性產生結構 [MS27] [MS35]，但開發者仍要確認產生的結果，例如 `string` 沒有 `[StringLength]` 時不會是 `nvarchar(20)`、可為 null 的外鍵預設不級聯刪除 [MS27]。（本頁只比較兩種典型工作流程；EF6 從既有資料庫產生 Code First 類別的做法，本專案沒有登錄來源，不在此討論。）
2. **Database First 不需要寫 C#**：只有實體類別與 context 是產生的；查詢、Service、Controller 仍是手寫。
3. **直接改產生的類別就好**：Database First 重新產生時會覆蓋修改。[MS10 §5. Dealing with Database Changes]
4. **EF Core 也能開 EDMX**：EDMX 只有 EF6 支援。[MS17]
5. **Migrations 指令到處通用**：`Enable-Migrations`、`Add-Migration`、`Update-Database` 是 EF6 的 Package Manager Console 指令；EF Core 的命令列工具不同，不能混用。[MS09]

## 延伸與來源

- [MS09] Code First：慣例、Migrations、DataAnnotations、Fluent API。
- [MS10] Database First：EDMX、EF Designer、Update Model from Database。
- [MS17] EF6 與 EF Core 的功能比較（EDMX 支援）。
- [MS27] Code First 慣例（主鍵、外鍵、級聯刪除）；[MS35] Data Annotations。
- 證據：UT-EF-01、UT-EF-02（Code First 產生的結構）、UT-MB-07（MetadataType）。
- 限制：本專案沒有建立 EDMX 或執行 Migrations；課堂教材 S05 目前 blocked。

## 相關知識頁面

- [D01 資料存取](D01-data-access-ef6.md)
- [DbContext 與變更追蹤](K-dbcontext-change-tracking.md)
- [C01 架構比較](../comparisons/C01-architecture-comparison.md)
- [M03 Model 深入](../mvc/M03-model-deep-dive.md)
