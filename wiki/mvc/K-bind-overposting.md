---
id: K-bind-overposting
kind: concept
title: Bind 與 overposting
summary: Overposting 是攻擊者多送表單上沒有的欄位，讓 Model Binding 改到不該改的屬性；MVC 5 可用 Bind(Include=...) 限制，本課程主線改用 ViewModel。
tags: [mvc, security, bind, overposting, viewmodel]
prerequisites: [K-model-binding]
related: [M04, K-model-entity-viewmodel, K-dbcontext-change-tracking, P01]
sources: [MS05, MS21, MS11, MS50, SELF]
version_scope: ASP.NET MVC 5.2 / EF6
status: published
updated: 2026-12-09
---

## 白話解釋

表單上只有「名稱」和「內容」兩格，但攻擊者可以不用你的表單，自己組一個請求，多塞一個 `OwnerId=attacker`。如果你的 Action 直接用 Entity 接收，Model Binding 會很「熱心」地把這個值也填進去。這就是 overposting。

## 正式定義

- **Overposting**：請求中包含開發者不打算讓使用者設定的欄位，透過 Model Binding 寫入物件。官方教學以 `Bind` 屬性防止 overposting。[MS05]
- **BindAttribute**：`Include` 列出允許繫結的屬性、`Exclude` 列出不允許繫結的屬性（皆為逗號分隔），`Prefix` 指定前綴；可套用在類別或參數上。[MS21]

官方入門教學（Movie 範例）的寫法，套用到 Guestbook（示意片段，未收錄在 examples 中；其行為以下方測試驗證）：

```csharp sketch official
// 課堂常見寫法：直接以 Entity 接收，用 Bind 限制欄位
[HttpPost]
[ValidateAntiForgeryToken]
public ActionResult Create([Bind(Include = "Name,Content")] Guestbooks guestbooks)
{
    if (ModelState.IsValid)
    {
        db.Guestbooks.Add(guestbooks);
        db.SaveChanges();
        return RedirectToAction("Index");
    }
    return View(guestbooks);
}

[HttpPost]
[ValidateAntiForgeryToken]
public ActionResult Edit([Bind(Include = "Id,Name,Content")] Guestbooks guestbooks)
{
    if (ModelState.IsValid)
    {
        db.Entry(guestbooks).State = EntityState.Modified;
        db.SaveChanges();
        return RedirectToAction("Index");
    }
    return View(guestbooks);
}
```

**Phase 3 實測**（以 MVC 5.2.9 的 DefaultModelBinder 與 EF6 6.5.1 執行）：

| 測試 | 結果 | 代表什麼 |
|---|---|---|
| UT-MB-03 | 表單多送 `OwnerId=attacker`，繫結後 `OwnerId=null`、`CreatedAt=0001-01-01` | Bind **確實**擋下 overposting；被排除的屬性維持預設值 |
| UT-MB-04 | 同上（Edit），`ModelState.IsValid=False`，錯誤：「OwnerId 欄位是必要項。」 | 被排除的 `[Required]` 屬性仍被驗證 [MS50]，在本案例中，上面的 Edit **永遠進不了** `if (ModelState.IsValid)` |
| UT-MB-05 | Create 也一樣：`OwnerId=null`、ModelState 無效 | Create 必須在驗證**之前**由伺服器設定 OwnerId，或改用 ViewModel |
| UT-EF-08 | 把表單繫結出的實體直接設為 `EntityState.Modified`：UPDATE 包含**所有**欄位，表單送來的 `OwnerId=attacker` 被寫進資料庫 | 沒有 Bind 時，這就是 overposting；有 Bind 時，沒繫結的 `OwnerId`（null）、`CreatedAt`（0001-01-01）也會被放進 UPDATE [MS11]，結果不是寫入錯誤的值就是 SaveChanges 失敗（這個組合本專案沒有實測） |

> **結論的適用範圍**：上面的結果來自本案例的特定條件，以 MVC 5.2.9 的 `DefaultModelBinder` 與 EF6 6.5.1 實測：（1）`Guestbooks.OwnerId` 標有 `[Required]`；（2）`OwnerId` 不在 `Bind(Include)` 清單中；（3）專案沒有自訂 Model Binder 或驗證提供者。它**不代表**所有使用 `Bind(Include)` 的 MVC 專案都無法運作：被排除的屬性若沒有 `[Required]` 等驗證屬性（例如官方 Movie 範例），`ModelState.IsValid` 可以是 true，Bind 加上 `EntityState.Modified` 也能把資料存進去，只是未繫結的欄位會以 null 或預設值放進 UPDATE [MS11]（這個組合本專案沒有實測）。要判斷其他專案是否會遇到同樣的問題，需要檢查該專案的模型驗證屬性與更新方式。

另外，上面的 Edit 沒有任何授權檢查：任何人只要知道 id 就能修改。

本課程主線（M04）改用 ViewModel：

```csharp src=examples/mvc5/Guestbook.Mvc5/ViewModels/GuestbookFormViewModel.cs#GuestbookFormViewModel
// 自製範例：表單的輸入邊界——只有使用者可以填的欄位，沒有 Id、OwnerId、ParentId、CreatedAt
using System.ComponentModel.DataAnnotations;

public class GuestbookFormViewModel
{
    [Display(Name = "名稱")]
    [Required(ErrorMessage = "請輸入名稱")]
    [StringLength(20, ErrorMessage = "名稱最多 20 字")]
    public string Name { get; set; }

    [Display(Name = "留言內容")]
    [Required(ErrorMessage = "請輸入留言內容")]
    [StringLength(500, ErrorMessage = "留言最多 500 字")]
    public string Content { get; set; }
}
```

ViewModel 沒有 `Id`、`OwnerId`、`CreatedAt` 屬性，表單多送這些欄位也無處可繫結（UT-MB-01；HTTP 測試 HT-04、HT-12 確認資料庫中兩者都沒有被改）。Edit 先查出實體、檢查擁有者，再只改 `Name`、`Content`，EF6 只更新有變動的欄位（HT-13）。

| 做法 | 優點 | 注意事項 |
|---|---|---|
| `Bind(Include = "...")` 在 Entity 上 | 改動小，符合官方入門教學 [MS05] | 字串清單容易與屬性改名脫節；被排除的 `[Required]` 屬性仍會讓 ModelState 無效（UT-MB-04）；Edit 時未繫結的欄位是預設值，搭配 `EntityState.Modified` 會覆寫資料庫中的值 [MS11]（UT-EF-08） |
| `Bind(Exclude = "...")` | 寫法短 | 新增屬性時預設會被繫結，容易漏加（SELF 判斷：優先用 Include） |
| ViewModel（本課程主線） | 輸入邊界由型別決定，沒有多餘屬性可被繫結 | 需要撰寫 ViewModel ↔ Entity 的欄位複製 |

## 常見誤解

1. **表單上沒有的欄位，使用者就改不到**：請求可以不經過你的表單任意組成。
2. **有 Bind 就可以放心用 `EntityState.Modified`**：Modified 會更新所有欄位 [MS11]（UT-EF-08），未繫結的欄位也會帶著 null 或預設值被送進 UPDATE。Edit 建議「先查出實體，只改允許的欄位」。
3. **Bind 會檢查值是否合法**：Bind 只決定「要不要繫結」，合法性由驗證屬性與 ModelState 負責。
4. **被 Bind 排除的屬性就不會被驗證**：MVC 5 驗證整個模型，被排除的 `[Required]` 屬性仍會產生錯誤（UT-MB-04）。[MS50]
5. **ASP.NET Core 的 `[Bind("Name,Content")]` 可以照抄**：MVC 5 的寫法是 `Bind(Include = "Name,Content")`；兩者語法不同（見 C01）。

## 延伸與來源

- [MS05] 以 Bind 防止 overposting。
- [MS21] BindAttribute 的 Include、Exclude、Prefix。
- [MS11] `EntityState.Modified` 會標記所有屬性為已修改。
- [MS50] MVC 5.2.9 原始碼：`BindAttribute.IsPropertyAllowed` 作為 PropertyFilter；`OnModelUpdated` 驗證整個模型。
- 行為證據：UT-MB-01、UT-MB-03～05、UT-EF-08、HT-04、HT-12、HT-13。上面的 Movie 式寫法本身是示意片段，沒有收錄在 examples 中編譯；測試以同樣的 Bind 設定直接呼叫 DefaultModelBinder。

## 相關知識頁面

- [M04 Controller 深入](M04-controller-deep-dive.md)
- [Model、Entity、ViewModel、Service、Repository](K-model-entity-viewmodel.md)
- [DbContext 與變更追蹤](../data-access/K-dbcontext-change-tracking.md)
- [P01 留言板實作](../practice/P01-guestbook.md)
