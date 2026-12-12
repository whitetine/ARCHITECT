---
id: K-modelstate-validation
kind: concept
title: ModelState 與伺服端驗證
summary: DataAnnotations 宣告規則，繫結時檢查並把錯誤寫入 ModelState；Action 以 ModelState.IsValid 決定重新顯示表單或繼續處理。本頁並列官方教學對「驗證何時發生」的兩種描述。
tags: [mvc, validation, modelstate, dataannotations]
prerequisites: [K-model-binding]
related: [M04, M05, K-encapsulation, P01]
sources: [MS06, MS23, MS05, MS50, MS35, S07, SELF]
version_scope: ASP.NET MVC 5.2 / EF6
status: published
updated: 2026-12-08
---

## 白話解釋

ModelState 是框架給你的「檢查報告」：每個欄位的值是什麼、有沒有錯、錯在哪裡。你在 Action 裡看報告：全部合格就存檔；有錯就把表單和錯誤訊息一起退回給使用者。

## 正式定義

- 驗證規則以 `System.ComponentModel.DataAnnotations` 的屬性宣告在類別上，例如 `Required`、`StringLength`、`Range`、`RegularExpression`；`DataType` 只提供顯示提示，**不提供驗證**。[MS06 §Using DataType Attributes]
- DRY：規則只定義一次，整個應用程式共用。[MS06 §Keeping Things DRY]
- 驗證在用戶端（未停用 JavaScript 時）與伺服端都會執行。[MS06]
- `ModelState.IsValid` 為 false 時重新顯示表單與錯誤；為 true 時才儲存。[MS06] [MS05]
- EF6 Code First 在 `SaveChanges` 時也會依實體上的驗證屬性再檢查一次，失敗丟出 `DbEntityValidationException`。[MS06] [MS35] 實測：直接把 21 字的名稱交給 `SaveChanges`，丟出 DbEntityValidationException「欄位 Name 必須是最大長度為 20 的字串。」，資料沒有寫入（UT-EF-12）。

### 知識衝突 #3：驗證在什麼時候發生？

| 說法 | 出處 |
|---|---|
| 讀取 `ModelState.IsValid` 時評估套用在物件上的驗證屬性 | [MS06 §How Validation Occurs in the Create View and Create Action Method] |
| DefaultModelBinder 在繫結過程中有 `OnPropertyValidating`、`OnPropertyValidated`、`OnModelUpdated`、`IsModelValid` 等驗證相關成員 | [MS23] |

**Phase 3 判定（衝突已解決）**：驗證在 Model Binding 過程中完成。MVC 5.2.9 原始碼中，`DefaultModelBinder` 在繫結完複雜型別後呼叫 `OnModelUpdated`，由它執行模型驗證並把錯誤加入 ModelState；`ModelState.IsValid` 只是檢查字典中是否有錯誤。[MS50] 直接呼叫 DefaultModelBinder（沒有任何 Action）的測試證實，繫結一結束 ModelState 就已含「請輸入名稱」「留言最多 500 字」（UT-MB-02）。MS06 的「讀取 IsValid 時評估」是入門教學的簡化說法，不是實際執行時機。兩種描述對寫程式的結論相同：**一定要在使用輸入之前檢查 `ModelState.IsValid`**。

**驗證的範圍是整個模型**：`OnModelUpdated` 驗證模型的所有屬性，包括沒有被繫結（或被 `Bind` 排除）的屬性。例如實體 `Guestbooks.OwnerId` 有 `[Required]`，用 `Bind(Include = "Name,Content")` 接收時，`OwnerId` 沒有值，ModelState 因此出現「OwnerId 欄位是必要項。」（UT-MB-04、UT-MB-05）。

## 常見誤解

1. **用戶端驗證過就不用伺服端驗證**：攻擊者可直接送請求，伺服端驗證一定要有。[S07]
2. **物件內有封裝檢查就不需要 ModelState**：物件內的檢查（O03）在違規時丟例外，適合保護程式邏輯；ModelState 適合把錯誤友善地顯示在表單上。兩者分工不同（[封裝](../oop/K-encapsulation.md)）。
3. **`[DataType(DataType.EmailAddress)]` 會驗證 email 格式**：DataType 只提供格式提示。[MS06]
4. **ModelState 無效時不能回傳 View**：正好相反，無效時就是要 `return View(input)`，讓使用者看到自己的輸入與錯誤訊息（HT-07、HT-08：回應 200、顯示錯誤訊息、保留使用者輸入）。
5. **`ModelState.IsValid` 被讀取時才開始驗證**：驗證在繫結時就完成了（見上方知識衝突 #3）。[MS50]
6. **被 `Bind` 排除的屬性不會被驗證**：仍會被驗證（UT-MB-04）。

## 延伸與來源

- [MS06] DataAnnotations、用戶端與伺服端驗證、`ModelState.IsValid`、`DbEntityValidationException`。
- [MS23] DefaultModelBinder 的驗證相關成員。
- [MS50] MVC 5.2.9 原始碼：`OnModelUpdated` 的驗證時機與範圍。
- [MS35] EF6 Code First 的 Data Annotations 與 SaveChanges 時的驗證。
- 行為證據：UT-MB-02、UT-MB-04、UT-MB-05、UT-EF-12、HT-07、HT-08。
- [MS05] POST Edit 中 `ModelState.IsValid` 的用法。
- [S07] 不要信任使用者輸入。

## 相關知識頁面

- [M04 Controller 深入](M04-controller-deep-dive.md)
- [M05 View 深入](M05-view-deep-dive.md)：`ValidationMessageFor` 顯示錯誤。
- [封裝](../oop/K-encapsulation.md)
- [P01 留言板實作](../practice/P01-guestbook.md)
