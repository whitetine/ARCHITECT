# examples/oop — 物件導向單元（O01–O05）的可執行範例

一個 .NET Framework 4.8 主控台程式（`Architect.Oop`），收錄 O01–O05 與 OOP 概念頁的範例，另有三個「預期無法編譯」的練習檔。Wiki 中標有 `src=examples/oop/...#區域` 的程式碼區塊，內容與這裡的 `#region wiki:區域` 逐行一致，由 `scripts/validate.py` 檢查。

## 版本

- .NET Framework 4.8、C# 7.3（`LangVersion` 明確設定，不使用 C# 8 以上語法）
- 實際驗證環境（2026-12-08）：Visual Studio Community 2022 的 MSBuild 17.14.40.60911、Roslyn csc 4.14.0、.NET Framework 4.8.1 執行環境。Visual Studio 2019 未測。
- 不需要 NuGet 套件，也不需要資料庫。

## 結構

```text
examples/oop/
├── Architect.Oop/
│   ├── O01/  ProceduralGuestbook.cs、OopGuestbook.cs      # 程序式與物件導向寫法對照
│   ├── O02/  Guestbooks.cs、ConstructorOrder.cs、ValueAndReference.cs、ExerciseAnswers.cs
│   ├── O03/  Guestbooks.cs（封裝與狀態約束）、IGuestbookStore.cs、ExerciseAnswers.cs
│   ├── O04/  Formatters.cs、Notifiers.cs、OverrideVsNew.cs、OverloadVsOverride.cs
│   ├── O05/  GuestbookService.cs（組合）、GuestbookManager.cs（職責混雜的反例）
│   ├── Runner.cs    # 不帶參數：依序執行各單元的示範並輸出文字
│   └── Checks.cs    # --check：行為斷言 KV-OOP-01～21
├── compile-fail/    # 預期無法編譯的練習；檔頭 `// expect:` 註明應出現的錯誤碼
└── expected-output.txt
```

## 執行

在專案根目錄：

```powershell
.venv\Scripts\python scripts\verify_examples.py oop
```

步驟：

1. 以 MSBuild 建置 `Architect.Oop.csproj`（Release）。
2. 執行程式，輸出與 `expected-output.txt` 比對（日期正規化為 `<DATE>`）。
3. 以 `--check` 執行 21 項行為斷言。
4. 對 `compile-fail/` 的每個檔案以 csc 編譯（`/langversion:7.3`），確認出現 `// expect:` 列出的錯誤碼：
   - 與範例原始碼放在同一次編譯（如同同一個專案中的程式）。
   - 若檔頭另有 `// expect-cross-assembly:`，再以「參考已建置的 `Architect.Oop.exe`」的方式編譯一次。呼叫端在另一個組件時，private 成員不會從中繼資料匯入，所以錯誤碼不同（O03：同一組件為 CS0272、CS0122；跨組件為 CS0200、CS1061）。

結果寫入 `reports/evidence/oop-latest.log` 與 `oop-latest.json`。2026-12-08 的結果：14/14 步驟成功，行為斷言 21/21。

也可以在 Visual Studio 中開啟 `Architect.Oop.csproj` 直接執行（F5 執行示範；在專案屬性的「命令列引數」加上 `--check` 執行斷言）。

## 限制

- `O05/GuestbookManager.cs` 是反例，只編譯、不執行。
- 範例都是自製內容，用來說明概念；不是 ASP.NET MVC 程式。
