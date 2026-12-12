---
id: K-dbcontext-change-tracking
kind: concept
title: DbContext 與變更追蹤
summary: DbContext 只追蹤查出或加入的實體，記錄它們的狀態；SaveChanges 時才依狀態寫入資料庫。追蹤不等於已寫入。
tags: [data-access, ef6, dbcontext, change-tracking, savechanges]
prerequisites: [K-class-object]
related: [D01, M03, M04, K-bind-overposting]
sources: [MS11, MS15, MS16, MS25, MS26, SELF]
version_scope: Entity Framework 6
status: published
updated: 2026-12-08
---

## 白話解釋

DbContext 是一本「待辦筆記」：記著你從資料庫拿出哪些物件、改了哪些、新增了哪些、要刪哪些。筆記寫得再多，資料庫也不會變；只有 `SaveChanges` 時，才照筆記一次辦完。

## 正式定義

- DbContext 可以：執行查詢、把結果具體化成實體物件、追蹤對這些物件的變更、把變更保存回資料庫。[MS15]
- 狀態與 SaveChanges 的行為：[MS11 §Entity states and SaveChanges]

```text
           Add()                   SaveChanges()：INSERT
  (new) ──────────▶ Added ─────────────────────────────┐
                                                        ▼
  查詢 / Find / Attach ─────────────────────────▶ Unchanged ◀─────────┐
                                                   │      │            │
                                    修改屬性（被偵測）│      │ Remove()   │ SaveChanges()：UPDATE
                                                   ▼      ▼            │
                                              Modified  Deleted ───────┼──▶ SaveChanges()：DELETE → Detached
                                                   └───────────────────┘
  未被 context 追蹤的物件：Detached（修改不會被寫入）
```

- `Entry(entity).State = EntityState.Modified` 會把**所有**屬性標為已修改。[MS11 §Attaching an existing but modified entity to the context]
- `Find` 先查 context 中已追蹤的實體（含 Added），找不到才查資料庫。[MS16 §Finding entities using primary keys]
- 生命週期：Web 應用程式每個請求一個 context，用完釋放；長時間存活的 context 會累積大量物件。[MS15 §Lifetime]
- `AsNoTracking()` 查出的實體不被追蹤。[MS26]
- 每次 `SaveChanges` 的所有命令在同一個交易中。[MS25]

**實測**（examples/mvc5 的 Guestbook.Tests，EF6 6.5.1 + LocalDB）：

| 測試 | 觀察到的行為 |
|---|---|
| UT-EF-03 | `Add` 之後狀態是 Added，資料表仍是空的；`SaveChanges` 後才有資料 |
| UT-EF-04 | 建立查詢不送 SQL，`ToList` 才送出 SELECT |
| UT-EF-05 | 同一個 context 第二次 `Find` 同一主鍵，不再查詢資料庫 |
| UT-EF-06 | `AsNoTracking` 查出的物件被修改後，`SaveChanges` 不寫入 |
| UT-EF-07 | 修改被追蹤的實體：UPDATE 只含有變更的欄位 |
| UT-EF-08 | `Attach` 後設為 Modified：UPDATE 含所有欄位 |
| UT-EF-11 | 刪除途中失敗：同一次 `SaveChanges` 已送出的命令全部復原 |

## 常見誤解

1. **DbContext 會把整個資料庫載入記憶體**：只會具體化你查詢的結果。[MS15]
2. **追蹤中 = 已寫入資料庫**：追蹤只是記錄；`SaveChanges` 才寫入（AGENTS §2）。
3. **`new` 一個實體、設好屬性就會被存**：沒有 `Add`（或 `Attach`），它是 Detached，context 不知道它存在。
4. **手動設 Modified 與修改屬性的效果一樣**：手動設 Modified 會更新所有欄位 [MS11]；修改被追蹤實體的屬性，只有變更的欄位會被更新（UT-EF-07、UT-EF-08 的 SQL 紀錄）。
5. **SaveChanges 中途失敗會留下一半的資料**：不會，整次 `SaveChanges` 是一個交易。[MS25]（UT-EF-11）

## 延伸與來源

- [MS11] 實體狀態、Add、Attach、Modified。
- [MS15] DbContext 的職責與生命週期。
- [MS16] Find 的行為。
- [MS25] SaveChanges 與交易；[MS26] AsNoTracking。

## 相關知識頁面

- [D01 資料存取](D01-data-access-ef6.md)
- [M03 Model 深入](../mvc/M03-model-deep-dive.md)
- [M04 Controller 深入](../mvc/M04-controller-deep-dive.md)
- [Bind 與 overposting](../mvc/K-bind-overposting.md)
