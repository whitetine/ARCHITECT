r"""產生 reports/code-validation.md（Wiki 程式碼區塊驗證矩陣）。

用法：.venv\Scripts\python scripts/report_code_validation.py .
依 reports/evidence/*-latest.json 與 wikilib.classify_code_block 判定；Phase 3 建立、Phase 4 移入 scripts/。
"""
import sys, re
from pathlib import Path
from collections import Counter
root = Path(sys.argv[1]); sys.path.insert(0, str(root / "scripts")); import wikilib as W
ev = W.load_evidence(root)
RUNNER = "Runner 執行並與 expected-output.txt 比對"
EXEC = {
 "O01-procedural": RUNNER, "O01-oop": RUNNER + "；KV-OOP-01", "O01-alias": RUNNER + "；KV-OOP-02",
 "O02-guestbooks": RUNNER + "；KV-OOP-05、06", "O02-value-reference": RUNNER + "；KV-OOP-03", "K-constructor-order": RUNNER + "；KV-OOP-04",
 "O02-exercise-chain": "Checks KV-OOP-20", "O03-guestbooks": "Checks KV-OOP-07～10", "O03-store-interface": "經 O05 的 GuestbookService 使用；KV-OOP-16",
 "O03-exercise-memory-store": "Checks KV-OOP-21", "O04-formatters": RUNNER + "；KV-OOP-11、12", "O04-override-new": RUNNER + "；KV-OOP-13",
 "O04-overload-override": RUNNER + "；KV-OOP-14", "O04-interface": RUNNER + "；KV-OOP-15", "O05-service": RUNNER + "；KV-OOP-16～19",
 "O05-manager": None,
 "RouteConfig": "UT-RT-01、02；HT-01～28 經由此路由", "Controller-ctor": "HT-01～28（每個請求建立 Controller）",
 "Controller-Index": "HT-01、HT-05", "Controller-Create": "HT-03～09、HT-26、HT-28", "Controller-Edit": "HT-10～15、HT-25、HT-27",
 "Controller-Delete": "HT-21～23", "Controller-Reply": "HT-16～19", "Controller-Replies": "HT-20",
 "GuestbookContext": "UT-EF-01～17；HT-02（Code First 建立資料庫）", "SimulatedCurrentUser": "HT-10、HT-14、HT-22、HT-25（403）；UT-SVC-03、04",
 "Guestbooks-entity": "UT-EF-01、02、12；UT-MB-03～05", "Service-ListForUser": "UT-SVC-02、03；HT-01", "Service-Create": "UT-SVC-01；HT-03、04",
 "Service-Find-CanModify-Update": "UT-SVC-04、05；HT-12、13", "Service-CreateReply-Delete": "UT-SVC-06～09；UT-EF-09～11；HT-16、17、23",
 "GuestbookFormViewModel": "UT-VM-01；UT-MB-01、02；HT-07", "GuestbookListItemViewModel": "UT-SVC-03；HT-01", "ReplyItemViewModel": "UT-SVC-02；HT-16",
 "View-Layout": "HT-01、HT-28（Razor 執行）", "View-Index": "HT-01、HT-05", "View-GuestbookItem": "HT-01、HT-26", "View-Create": "HT-07、HT-08、HT-28",
 "View-Edit": "HT-11、HT-14", "View-Delete": "HT-21", "View-ReplyForm": "HT-01（嵌入列表）、HT-19（400 片段）",
 "D01-walkthrough": "UT-EF-13", "D01-exercise-query-count": "UT-EF-14", "D01-exercise-rename": "UT-EF-16", "D01-exercise-delete": "UT-EF-16",
 "K-dbfirst-metadata": "UT-MB-07", "Script-guestbook": None,
}
FENCE = re.compile(r"^(?P<q>> )?```(?P<info>\S[^\n]*)\n(?P<body>.*?)^(?:> )?```", re.S | re.M)
rows = []; cnt = Counter()
for md in sorted((root / "wiki").rglob("*.md")):
    t = md.read_text(encoding="utf-8")
    m = re.search(r"^id:\s*(\S+)", t, re.M)
    if not m: continue
    aid = m.group(1)
    for f in FENCE.finditer(t):
        info = f["info"]; lang = info.split()[0]
        if lang not in ("csharp", "cshtml", "js", "javascript"): continue
        body = re.sub(r"^> ?", "", f["body"], flags=re.M) if f["q"] else f["body"]
        line = t.count("\n", 0, f.start()) + 1
        c = W.classify_code_block(info, body, root, ev); k = c["kind"]; cnt[k] += 1
        src = W.code_src(info); loc = f"{md.relative_to(root).as_posix()}:{line}"
        if src:
            rel, reg = src
            srccell = f"`{rel}#{reg}`"
            if k == "verified-compile-fail":
                exp = re.search(r"//\s*expect:\s*(.+)", (root / rel).read_text(encoding="utf-8"))
                row = ["否（預期編譯失敗）", f"是：預期失敗，錯誤碼 {exp.group(1).strip() if exp else '?'} 相符", "不適用", "否", "oop-latest.log「預期編譯失敗」"]
            elif k == "verified-browser":
                row = ["是（瀏覽器端）", "不適用（JavaScript）", "是：BT-01～BT-08（Playwright + Chromium，對 IIS Express 上的網站操作）；伺服器端另有 HT-16、HT-19、HT-20", "否", "mvc5-latest.log／json（inputs 雜湊相符，含 BT 步驟）"]
            elif k == "synced-script":
                row = ["是（瀏覽器端）", "不適用（JavaScript）", "否：尚未在瀏覽器執行（Phase 4）；伺服器端行為由 HT-16、HT-19、HT-20 驗證", "否", "內容與範例檔一致（雜湊）"]
            elif k == "verified":
                ex = EXEC.get(reg)
                name = "mvc5" if rel.startswith("examples/mvc5/") else "oop"
                row = ["是（範例專案的一部分）", "是（MSBuild 17.14，Release" + ("，含 Razor 預先編譯" if rel.endswith(".cshtml") else "") + "）",
                       ("是：" + ex) if ex else "否：只編譯，未單獨執行", "否", f"{name}-latest.log／json（inputs 雜湊相符）"]
            else:
                row = ["？", "否", "否", "否", c["label"]]
        else:
            srccell = "—"
            if k == "sketch":
                row = ["否", "否", "否", "是（示意片段）", "無；行為依據見文章引用與測試編號"]
            elif k == "sketch-official":
                row = ["否", "否", "否", "是（示意：改寫自官方文件範例）", "官方文件引用；行為以文章列出的測試驗證"]
            elif k == "sketch-antipattern":
                row = ["否", "否", "否", "是（反例：刻意錯誤，不可照抄）", "無；用於找錯或說明問題"]
            elif k == "contrast":
                row = ["否", "否", "否", "是（對照用：ASP.NET Core / 新版 C#）", "不得作為 MVC 5 範例"]
            else:
                row = ["？", "否", "否", "否", c["label"]]
        rows.append([aid, loc, srccell, f"{lang} / {k}"] + row)
out = ["# 程式碼驗證矩陣（code-validation）", "",
       "> 由 scripts/report_code_validation.py 依實際檔案產生（Phase 3 建立，Phase 4 更新：2026-12-09）。「已編譯」與「已執行」只依 `reports/evidence/*-latest.json` 中雜湊相符的建置紀錄與測試編號判定；",
       "> 一個專案建置成功**不代表**所有 Wiki 片段都已驗證：只有內容與範例檔區域逐字一致（validate 的 ART_CODE_SRC_* 檢查）且雜湊相符的區塊才算「已編譯」。",
       "", "## 統計", "",
       f"- Wiki 中的 C# / Razor / JavaScript 區塊共 {sum(cnt.values())} 個。",
       f"- 與範例檔同步並有建置證據（verified）：{cnt['verified']}；預期編譯失敗且錯誤碼相符：{cnt['verified-compile-fail']}；JavaScript 已同步但未在瀏覽器執行：{cnt['synced-script']}；JavaScript 已在真實瀏覽器測試：{cnt['verified-browser']}。",
       f"- 示意片段（sketch，未編譯）：{cnt['sketch']}；改寫自官方範例的示意：{cnt['sketch-official']}；反例：{cnt['sketch-antipattern']}；對照用（core / efcore / modern，未編譯）：{cnt['contrast']}。",
       f"- 未標示、不同步或缺少證據：{sum(v for k, v in cnt.items() if k not in ('verified','verified-compile-fail','synced-script','verified-browser','sketch','sketch-official','sketch-antipattern','contrast'))}。",
       "", "建置環境：Visual Studio Community 2022、MSBuild 17.14.40.60911、Roslyn csc 4.14.0（LangVersion 7.3）、.NET Framework 4.8 targeting pack；VS2019 未測。",
       "測試編號：KV-OOP-xx（examples/oop Checks）、UT-xx（examples/mvc5/Guestbook.Tests）、HT-xx（IIS Express HTTP 整合測試），見 reports/knowledge-validation.md。", "",
       "## 逐區塊對照", "",
       "| Wiki ID | 區塊位置 | 來源檔 | 類型 | 可執行 | 已編譯 | 已執行 | 僅示意 | 證據 |",
       "|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    out.append("| " + " | ".join(x.replace("|", "\\|") for x in r) + " |")
out += ["", "## 只編譯、未單獨執行的區塊", "",
        "- `O05-manager`（O05 的「職責混雜」反例）：只確認可以編譯，沒有寫測試執行它；文章中用來說明設計問題，不依賴其執行結果。",
        "- `Script-guestbook`（M06 的 JavaScript）：不經編譯；Phase 4 以 Playwright + Chromium 實際操作（BT-01～BT-08），只測試 Chromium。", ""]
(root / "reports" / "code-validation.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
print(cnt, len(rows))
